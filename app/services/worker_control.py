"""Шов `web` → воркеры WhatsApp и MAX без Docker (Фаза 22, OPS-01; D-07, D-08).

ЗАЧЕМ ШОВ. Процесс `web` принимает внешний трафик (`POST /api/billing/webhook`), и
сокет Docker в нём — root-эквивалентный доступ к хосту при любой компрометации.
Поэтому `web` не управляет контейнерами сам: он СТАВИТ ТОНКУЮ ЗАДАЧУ Celery
(`start_wa_worker` / `start_max_worker`), а исполняет её `celery-worker-default`,
где сокет остаётся. Задача принимает один целый номер аккаунта; образ, сеть, тома и
команда — константы менеджеров контейнеров, а не аргументы.

ЧЕГО МОДУЛЬ НЕ ВВОЗИТ: SDK Docker, модули менеджеров контейнеров и `app.worker.tasks`
(правило `test_the_worker_control_module_never_imports_the_docker_sdk` читает дерево
разбора, а не память). Ввоз любого из них снова протащил бы Docker в `web`.

АДРЕС ВОРКЕРА ДЕТЕРМИНИРОВАН: оба менеджера называют контейнер `{wa|max}-worker-{id}`
и слушают порт 3000, поэтому `http://{wa|max}-worker-{id}:3000` известен без Docker и
без ключа Redis `wa:endpoint:*` (устаревший ключ не может увести на мёртвый
контейнер). Совпадение с менеджерами закреплено правилом
`test_the_worker_endpoint_matches_the_container_manager`.

ОЖИДАНИЕ ГОТОВНОСТИ — В `web`, АСИНХРОННО (RESEARCH Pattern 3, Pitfall 8): у
`celery-worker-default` `--concurrency=2`, и задача, ждущая воркер до ~30 с, съела бы
слот. Задача — секунды; опрос `GET /health` идёт здесь, на `await`, цикл событий
свободен (D-08). Постановка — `send_task` в пуле потоков: медленный брокер не держит цикл.

ОТКАЗ — `WorkerUnavailable` с ФИКСИРОВАННЫМ сообщением: на экран через существующие
строки ошибок обработчиков попадает только оно; адрес воркера и текст чужого
исключения — только в журнал (T-22-19).

⚠️ `web` ВВОЗИТ ЭТОТ МОДУЛЬ ЦЕЛИКОМ (`from app.services import worker_control`), чтобы
суита подменяла функции в нём (идиома `app/pages/admin.py` и `app/pages/accounts.py`).
"""

import asyncio
from datetime import datetime, timedelta, timezone
from time import monotonic

import structlog
from celery.exceptions import TimeoutError as CeleryTimeoutError

# Каналы целиком, а не имена функций: клиент канала берётся В МОМЕНТ вызова, поэтому
# подмена `get_http_client` в суите достаёт и до шва.
from app.messengers import max as max_messenger, whatsapp as whatsapp_messenger

logger = structlog.get_logger(__name__)

CHANNEL_WA = "wa"
CHANNEL_MAX = "max"

# Имена зарегистрированных задач Celery по каналам. Контракт между образами `web` и
# `celery-worker-default`: до перезапуска воркера с новым образом задача не
# разбирается (RESEARCH Pitfall 9). Совпадение с регистрацией — правило
# `test_the_start_task_names_match_the_registered_tasks`.
WORKER_START_TASKS = {
    CHANNEL_WA: "app.worker.tasks.start_wa_worker",
    CHANNEL_MAX: "app.worker.tasks.start_max_worker",
}

# Адрес воркера канала: имя контейнера менеджера + порт 3000 (`_container_endpoint`).
WORKER_ENDPOINT_TEMPLATES = {
    CHANNEL_WA: "http://wa-worker-{account_id}:3000",
    CHANNEL_MAX: "http://max-worker-{account_id}:3000",
}

# Общий срок проверки готовности, включая постановку задачи.
WORKER_READY_TIMEOUT_SECONDS = 30.0
# Шаг опроса `/health` во время ожидания.
WORKER_READY_POLL_SECONDS = 1.0
# Срок одного запроса `/health`.
WORKER_PROBE_TIMEOUT_SECONDS = 2.0

# Общий срок перезапуска, включая постановку задачи и ожидание её результата.
WORKER_RESTART_RESULT_TIMEOUT_SECONDS = 20.0
GROUP_SYNC_PUBLISH_TIMEOUT_SECONDS = 5.0

# Причины отказа — для журнала (на экран не выходят).
REASON_QUEUE_UNREACHABLE = "queue_unreachable"
REASON_NOT_READY = "not_ready"
# Перезапуск: исполнитель (`celery-worker-default`) не ответил за срок.
REASON_EXECUTOR_TIMEOUT = "executor_timeout"
# Перезапуск: задача упала в воркере либо вернула пустой адрес (контейнер не создан).
REASON_START_FAILED = "start_failed"


class WorkerUnavailable(Exception):
    """Воркер не поднялся: очередь недоступна или готовность не наступила в срок."""

    MESSAGE = "воркер не поднялся вовремя"

    def __init__(self, channel: str, account_id: int, reason: str):
        super().__init__(self.MESSAGE)
        self.channel = channel
        self.account_id = account_id
        self.reason = reason


def worker_endpoint(channel: str, account_id: int) -> str:
    """Адрес воркера канала; неизвестный канал — `ValueError`, а не догадка."""
    try:
        template = WORKER_ENDPOINT_TEMPLATES[channel]
    except KeyError:
        raise ValueError(f"неизвестный канал воркера: {channel!r}") from None
    return template.format(account_id=account_id)


def _task_queue():
    """Приложение Celery. Ввоз ленивый: суита подменяет `app.worker.celery_app` в `sys.modules`."""
    from app.worker.celery_app import celery

    return celery


def _messenger_module(channel: str):
    return {CHANNEL_WA: whatsapp_messenger, CHANNEL_MAX: max_messenger}[channel]


async def _worker_answers(channel: str, endpoint: str) -> bool:
    """Отвечает ли воркер на `GET {endpoint}/health` кодом 200; любой отказ — `False`."""
    try:
        client = _messenger_module(channel).get_http_client()
        response = await client.get(f"{endpoint}/health", timeout=WORKER_PROBE_TIMEOUT_SECONDS)
    except Exception:
        return False
    return response.status_code == 200


def _publish_without_result(task_name: str, account_id: int, **options) -> None:
    # Redis result subscription and destruction both belong to the publisher thread.
    _task_queue().send_task(task_name, args=[account_id], ignore_result=True, retry=False, **options)


async def enqueue_group_sync(channel: str, account_id: int, *, restart_sync: bool = False) -> None:
    options = {"kwargs": {"restart_sync": True}} if restart_sync else {}
    try:
        await asyncio.wait_for(
            asyncio.to_thread(
                _publish_without_result, f"app.worker.tasks.sync_{channel}_groups", account_id,
                **options,
            ),
            timeout=GROUP_SYNC_PUBLISH_TIMEOUT_SECONDS,
        )
    except Exception as exc:
        logger.warning(
            "group_sync_queue_unavailable", channel=channel, account_id=account_id,
            error_type=type(exc).__name__,
        )
        raise WorkerUnavailable(channel, account_id, REASON_QUEUE_UNREACHABLE) from exc


async def _request_start(channel: str, account_id: int, remaining: float) -> None:
    """Поставить задачу старта воркера; отказ очереди — `WorkerUnavailable`."""
    try:
        await asyncio.wait_for(
            asyncio.to_thread(
                _publish_without_result, WORKER_START_TASKS[channel], account_id,
                expires=datetime.now(timezone.utc) + timedelta(seconds=remaining),
            ),
            timeout=remaining,
        )
    except Exception as exc:
        logger.warning(
            "worker_unavailable",
            channel=channel,
            account_id=account_id,
            reason=REASON_QUEUE_UNREACHABLE,
            error_type=type(exc).__name__,
        )
        raise WorkerUnavailable(channel, account_id, REASON_QUEUE_UNREACHABLE) from exc
    logger.info("worker_start_requested", channel=channel, account_id=account_id)


async def ensure_worker(channel: str, account_id: int) -> str:
    """Адрес живого воркера аккаунта; при необходимости ставит задачу старта и ждёт `/health`.

    Docker не трогается. Отказ — `WorkerUnavailable` (очередь недоступна либо воркер не
    ответил за `WORKER_READY_TIMEOUT_SECONDS`).
    """
    endpoint = worker_endpoint(channel, account_id)
    loop = asyncio.get_running_loop()
    started = loop.time()
    deadline = started + WORKER_READY_TIMEOUT_SECONDS
    try:
        ready = await asyncio.wait_for(
            _worker_answers(channel, endpoint), deadline - loop.time()
        )
    except TimeoutError:
        ready = False
    if ready:
        return endpoint

    remaining = deadline - loop.time()
    if remaining > 0:
        await _request_start(channel, account_id, remaining)

    remaining = deadline - loop.time()
    while remaining > 0:
        await asyncio.sleep(min(remaining, WORKER_READY_POLL_SECONDS))
        try:
            ready = await asyncio.wait_for(
                _worker_answers(channel, endpoint), deadline - loop.time()
            )
        except TimeoutError:
            break
        if ready:
            return endpoint
        remaining = deadline - loop.time()

    logger.warning(
        "worker_unavailable",
        channel=channel,
        account_id=account_id,
        reason=REASON_NOT_READY,
        waited_seconds=round(loop.time() - started, 1),
    )
    raise WorkerUnavailable(channel, account_id, REASON_NOT_READY)


async def restart_worker_container(channel: str, account_id: int) -> str:
    """Перезапустить воркер аккаунта через очередь и вернуть его адрес (кнопка админки, D-07, D-08).

    Ставит ту же тонкую задачу, что и `ensure_worker`, но ждёт её РЕЗУЛЬТАТА:
    администратор нажал кнопку ради ответа «поднялся или нет». Docker не трогается.

    ЖДАТЬ В ПУЛЕ ПОТОКОВ И СО СРОКОМ (RESEARCH Pitfall 8, A6): `AsyncResult.get` —
    блокирующий вызов, в цикле событий он остановил бы весь веб-процесс; без срока
    лежащий `celery-worker-default` повесил бы запрос навсегда. Замер планировщика:
    приложение Celery с брокером `memory://` и бэкендом `cache+memory://`, `get(timeout=…)`
    из обычного потока выходит `celery.exceptions.TimeoutError` по сроку и запрета
    синхронного ожидания не поднимает.

    ОТКАЗЫ — `WorkerUnavailable` с причиной: `queue_unreachable` (постановка не
    удалась), `executor_timeout` (результат не пришёл за срок), `start_failed` (задача
    упала в воркере — Celery пробрасывает её исключение результатом — либо вернула
    пустой адрес). Журнал пишет вызывающий; текст чужого исключения наружу не выходит.

    ИМЯ СОДЕРЖИТ `container` НАМЕРЕННО: разбор дерева админки
    (`test_the_container_api_lives_only_in_the_restart_handler`) требует, чтобы
    множество функций, касающихся имён с `container`, было РОВНО обработчиком
    перезапуска; шов называется так и зовётся только оттуда.
    """
    if channel not in WORKER_START_TASKS:
        raise ValueError(f"неизвестный канал воркера: {channel!r}")

    deadline = monotonic() + WORKER_RESTART_RESULT_TIMEOUT_SECONDS
    try:
        return await asyncio.wait_for(
            asyncio.to_thread(_restart_on_broker, channel, account_id, deadline),
            timeout=WORKER_RESTART_RESULT_TIMEOUT_SECONDS,
        )
    except TimeoutError as exc:
        raise WorkerUnavailable(channel, account_id, REASON_EXECUTOR_TIMEOUT) from exc


def _restart_on_broker(channel: str, account_id: int, deadline: float) -> str:
    remaining = deadline - monotonic()
    if remaining <= 0:
        raise WorkerUnavailable(channel, account_id, REASON_EXECUTOR_TIMEOUT)
    try:
        result = _task_queue().send_task(
            WORKER_START_TASKS[channel], args=[account_id], retry=False,
            expires=datetime.now(timezone.utc) + timedelta(seconds=remaining),
        )
    except Exception as exc:
        raise WorkerUnavailable(channel, account_id, REASON_QUEUE_UNREACHABLE) from exc
    try:
        endpoint = result.get(timeout=max(0, deadline - monotonic()))
    except CeleryTimeoutError as exc:
        raise WorkerUnavailable(channel, account_id, REASON_EXECUTOR_TIMEOUT) from exc
    except Exception as exc:
        raise WorkerUnavailable(channel, account_id, REASON_START_FAILED) from exc
    finally:
        del result

    if not endpoint:
        raise WorkerUnavailable(channel, account_id, REASON_START_FAILED)
    return endpoint
