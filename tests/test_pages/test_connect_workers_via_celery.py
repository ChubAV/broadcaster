"""OPS-01 на пути подключения WhatsApp и MAX: воркер поднимает очередь Celery, а не Docker из `web` (Фаза 22, план 22-03; D-07, D-08).

Предмет — шов `app.services.worker_control`: экран подключения (`GET /accounts/connect/wa`),
опрос статуса WhatsApp, старт и опрос подключения MAX не обращаются к Docker из процесса
`web`. Воркер ищется по `GET http://{wa|max}-worker-{id}:3000/health`; если он молчит,
ставится тонкая задача Celery на `celery-worker-default` (там остаётся сокет), а готовность
ждётся асинхронно.

ПОДМЕНЕНЫ ТОЛЬКО ГРАНИЦЫ ПРОЦЕССА: очередь Celery (`patch.dict(sys.modules, …)` — идиома
проекта), HTTP воркера (`get_http_client` канала) и путь Docker мессенджера как ШПИОН
(`ensure_wa_container` / `ensure_max_container`: он обязан остаться не вызванным). Адаптеры,
обработчики и сам шов настоящие.

КОД ОТВЕТА С ЧИСЛОМ 302 ЗДЕСЬ НЕ СРАВНИВАЕТСЯ: число сквозного гейта пар
(`tests/test_pages/test_htmx_post_pairs.py`) не двигается; у POST старта MAX исход — заголовок
`location` или тело фрагмента. Журнал шва — подменой `app.services.worker_control.logger`
(а не `caplog`: `fileConfig()` миграционных тестов глушит созданные логгеры). Номер телефона
в журнал и в утверждения не попадает. Помощник `seed_account` — только из
`tests/account_label_support.py`.
"""

import asyncio
import contextlib
import sys
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.messenger_account import MessengerAccount
from app.models.user import User
from tests.account_label_support import seed_account

# Модуль-владелец HTTP-клиента и пути Docker по каналам.
_MESSENGER_MODULES = {"wa": "app.messengers.whatsapp", "max": "app.messengers.max"}
_DOCKER_PATHS = {"wa": "ensure_wa_container", "max": "ensure_max_container"}


@contextlib.contextmanager
def fake_queue():
    """Подделка очереди: `app.worker.celery_app` в `sys.modules`; отдаёт мок `send_task`."""
    queue = MagicMock()
    with patch.dict(sys.modules, {"app.worker.celery_app": queue}):
        yield queue.celery.send_task


@contextlib.contextmanager
def worker_http(channel: str, *, health):
    """HTTP воркера канала: маршруты `/health`, `/qr`, `/status`, `/groups`; отдаёт клиент.

    `health` — список исходов `/health` по порядку запросов (число — код ответа,
    исключение — поднять; последний исход повторяется) либо функция без аргументов,
    возвращающая такой исход. `client.get` и `client.post` — `AsyncMock`, поэтому
    `call_args_list` хранит адреса запросов.
    """
    outcomes = list(health) if not callable(health) else None

    def _next_health():
        if outcomes is None:
            return health()
        return outcomes.pop(0) if len(outcomes) > 1 else outcomes[0]

    async def _get(url, *args, **kwargs):
        if url.endswith("/health"):
            outcome = _next_health()
            if isinstance(outcome, BaseException):
                raise outcome
            return httpx.Response(outcome, json={"status": "ok"})
        if url.endswith("/qr"):
            return httpx.Response(200, json={"qr": "data:image/png;base64,QRTEST", "status": "pending"})
        if url.endswith("/status"):
            return httpx.Response(200, json={"connected": False})
        if url.endswith("/groups"):
            return httpx.Response(200, json=[{"id": "seam@g.us", "name": "Группа шва"}])
        return httpx.Response(404, json={})

    client = MagicMock()
    client.get = AsyncMock(side_effect=_get)
    client.post = AsyncMock(return_value=httpx.Response(200, json={"status": "ok"}))
    with patch(f"{_MESSENGER_MODULES[channel]}.get_http_client", return_value=client):
        yield client


@contextlib.contextmanager
def docker_spy(channel: str):
    """Путь Docker мессенджера как шпион: вызов = `web` полез в Docker; отдаёт мок."""
    spy = MagicMock(return_value=f"http://{channel}-worker-from-docker:3000")
    with patch(f"{_MESSENGER_MODULES[channel]}.{_DOCKER_PATHS[channel]}", spy):
        yield spy


@contextlib.contextmanager
def worker_up(endpoint: str):
    """Шов отвечает адресом воркера: `/health` не опрашивается, очередь не трогается."""
    with patch("app.services.worker_control.ensure_worker", AsyncMock(return_value=endpoint)) as seam:
        yield seam


@contextlib.contextmanager
def worker_down(reason: str):
    """Шов отказывает `WorkerUnavailable` с названной причиной."""
    from app.services.worker_control import WorkerUnavailable

    failure = WorkerUnavailable("wa", 1, reason)
    with patch("app.services.worker_control.ensure_worker", AsyncMock(side_effect=failure)) as seam:
        yield seam


async def _accounts_of_type(db: AsyncSession, type_: str) -> list[MessengerAccount]:
    db.expire_all()
    result = await db.execute(select(MessengerAccount).where(MessengerAccount.type == type_))
    return list(result.scalars().all())


@pytest.mark.asyncio
async def test_tracer_connecting_whatsapp_brings_the_worker_up_through_the_queue(
    authed_client: AsyncClient, db_session: AsyncSession
):
    """OPS-01, D-07, D-08: экран подключения WhatsApp ставит задачу в очередь, а не лезет в Docker из `web`."""
    with docker_spy("wa") as docker, fake_queue() as send_task, worker_http(
        "wa", health=[httpx.ConnectError("down"), 200]
    ) as client:
        response = await authed_client.get("/accounts/connect/wa")

    assert not docker.called, "страница web подняла воркер через Docker"

    rows = await _accounts_of_type(db_session, "wa")
    assert len(rows) == 1 and rows[0].status == "connecting"
    account_id = rows[0].id

    send_task.assert_called_once_with("app.worker.tasks.start_wa_worker", args=[account_id])
    first_post = client.post.call_args_list[0]
    assert first_post.args[0] == f"http://wa-worker-{account_id}:3000/api/sessions/{account_id}/start", (
        "запрос старта сессии ушёл не на адрес воркера аккаунта"
    )
    assert 'id="wa-status"' in response.text and "QRTEST" in response.text, "экран не показал шаг QR"

    # Сторона воркера: тонкая задача зовёт ровно `start_container` и возвращает его результат.
    from app.worker.tasks import start_wa_worker

    endpoint = f"http://wa-worker-{account_id}:3000"
    with patch("app.services.wa_container_manager.start_container", return_value=endpoint) as manager:
        assert start_wa_worker(account_id) == endpoint
    manager.assert_called_once_with(account_id)


@pytest_asyncio.fixture
async def owner(authed_client: AsyncClient, db_session: AsyncSession) -> User:
    return (
        await db_session.execute(select(User).where(User.email == "testuser@test.com"))
    ).scalar_one()


def _requested_urls(call_list) -> list[str]:
    return [call.args[0] for call in call_list]


@pytest.mark.asyncio
async def test_the_whatsapp_status_poll_does_not_touch_docker(
    authed_client: AsyncClient, db_session: AsyncSession, owner: User
):
    """D-07: опрос статуса подключения WhatsApp идёт по адресу воркера, а не через Docker из `web`."""
    account_id = await seed_account(db_session, owner.id, "wa", status="connecting")

    with docker_spy("wa") as docker, fake_queue() as send_task, worker_http("wa", health=[200]) as client:
        await authed_client.get("/accounts/connect/wa/status")

    assert not docker.called, "опрос статуса WhatsApp поднял воркер через Docker"
    assert not send_task.called, "воркер уже отвечал, а задача старта всё равно поставлена"
    assert (
        f"http://wa-worker-{account_id}:3000/api/sessions/{account_id}/status"
        in _requested_urls(client.get.call_args_list)
    ), "запрос статуса ушёл не на адрес воркера аккаунта"


@pytest.mark.asyncio
async def test_starting_a_max_connection_brings_the_worker_up_through_the_queue(
    authed_client: AsyncClient, db_session: AsyncSession
):
    """D-07: старт подключения MAX ставит задачу в очередь, а не лезет в Docker из `web`."""
    from tests.test_pages.test_confirm_delete_transport import HTMX_HEADERS

    real_sleep = asyncio.sleep

    async def _skip_handshake(delay, *args, **kwargs):
        # Пятисекундное ожидание рукопожатия не оплачивается; прочие сны — настоящие.
        if delay == 5:
            return None
        return await real_sleep(delay, *args, **kwargs)

    with docker_spy("max") as docker, fake_queue() as send_task, worker_http(
        "max", health=[httpx.ConnectError("down"), 200]
    ) as client, patch("asyncio.sleep", new=_skip_handshake):
        await authed_client.post(
            "/accounts/connect/max/start",
            data={"phone": "+79990001122"},
            headers=HTMX_HEADERS,
            follow_redirects=True,
        )

    assert not docker.called, "старт MAX поднял воркер через Docker"

    rows = await _accounts_of_type(db_session, "max")
    assert len(rows) == 1
    account_id = rows[0].id
    send_task.assert_called_once_with("app.worker.tasks.start_max_worker", args=[account_id])
    assert client.post.call_args_list[0].args[0] == (
        f"http://max-worker-{account_id}:3000/api/sessions/{account_id}/start"
    ), "запрос старта сессии MAX ушёл не на адрес воркера аккаунта"


@pytest.mark.asyncio
async def test_the_max_status_poll_does_not_touch_docker(
    authed_client: AsyncClient, db_session: AsyncSession, owner: User
):
    """D-07: опрос статуса подключения MAX идёт по адресу воркера, а не через Docker из `web`."""
    account_id = await seed_account(db_session, owner.id, "max", status="connecting")

    with docker_spy("max") as docker, fake_queue() as send_task, worker_http("max", health=[200]) as client:
        await authed_client.get("/accounts/connect/max/status")

    assert not docker.called, "опрос статуса MAX поднял воркер через Docker"
    assert not send_task.called, "воркер уже отвечал, а задача старта всё равно поставлена"
    assert (
        f"http://max-worker-{account_id}:3000/api/sessions/{account_id}/status"
        in _requested_urls(client.get.call_args_list)
    ), "запрос статуса ушёл не на адрес воркера аккаунта"
