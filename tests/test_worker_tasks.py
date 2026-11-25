import json
import pytest
from unittest.mock import MagicMock, patch, call

from app.application.scheduling.use_cases import DispatchTask
from app.worker.tasks import dispatch_send_tasks


@pytest.mark.asyncio
async def test_dispatch_wa_to_redis_queues():
    """WhatsApp tasks are dispatched to Redis per-account queues."""
    mock_redis = MagicMock()
    mock_pipe = MagicMock()
    mock_redis.pipeline.return_value = mock_pipe

    mock_settings = MagicMock()
    mock_settings.redis_url = "redis://localhost:6379/0"

    with patch("app.worker.tasks.send_telegram_message", MagicMock()):
        with patch("app.worker.tasks.get_settings", return_value=mock_settings):
            with patch("redis.from_url", return_value=mock_redis):
                await dispatch_send_tasks(
                    tasks_to_dispatch=[
                        DispatchTask(type="wa", ad_id=1, group_id=10, account_id=5, schedule_id=1,
                                     user_id=100, ad_text="text1", ad_title="title1",
                                     group_external_id="ext10", group_name="group10"),
                        DispatchTask(type="wa", ad_id=2, group_id=20, account_id=5, schedule_id=2,
                                     user_id=100, ad_text="text2", ad_title="title2",
                                     group_external_id="ext20", group_name="group20"),
                        DispatchTask(type="wa", ad_id=3, group_id=30, account_id=7, schedule_id=3,
                                     user_id=101, ad_text="text3", ad_title="title3",
                                     group_external_id="ext30", group_name="group30"),
                    ],
                )

    # Should push to wa:queue:{account_id} keys
    rpush_calls = [c for c in mock_pipe.method_calls if c[0] == "rpush"]
    assert len(rpush_calls) == 3

    # Verify queue keys
    queue_keys = [c[1][0] for c in rpush_calls]
    assert queue_keys.count("wa:queue:5") == 2
    assert queue_keys.count("wa:queue:7") == 1

    # Verify payloads contain expected fields
    for c in rpush_calls:
        payload = json.loads(c[1][1])
        assert "task_id" in payload
        assert "ad_id" in payload
        assert "created_at" in payload

    # Active accounts set updated
    sadd_calls = [c for c in mock_pipe.method_calls if c[0] == "sadd"]
    assert len(sadd_calls) == 2  # once for account 5, once for account 7

    mock_pipe.execute.assert_called_once()
    mock_redis.close.assert_called_once()


def test_manage_max_containers_uses_heartbeat_aware_assurance_for_pending_work():
    from app.worker.tasks import manage_max_containers

    redis = MagicMock()
    redis.smembers.return_value = {"7"}
    redis.llen.return_value = 1
    settings = MagicMock(redis_url="redis://localhost:6379/0")

    with patch("app.worker.tasks.get_settings", return_value=settings), patch(
        "redis.from_url", return_value=redis
    ), patch(
        "app.services.max_container_manager.ensure_container_for_pending_work",
        return_value="http://max-worker-7:3000",
    ) as ensure, patch("app.services.max_container_manager.cleanup_exited_containers"):
        manage_max_containers()

    ensure.assert_called_once_with(7, redis)
    redis.set.assert_called_once_with("max:endpoint:7", "http://max-worker-7:3000", ex=420)


def test_manage_max_containers_does_not_restart_empty_queue():
    from app.worker.tasks import manage_max_containers

    redis = MagicMock()
    redis.smembers.return_value = {"7"}
    redis.llen.return_value = 0
    settings = MagicMock(redis_url="redis://localhost:6379/0")

    with patch("app.worker.tasks.get_settings", return_value=settings), patch(
        "redis.from_url", return_value=redis
    ), patch("app.services.max_container_manager.ensure_container_for_pending_work") as ensure, patch(
        "app.services.max_container_manager.cleanup_exited_containers"
    ):
        manage_max_containers()

    ensure.assert_not_called()
    redis.srem.assert_called_once_with("max:active_accounts", 7)
    redis.delete.assert_called_once_with("max:endpoint:7")
    redis.close.assert_called_once()


def test_manage_max_containers_clears_endpoint_when_replacement_is_unsafe():
    from app.worker.tasks import manage_max_containers

    redis = MagicMock()
    redis.smembers.return_value = {"7"}
    redis.llen.return_value = 1
    settings = MagicMock(redis_url="redis://localhost:6379/0")

    with patch("app.worker.tasks.get_settings", return_value=settings), patch(
        "redis.from_url", return_value=redis
    ), patch(
        "app.services.max_container_manager.ensure_container_for_pending_work", return_value=None
    ), patch("app.services.max_container_manager.cleanup_exited_containers"):
        manage_max_containers()

    redis.delete.assert_called_once_with("max:endpoint:7")


@pytest.mark.asyncio
async def test_dispatch_telegram_to_telegram_queue():
    """Telegram tasks are dispatched to the 'telegram' queue."""
    dispatched = []

    mock_task = MagicMock()
    mock_task.apply_async = lambda *a, **kw: dispatched.append(kw.get("queue"))

    mock_settings = MagicMock()
    mock_settings.redis_url = "redis://localhost:6379/0"

    with patch("app.worker.tasks.send_telegram_message", mock_task):
        with patch("app.worker.tasks.get_settings", return_value=mock_settings):
            await dispatch_send_tasks(
                tasks_to_dispatch=[
                    DispatchTask(type="tg_user", ad_id=1, group_id=10, account_id=3, schedule_id=1),
                ],
            )

    assert dispatched == ["telegram"]


@pytest.mark.asyncio
async def test_dispatch_mixed_types():
    """Mixed messenger types: TG to Celery, WA to Redis."""
    tg_dispatched = []

    mock_tg = MagicMock()
    mock_tg.apply_async = lambda *a, **kw: tg_dispatched.append(kw.get("queue"))

    mock_redis = MagicMock()
    mock_pipe = MagicMock()
    mock_redis.pipeline.return_value = mock_pipe

    mock_settings = MagicMock()
    mock_settings.redis_url = "redis://localhost:6379/0"

    with patch("app.worker.tasks.send_telegram_message", mock_tg):
        with patch("app.worker.tasks.get_settings", return_value=mock_settings):
            with patch("redis.from_url", return_value=mock_redis):
                await dispatch_send_tasks(
                    tasks_to_dispatch=[
                        DispatchTask(type="wa", ad_id=1, group_id=10, account_id=5, schedule_id=1,
                                     user_id=100, ad_text="text1", ad_title="title1",
                                     group_external_id="ext10", group_name="group10"),
                        DispatchTask(type="tg_user", ad_id=2, group_id=20, account_id=3, schedule_id=2),
                        DispatchTask(type="wa", ad_id=3, group_id=30, account_id=5, schedule_id=3,
                                     user_id=100, ad_text="text3", ad_title="title3",
                                     group_external_id="ext30", group_name="group30"),
                    ],
                )

    # TG task goes to Celery
    assert tg_dispatched == ["telegram"]

    # WA tasks go to Redis
    rpush_calls = [c for c in mock_pipe.method_calls if c[0] == "rpush"]
    assert len(rpush_calls) == 2
    assert all(c[1][0] == "wa:queue:5" for c in rpush_calls)

    mock_pipe.execute.assert_called_once()


# ---------------------------------------------------------------------------
# Тонкие задачи старта воркера (Фаза 22, план 22-03; OPS-01, D-07).
#
# Задачу ставит `web`, и скомпрометированный `web` не должен подсунуть менеджеру
# контейнеров ничего, кроме номера аккаунта: json-сериализатор Celery пропустил бы
# строку, поэтому тип проверяет сама задача.
# ---------------------------------------------------------------------------

_START_TASKS = {
    "wa": ("start_wa_worker", "app.services.wa_container_manager", "app.services.max_container_manager"),
    "max": ("start_max_worker", "app.services.max_container_manager", "app.services.wa_container_manager"),
}


def _start_task(channel: str):
    import app.worker.tasks as tasks

    return getattr(tasks, _START_TASKS[channel][0])


def _assert_starts_only_its_own_container(channel: str) -> None:
    """Задача канала зовёт ровно `start_container(7)` СВОЕГО менеджера и ничего больше."""
    _, own, other = _START_TASKS[channel]
    endpoint = f"http://{channel}-worker-7:3000"

    with patch(f"{own}.start_container", return_value=endpoint) as start, patch(
        f"{own}.stop_container"
    ) as stop, patch(f"{own}.cleanup_exited_containers") as cleanup, patch(
        f"{other}.start_container"
    ) as foreign:
        assert _start_task(channel)(7) == endpoint

    start.assert_called_once_with(7)
    assert not stop.called and not cleanup.called, "задача старта тронула остановку или уборку контейнеров"
    assert not foreign.called, "задача канала подняла контейнер чужого канала"


def test_start_wa_worker_starts_only_its_own_container():
    """D-07: `start_wa_worker(7)` — ровно `start_container(7)` менеджера WhatsApp."""
    _assert_starts_only_its_own_container("wa")


def test_start_max_worker_starts_only_its_own_container():
    """D-07: `start_max_worker(7)` — ровно `start_container(7)` менеджера MAX."""
    _assert_starts_only_its_own_container("max")


@pytest.mark.parametrize("channel", ["wa", "max"])
@pytest.mark.parametrize(
    "value",
    ["7", 7.0, True, None, "1; docker run -v /:/host"],
    ids=["string", "float", "bool", "none", "injection"],
)
def test_start_tasks_refuse_a_non_integer_account_id(channel, value):
    """D-07, T-22-15: нецелый идентификатор — `TypeError` до обращения к менеджеру."""
    _, own, _ = _START_TASKS[channel]
    raised = False

    with patch(f"{own}.start_container") as start:
        try:
            _start_task(channel)(value)
        except TypeError:
            raised = True

    assert raised and not start.called, "задача приняла нецелый идентификатор аккаунта"
