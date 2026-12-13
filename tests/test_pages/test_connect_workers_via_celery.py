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

import ast
import asyncio
import contextlib
import sys
import threading
import time
from pathlib import Path
from unittest.mock import ANY, AsyncMock, MagicMock, patch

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

    send_task.assert_called_once_with(
        "app.worker.tasks.start_wa_worker", args=[account_id],
        expires=ANY, ignore_result=True, retry=False,
    )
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
    send_task.assert_called_once_with(
        "app.worker.tasks.start_max_worker", args=[account_id],
        expires=ANY, ignore_result=True, retry=False,
    )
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


# ---------------------------------------------------------------------------
# Свойства шва (задача 3): цикл свободен, отказ назван, адреса и имена сверены.
# ---------------------------------------------------------------------------

DEAD_WORKER_WORDS = "Ошибка подключения к WA Bridge: воркер не поднялся вовремя"
SEAM_LOG = "app.services.worker_control.logger"


def _logged_unavailable(log: MagicMock) -> dict:
    """Единственное предупреждение `worker_unavailable` шва: его именованные поля."""
    calls = [c for c in log.warning.call_args_list if c.args and c.args[0] == "worker_unavailable"]
    assert len(calls) == 1, f"ожидалось одно событие worker_unavailable, записано {len(calls)}"
    return calls[0].kwargs


@pytest.mark.asyncio
async def test_waiting_for_a_worker_does_not_block_the_event_loop(
    authed_client: AsyncClient, db_session: AsyncSession, monkeypatch
):
    """D-08, критерий 5: пока страница ждёт воркер, `GET /health` приложения отвечает вовремя.

    Время меряется от общего `t0`: пробуждение корутины само ждёт освобождения цикла, и
    замер «после сна» зеленел бы на заблокированном цикле (RESEARCH Pitfall 1).
    """
    monkeypatch.setattr("app.services.worker_control.WORKER_READY_POLL_SECONDS", 0.1)
    loop = asyncio.get_running_loop()
    t0 = loop.time()
    ready_at = t0 + 1.2

    def _health():
        return httpx.ConnectError("down") if loop.time() < ready_at else 200

    async def _health_probe() -> float:
        await asyncio.sleep(0.2)
        response = await authed_client.get("/health")
        assert response.status_code == 200
        return loop.time() - t0

    with fake_queue() as send_task, worker_http("wa", health=_health):
        page, answered_at = await asyncio.gather(
            authed_client.get("/accounts/connect/wa"), _health_probe()
        )

    assert answered_at <= 0.2 + 0.5, "ожидание воркера стоит в цикле событий"
    assert "QRTEST" in page.text, "после ожидания экран не показал шаг QR"
    assert send_task.call_count == 1


@pytest.mark.asyncio
async def test_a_dead_executor_gives_named_words_not_a_hung_request(
    authed_client: AsyncClient, monkeypatch
):
    """D-08, T-22-17: лежащий `celery-worker-default` — названный отказ за ограниченное время."""
    monkeypatch.setattr("app.services.worker_control.WORKER_READY_TIMEOUT_SECONDS", 1.0)
    monkeypatch.setattr("app.services.worker_control.WORKER_READY_POLL_SECONDS", 0.2)

    started = time.monotonic()
    with fake_queue(), worker_http("wa", health=[httpx.ConnectError("down")]), patch(SEAM_LOG) as log:
        response = await authed_client.get("/accounts/connect/wa")
    elapsed = time.monotonic() - started

    assert elapsed < 3, f"запрос с лежащим исполнителем висел {elapsed:.1f} с"
    assert DEAD_WORKER_WORDS in response.text
    assert "wa-worker-" not in response.text, "адрес воркера вышел на экран"
    fields = _logged_unavailable(log)
    assert fields["reason"] == "not_ready" and fields["channel"] == "wa"
    assert isinstance(fields["account_id"], int)


@pytest.mark.asyncio
async def test_an_unreachable_queue_gives_named_words_at_once(authed_client: AsyncClient):
    """D-08, T-22-17: очередь недоступна — тот же текст сразу; причина — в журнале, не на экране."""
    started = time.monotonic()
    with worker_http("wa", health=[httpx.ConnectError("down")]), patch(SEAM_LOG) as log:
        response = await authed_client.get("/accounts/connect/wa")
    elapsed = time.monotonic() - started

    assert elapsed < 3, f"отказ закрытой очереди пришёл через {elapsed:.1f} с"
    assert DEAD_WORKER_WORDS in response.text
    assert "wa-worker-" not in response.text and "ConnectionError" not in response.text
    assert _logged_unavailable(log)["reason"] == "queue_unreachable"


@pytest.mark.asyncio
async def test_worker_deadline_includes_queue_publication(monkeypatch):
    from app.services import worker_control

    release = threading.Event()
    publishing = threading.Event()

    def blocked_publish(*args, **kwargs):
        publishing.set()
        release.wait(5)

    monkeypatch.setattr(worker_control, "WORKER_READY_TIMEOUT_SECONDS", 0.15)
    with fake_queue() as send_task, worker_http("wa", health=[503]):
        send_task.side_effect = blocked_publish
        start = time.monotonic()
        try:
            with pytest.raises(worker_control.WorkerUnavailable) as failure:
                await worker_control.ensure_worker("wa", 1)
            assert publishing.is_set()
            assert failure.value.reason == "queue_unreachable"
            assert time.monotonic() - start < 1
        finally:
            release.set()


@pytest.mark.asyncio
async def test_restart_uses_one_thread_for_publication_result_and_cleanup():
    from app.services import worker_control

    calls = []

    class Result:
        def get(self, timeout):
            calls.append(threading.get_ident())
            return "http://worker"

        def __del__(self):
            calls.append(threading.get_ident())

    def publish(*args, **kwargs):
        calls.append(threading.get_ident())
        return Result()

    with fake_queue() as send_task:
        send_task.side_effect = publish
        assert await worker_control.restart_worker_container("wa", 1) == "http://worker"

    assert len(calls) == 3 and len(set(calls)) == 1
    assert calls[0] != threading.get_ident()


@pytest.mark.parametrize("channel", ["wa", "max"])
def test_the_worker_endpoint_matches_the_container_manager(channel: str):
    """D-07: адрес шва совпадает с адресом, который называет менеджер контейнера канала."""
    from app.services import max_container_manager, wa_container_manager, worker_control

    manager = {"wa": wa_container_manager, "max": max_container_manager}[channel]
    assert worker_control.worker_endpoint(channel, 7) == manager._container_endpoint(
        manager.get_container_name(7)
    )


def test_the_start_task_names_match_the_registered_tasks():
    """D-07: имена задач шва — зарегистрированные имена `start_*_worker`."""
    from app.services.worker_control import WORKER_START_TASKS
    from app.worker.tasks import start_max_worker, start_wa_worker

    assert WORKER_START_TASKS == {"wa": start_wa_worker.name, "max": start_max_worker.name}


def test_the_worker_control_module_never_imports_the_docker_sdk():
    """D-07, OPS-01: шов не ввозит SDK Docker, модули менеджеров и `app.worker.tasks` (разбор дерева)."""
    source = Path(__file__).resolve().parents[2] / "app" / "services" / "worker_control.py"
    imported: list[str] = []
    for node in ast.walk(ast.parse(source.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            imported.append(module)
            imported.extend(f"{module}.{alias.name}" for alias in node.names)

    banned = [
        name
        for name in imported
        if name == "docker"
        or name.startswith("docker.")
        or name.endswith("container_manager")
        or name == "app.worker.tasks"
    ]
    assert not banned, f"шов ввозит запрещённое: {banned}"


@pytest.mark.asyncio
async def test_the_suite_never_reaches_the_real_queue(
    _worker_queue_is_closed_in_the_suite, authed_client: AsyncClient, db_session: AsyncSession, owner: User
):
    """T-22-18: суита не достаёт до настоящей очереди ни швом, ни прямым `celery.send_task`.

    Порядок утверждений несущий: метка замка — ПЕРВОЙ, чтобы сломанный замок никогда не
    довёл прогон до настоящей постановки.
    """
    from celery import Celery
    from celery.app import base as celery_base

    attempts = _worker_queue_is_closed_in_the_suite
    # (а) замок класса на месте
    if getattr(celery_base.Celery.send_task, "_closed_in_the_suite", False) is not True:
        pytest.fail("замок Celery.send_task снят — дальше правило не идёт, чтобы не постучаться в брокер .env")

    # (б) шов: без подделки — закрытая очередь; с подделкой — её приложение
    from app.services import worker_control

    with pytest.raises(ConnectionError, match="очередь воркеров в суите закрыта"):
        worker_control._task_queue().send_task("x")
    with fake_queue() as send_task:
        assert worker_control._task_queue().send_task is send_task

    # (в) прямая постановка настоящего приложения на брокер не-memory:// закрыта; memory:// — открыта
    attempts.clear()
    closed = Celery("probe-closed", broker="redis://127.0.0.1:1/0", set_as_current=False)
    with pytest.raises(ConnectionError, match="очередь воркеров в суите закрыта"):
        closed.send_task("x")
    assert "x" in attempts
    opened = Celery("probe-open", broker="memory://", set_as_current=False)
    opened.send_task("x")

    # (г) путь `POST /accounts/{id}/retry-sync` без подделки очереди доходит до закрытой двери
    attempts.clear()
    account_id = await seed_account(db_session, owner.id, "wa", status="sync_failed")
    # Настоящий модуль очереди ввозится БЕЗ `.env`: настройки подставлены явно (брокер — мёртвый
    # порт), а `get_settings` не кэшируется для соседей. Ввезённый здесь модуль убирается из
    # `sys.modules` после правила (и только он: остальные модули библиотеки остаются).
    queue_module_was_loaded = "app.worker.celery_app" in sys.modules
    from app.config import Settings

    probe_settings = Settings(
        _env_file=None,
        database_url="sqlite+aiosqlite:///:memory:",
        secret_key="test-secret-key",
        redis_url="redis://127.0.0.1:1/0",
    )
    try:
        with patch("app.config.get_settings", return_value=probe_settings), docker_spy(
            "wa"
        ), worker_http("wa", health=[200]):
            try:
                await authed_client.post(f"/accounts/{account_id}/retry-sync")
            except Exception:
                # Исход ответа не судится: отказ закрытой двери стоит вне `try` обработчика.
                pass
    finally:
        if not queue_module_was_loaded:
            sys.modules.pop("app.worker.celery_app", None)
    assert "app.worker.tasks.sync_wa_groups" in attempts, (
        "постановка повтора синхронизации не дошла до закрытой двери"
    )


# ---------------------------------------------------------------------------
# Синхронизация групп и её повтор (Фаза 22, план 22-06; D-07, D-08): адрес воркера
# приходит от шва, `web` не лезет в Docker. Код ответа с числом 302 здесь не
# сравнивается (число гейта пар не двигается): исход перехода — заголовок `location`.
# ---------------------------------------------------------------------------


async def _groups_of(db: AsyncSession, account_id: int) -> list:
    from app.models.group import Group

    db.expire_all()
    result = await db.execute(select(Group).where(Group.account_id == account_id))
    return list(result.scalars().all())


@pytest.mark.asyncio
async def test_syncing_whatsapp_groups_does_not_touch_docker(
    authed_client: AsyncClient, db_session: AsyncSession, owner: User
):
    """OPS-01, D-07: синхронизация групп WhatsApp берёт адрес воркера у шва, а не поднимает его через Docker."""
    account_id = await seed_account(db_session, owner.id, "wa", status="active")

    with docker_spy("wa") as docker, worker_http("wa", health=[200]) as client:
        response = await authed_client.post(f"/accounts/{account_id}/sync-groups")

    assert not docker.called, "синхронизация групп WhatsApp подняла воркер через Docker"
    group_urls = [url for url in _requested_urls(client.get.call_args_list) if url.endswith("/groups")]
    assert group_urls and all(url.startswith(f"http://wa-worker-{account_id}:3000/") for url in group_urls), (
        "запрос состава групп ушёл не на адрес воркера аккаунта"
    )
    assert response.headers["location"] == f"/accounts/{account_id}/groups"
    assert [g.group_external_id for g in await _groups_of(db_session, account_id)] == ["seam@g.us"]


@pytest.mark.asyncio
async def test_syncing_max_groups_does_not_touch_docker(
    authed_client: AsyncClient, db_session: AsyncSession, owner: User
):
    """OPS-01, D-07: синхронизация групп MAX берёт адрес воркера у шва, а не поднимает его через Docker."""
    account_id = await seed_account(db_session, owner.id, "max", status="active")

    with docker_spy("max") as docker, worker_http("max", health=[200]) as client:
        response = await authed_client.post(f"/accounts/{account_id}/sync-groups")

    assert not docker.called, "синхронизация групп MAX подняла воркер через Docker"
    group_urls = [url for url in _requested_urls(client.get.call_args_list) if url.endswith("/groups")]
    assert group_urls and all(url.startswith(f"http://max-worker-{account_id}:3000/") for url in group_urls), (
        "запрос состава групп ушёл не на адрес воркера аккаунта"
    )
    assert response.headers["location"] == f"/accounts/{account_id}/groups"
    assert [g.group_external_id for g in await _groups_of(db_session, account_id)] == ["seam@g.us"]


@pytest.mark.asyncio
async def test_a_sync_with_no_worker_records_its_own_words_on_the_account(
    authed_client: AsyncClient, db_session: AsyncSession, owner: User
):
    """D-08, T-22-27: без воркера синхронизация пишет отказ на аккаунт, группы целы, заявка освобождена."""
    from app.application.accounts.group_resync import parse_sync_result
    from app.pages import accounts as accounts_pages
    from tests.conftest import seed_group

    account_id = await seed_account(db_session, owner.id, "wa", status="active")
    existing = await seed_group(db_session, account_id, owner.id, group_external_id="old@g.us")
    existing_id = existing.id

    with docker_spy("wa") as docker, worker_http("wa", health=[200]), worker_down("not_ready"):
        response = await authed_client.post(f"/accounts/{account_id}/sync-groups")

    assert response.headers["location"] == f"/accounts/{account_id}/groups"
    assert not docker.called, "синхронизация без воркера полезла в Docker"

    db_session.expire_all()
    account = await db_session.get(MessengerAccount, account_id)
    result = parse_sync_result(account.last_sync_result)
    assert result is not None and result["error"], "отказ синхронизации не лёг на аккаунт"

    from app.models.group import Group

    group = await db_session.get(Group, existing_id)
    assert group is not None and group.missing_since is None, "сбой воркера выглядит как исчезновение групп"
    assert account_id not in accounts_pages._SYNC_IN_FLIGHT, "заявка синхронизации осталась занятой"


@pytest.mark.asyncio
@pytest.mark.parametrize("channel", ["wa", "max"])
async def test_retrying_a_sync_does_not_touch_docker(
    channel: str, authed_client: AsyncClient, db_session: AsyncSession, owner: User
):
    """OPS-01, D-07: повтор синхронизации идёт по адресу воркера от шва, без Docker из `web`."""
    account_id = await seed_account(db_session, owner.id, channel, status="sync_failed")

    with docker_spy(channel) as docker, fake_queue() as send_task, worker_http(channel, health=[200]) as client:
        response = await authed_client.post(f"/accounts/{account_id}/retry-sync")

    assert not docker.called, "повтор синхронизации поднял воркер через Docker"
    assert [call.args[0] for call in client.post.call_args_list] == [
        f"http://{channel}-worker-{account_id}:3000/api/sessions/{account_id}/retry-sync"
    ], "запрос retry-sync ушёл не на адрес воркера аккаунта"
    send_task.assert_called_once_with(
        f"app.worker.tasks.sync_{channel}_groups", args=[account_id],
        ignore_result=True, retry=False,
    )
    db_session.expire_all()
    assert (await db_session.get(MessengerAccount, account_id)).status == "syncing"
    assert response.headers["location"] == f"/accounts/{account_id}/groups"


@pytest.mark.asyncio
@pytest.mark.parametrize("channel", ["wa", "max"])
async def test_a_retry_with_no_worker_still_hands_the_sync_to_the_queue(
    channel: str, authed_client: AsyncClient, db_session: AsyncSession, owner: User
):
    """D-08, T-22-35: без воркера повтор не падает: `syncing` и задача синхронизации в очереди, как до фазы."""
    account_id = await seed_account(db_session, owner.id, channel, status="sync_failed")

    with docker_spy(channel) as docker, worker_down("not_ready"), fake_queue() as send_task, worker_http(
        channel, health=[200]
    ) as client:
        response = await authed_client.post(f"/accounts/{account_id}/retry-sync")

    assert not client.post.called, "запрос retry-sync ушёл, хотя воркера нет"
    assert not docker.called, "повтор без воркера полез в Docker"
    send_task.assert_called_once_with(
        f"app.worker.tasks.sync_{channel}_groups", args=[account_id],
        kwargs={"restart_sync": True}, ignore_result=True, retry=False,
    )
    db_session.expire_all()
    assert (await db_session.get(MessengerAccount, account_id)).status == "syncing"
    assert response.headers["location"] == f"/accounts/{account_id}/groups"


@pytest.mark.asyncio
@pytest.mark.parametrize("channel", ["wa", "max"])
async def test_retry_stays_available_after_queue_publication_fails(
    channel: str, authed_client: AsyncClient, db_session: AsyncSession, owner: User,
):
    account_id = await seed_account(db_session, owner.id, channel, status="sync_failed")
    with worker_down("queue_unreachable"), fake_queue() as send_task:
        send_task.side_effect = ConnectionError("queue unavailable")
        response = await authed_client.post(f"/accounts/{account_id}/retry-sync")

    assert response.headers["location"] == f"/accounts/{account_id}/groups"
    db_session.expire_all()
    assert (await db_session.get(MessengerAccount, account_id)).status == "sync_failed"
