"""«Удаление аккаунта гасит его»: механизм — простой воркера, а не `web` (Фаза 22, план 22-04; D-08, критерий 5).

ПРЕДМЕТ — строка критерия 5 роадмапа «удаление аккаунта гасит его». Владелец формулировку
критерия не правил, поэтому механизм назван и закреплён ТАК, КАК ОН СУЩЕСТВУЕТ (RESEARCH Q-I):
`delete_account` (`app/application/accounts/use_cases.py`) контейнеров не трогает ни до фазы,
ни после; воркер удалённого аккаунта гасит себя сам по простою (`IDLE_SHUTDOWN_SEC="300"` у
обоих менеджеров, завершение по простою в `wa_worker/index.js` и `max_worker/main.py`), а вышедшие
контейнеры убирают `manage_wa_containers` / `manage_max_containers` на `celery-worker-default`
(`cleanup_exited_containers`). Удалённый аккаунт новой работы не получает — расписания
отвязаны (`detach_schedules_from_account`). Видимое следствие: воркер удалённого аккаунта
живёт до пяти минут простоя — как и до фазы.

ПОЧЕМУ ЗАКРЕПЛЕНИЕ, А НЕ RED. Фаза этот механизм не меняет (`git diff --stat 230fe872` по
файлам механизма пуст), поэтому правила зелены с первого прогона; зубы доказаны отрицательными
контролями мутацией (запись — в сводке плана): вызов шва на удалении краснит правило 1,
срок простоя `"0"` — правило 2, закомментированное завершение по простою — правило 3,
убранная уборка вышедших контейнеров — правило 4. «Гасить контейнер» из `web` вернули бы
ему путь к демону (T-22-33): правило 1 это запрещает.

КОД ОТВЕТА С ЧИСЛОМ 302 ЗДЕСЬ НЕ СРАВНИВАЕТСЯ: число сквозного гейта пар
(`PAIRED_302_ASSERTIONS_DECLARED`) не двигается; исход удаления — заголовок `location`.
Ничего не ввозит `app.worker.celery_app`: брокер владельца читается из `.env`.
"""

import ast
import re
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from docker.errors import NotFound
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.messenger_account import MessengerAccount
from app.models.user import User
from tests.account_label_support import seed_account
from tests.test_pages.test_connect_workers_via_celery import docker_spy

REPO_ROOT = Path(__file__).resolve().parents[2]

WA_WORKER_SOURCE = REPO_ROOT / "wa_worker" / "index.js"
MAX_WORKER_SOURCE = REPO_ROOT / "max_worker" / "main.py"
CELERY_TASKS_SOURCE = REPO_ROOT / "app" / "worker" / "tasks.py"

_MANAGER_MODULES = (
    "app.services.wa_container_manager",
    "app.services.max_container_manager",
)


@pytest.mark.asyncio
@pytest.mark.parametrize("channel", ["wa", "max"])
async def test_deleting_an_account_touches_neither_docker_nor_the_queue(
    channel: str,
    authed_client: AsyncClient,
    db_session: AsyncSession,
    _worker_queue_is_closed_in_the_suite,
):
    """Удаление аккаунта в `web` не трогает контейнер: ни Docker, ни шов, ни очередь (T-22-33)."""
    owner = (await db_session.execute(select(User))).scalars().first()
    account_id = await seed_account(db_session, owner.id, channel)

    def _refuse(*args, **kwargs):
        raise AssertionError("удаление аккаунта тронуло контейнер из web")

    with docker_spy(channel) as spy, patch(
        "app.services.worker_control.ensure_worker", AsyncMock(side_effect=_refuse)
    ) as ensure, patch(
        "app.services.worker_control.restart_worker_container",
        AsyncMock(side_effect=_refuse),
    ) as restart, patch(
        "app.services.wa_container_manager.stop_container", MagicMock(side_effect=_refuse)
    ) as wa_stop, patch(
        "app.services.max_container_manager.stop_container", MagicMock(side_effect=_refuse)
    ) as max_stop:
        response = await authed_client.post(
            f"/accounts/{account_id}/delete",
            headers={"Origin": "http://test"},
            follow_redirects=False,
        )

    assert response.headers["location"] == "/accounts"
    db_session.expire_all()
    assert await db_session.get(MessengerAccount, account_id) is None, "строка аккаунта осталась"
    touched = [
        mock
        for mock in (spy, ensure, restart, wa_stop, max_stop)
        if mock.called
    ]
    assert not touched, "удаление аккаунта тронуло контейнер из web"
    assert not _worker_queue_is_closed_in_the_suite, (
        "удаление аккаунта тронуло контейнер из web: очередь получила попытку "
        f"{list(_worker_queue_is_closed_in_the_suite)}"
    )


@pytest.mark.parametrize("manager_module", _MANAGER_MODULES)
def test_both_managers_start_the_worker_with_an_idle_shutdown(manager_module: str):
    """Оба менеджера поднимают воркер со сроком простоя: он гасит себя сам (`IDLE_SHUTDOWN_SEC`)."""
    import importlib

    manager = importlib.import_module(manager_module)
    client = MagicMock()
    client.containers.get.side_effect = NotFound("not found")
    client.containers.run.return_value = MagicMock(short_id="abc123")

    with patch.object(manager, "_get_docker_client", return_value=client), patch.object(
        manager, "get_settings", return_value=MagicMock(redis_url="redis://localhost:6379/0")
    ):
        manager.start_container(7)

    environment = client.containers.run.call_args.kwargs["environment"]
    assert environment.get("IDLE_SHUTDOWN_SEC") == "300", (
        "воркер поднимается без срока простоя — удалённый аккаунт держал бы контейнер вечно"
    )


def _code_lines(path: Path, comment_prefix: str) -> list[str]:
    """Строки исходника без комментариев (строка, начинающаяся с префикса, отброшена)."""
    return [
        line
        for line in path.read_text(encoding="utf-8").splitlines()
        if not line.lstrip().startswith(comment_prefix)
    ]


def test_both_workers_shut_themselves_down_when_idle():
    """Код воркеров завершает процесс по простою: срок читается из окружения, исход — выход."""
    js = _code_lines(WA_WORKER_SOURCE, "//")
    assert any(
        re.search(r"\bIDLE_SHUTDOWN_SEC\b\s*=.*process\.env\.IDLE_SHUTDOWN_SEC", line) for line in js
    ), "wa_worker не читает срок простоя из окружения"
    assert any("gracefulShutdown('idle')" in line for line in js), (
        "wa_worker не завершается по простою"
    )

    py = _code_lines(MAX_WORKER_SOURCE, "#")
    assert any(
        re.search(r"\bIDLE_SHUTDOWN_SEC\b\s*=.*os\.environ", line) for line in py
    ), "max_worker не читает срок простоя из окружения"
    assert any(
        "idle_shutdown " in py[index]
        and py[index + 1].strip() == 'await graceful_shutdown("idle")'
        and py[index + 2].strip() == "return"
        for index in range(len(py) - 2)
    ), "max_worker не завершается по простою"


def test_the_container_sweeps_still_remove_exited_workers():
    """`manage_*_containers` на `celery-worker-default` убирают вышедшие контейнеры воркеров."""
    tree = ast.parse(CELERY_TASKS_SOURCE.read_text(encoding="utf-8"))
    bodies = {
        node.name: node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef)
        and node.name in ("manage_wa_containers", "manage_max_containers")
    }
    assert sorted(bodies) == ["manage_max_containers", "manage_wa_containers"], (
        f"уборщики контейнеров не найдены: {sorted(bodies)}"
    )
    for name, node in bodies.items():
        called = [
            child.func.id if isinstance(child.func, ast.Name) else child.func.attr
            for child in ast.walk(node)
            if isinstance(child, ast.Call)
            and isinstance(child.func, (ast.Name, ast.Attribute))
        ]
        assert "cleanup_exited_containers" in called, (
            f"{name} не убирает вышедшие контейнеры воркеров"
        )
