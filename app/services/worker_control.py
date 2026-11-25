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
суита подменяла функции в нём (идиома `app/pages/admin.py`, `WORKER_RESTART_MANAGERS`).
"""

import asyncio

import structlog
from starlette.concurrency import run_in_threadpool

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

# Сколько ждать готовности воркера после постановки задачи — прежний срок
# `wait_for_container_ready` менеджеров. Читается из модуля в момент вызова.
WORKER_READY_TIMEOUT_SECONDS = 30.0
# Шаг опроса `/health` во время ожидания.
WORKER_READY_POLL_SECONDS = 1.0
# Срок одного запроса `/health`.
WORKER_PROBE_TIMEOUT_SECONDS = 2.0

# Причины отказа — для журнала (на экран не выходят).
REASON_QUEUE_UNREACHABLE = "queue_unreachable"
REASON_NOT_READY = "not_ready"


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


async def _request_start(channel: str, account_id: int) -> None:
    """Поставить задачу старта воркера; отказ очереди — `WorkerUnavailable`."""
    try:
        await run_in_threadpool(
            _task_queue().send_task, WORKER_START_TASKS[channel], args=[account_id]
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
    if await _worker_answers(channel, endpoint):
        return endpoint

    await _request_start(channel, account_id)

    loop = asyncio.get_running_loop()
    started = loop.time()
    deadline = started + WORKER_READY_TIMEOUT_SECONDS
    while loop.time() < deadline:
        await asyncio.sleep(WORKER_READY_POLL_SECONDS)
        if await _worker_answers(channel, endpoint):
            return endpoint

    logger.warning(
        "worker_unavailable",
        channel=channel,
        account_id=account_id,
        reason=REASON_NOT_READY,
        waited_seconds=round(loop.time() - started, 1),
    )
    raise WorkerUnavailable(channel, account_id, REASON_NOT_READY)
