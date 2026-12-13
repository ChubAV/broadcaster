"""Границы доступа web к Docker (Фаза 22, OPS-01, D-07).

ЭТОТ ФАЙЛ ЗАЩИЩАЕТ НЕ КОД, А ГРАНИЦУ ДОВЕРИЯ, поэтому рассуждение выписано целиком.

1. `web` ПРИНИМАЕТ ВНЕШНИЙ ТРАФИК (`POST /api/billing/webhook`, формы, API). Сокет
   Docker в таком процессе — root-эквивалентный доступ к хосту при любой его
   компрометации. Фаза 22 выносит все пути к демону за очередь Celery: `web` ставит
   тонкую задачу, исполняет её `celery-worker-default` (шов
   `app/services/worker_control.py`).

2. ПРИЗНАК «ПУТИ К ДЕМОНУ В ПРОЦЕССЕ» — ЗАГРУЖЕННАЯ БИБЛИОТЕКА. Пока любой модуль
   страничного слоя ввозит модули менеджеров контейнеров (они ввозят `docker`), в
   процессе `web` лежит клиент демона, а правка одной строки возвращает путь к
   сокету незаметно для всех остальных тестов. Гейт превращает условие в
   утверждение: свежий интерпретатор ввозит приложение `web` так, как его ввозит
   боевой процесс, и печатает, какие модули Docker в нём оказались.

3. ИЗМЕРЕНИЕ ИДЁТ ПОДПРОЦЕССОМ, А НЕ ПРОВЕРКОЙ `sys.modules` ВНУТРИ СУИТЫ. Суита уже
   ввезла полдюжины модулей, и в её `sys.modules` `docker` лежит от соседних
   тестов; чистая проба видит только то, что тянет само приложение. Подпроцесс
   запускается БЕЗ ключа `-I`: изолированный режим убирает каталог запуска из
   `sys.path`, и `import app` не нашёл бы приложение. Корень репозитория — `cwd`.

4. ПАДЕНИЕ ВВОЗА — ОТДЕЛЬНОЕ УТВЕРЖДЕНИЕ. Ненулевой код выхода пробы не должен
   читаться как «Docker не загружен»: пустой список от упавшего процесса защищал бы
   ровно ничего. Поэтому код выхода проверяется первым, с `stderr` в сообщении.

⚠️ ЧЕГО ГЕЙТ НЕ ВИДИТ — ВЫПИСАНО, А НЕ ОСТАВЛЕНО НА ДОГАДКУ. Он утверждает о ВВОЗЕ
четырёх модулей (`app.main`, `app.pages.admin`, `app.pages.accounts`,
`app.services.worker_control`), а не о каждом ленивом ввозе внутри функции, который
сработает позже, и не о том, что вне образа `web` (развёртывание, подключённые тома
и сокет — это правило по файлам композиции плана 22-05). Ленивый ввоз внутри
обработчика этот гейт пропустит, пока обработчик не исполнен; его ловит разбор дерева
`test_the_container_api_lives_only_in_the_restart_handler`. Зелёный цвет здесь
значит «приложение не тащит Docker при запуске», и только.

ЗУБЫ ГЕЙТА ДОКАЗАНЫ, А НЕ ЗАЯВЛЕНЫ. Контроль
`test_control_the_probe_sees_the_docker_sdk_when_a_manager_is_imported` подаёт той же
пробе заведомый ввоз менеджера контейнеров и требует увидеть `docker`: проба, не
видящая SDK, дала бы зелёный гейт на любом дереве. Окружение пробы не достаёт до
живых служб (`REDIS_URL` указывает на закрытый порт, секреты — заглушки): ввоз
приложения не открывает соединений, а брокер владельца из `.env` в пробу не попадает.

Правило по Compose читает YAML с раскрытием якорей, чтобы увидеть унаследованные
тома. Сокет нужен celery-worker-default для управления воркерами. Гейт проверяет
ограничения web и использует celery-worker-default как положительный контроль.
"""

import json
import os
import posixpath
import subprocess
import sys
from pathlib import Path

import pytest

from tests.test_pages.test_https_asset_scheme import parse_compose

REPO_ROOT = Path(__file__).resolve().parents[2]

# Модули, которые ввозит боевой процесс `web` (страничный слой и шов воркеров).
_WEB_IMPORTS = (
    "app.main",
    "app.pages.admin",
    "app.pages.accounts",
    "app.services.worker_control",
)

# Проба печатает отсортированный JSON-список загруженных модулей, имя которых — `docker`,
# начинается с `docker.` либо оканчивается на `container_manager`.
_DOCKER_PROBE = """
import importlib, json, sys

for name in sys.argv[1:]:
    importlib.import_module(name)

hits = sorted(
    name
    for name in sys.modules
    if name == "docker"
    or name.startswith("docker.")
    or name.endswith("container_manager")
)
print(json.dumps(hits))
"""


def _probe_environment() -> dict[str, str]:
    """Окружение пробы: ни одна живая служба недостижима, секреты — заглушки."""
    env = dict(os.environ)
    env.update(
        {
            "REDIS_URL": "redis://127.0.0.1:1/0",
            "DATABASE_URL": "sqlite+aiosqlite:///:memory:",
            "SECRET_KEY": "probe-secret-key-not-used",
        }
    )
    return env


def _loaded_docker_modules(extra_imports: tuple[str, ...] = ()) -> list[str]:
    """Какие модули Docker загружает ввоз приложения `web` (+ `extra_imports`) в свежем процессе."""
    completed = subprocess.run(
        [sys.executable, "-c", _DOCKER_PROBE, *_WEB_IMPORTS, *extra_imports],
        cwd=REPO_ROOT,
        env=_probe_environment(),
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert completed.returncode == 0, (
        "проба ввоза упала — «Docker не загружен» из пустого списка здесь не следует: "
        f"код {completed.returncode}, stderr: {completed.stderr[-2000:]}"
    )
    return json.loads(completed.stdout.strip().splitlines()[-1])


def test_the_web_app_does_not_import_the_docker_sdk():
    """Ввоз приложения `web` не загружает ни `docker`, ни менеджеры контейнеров (OPS-01, D-07)."""
    loaded = _loaded_docker_modules()
    assert loaded == [], f"процесс web ввозит SDK Docker: {loaded}"


def test_control_the_probe_sees_the_docker_sdk_when_a_manager_is_imported():
    """Контроль зубов: проба видит `docker`, когда ввозится менеджер контейнеров."""
    loaded = _loaded_docker_modules(extra_imports=("app.services.wa_container_manager",))
    assert "docker" in loaded, (
        f"проба не видит SDK Docker даже при заведомом ввозе менеджера: {loaded}"
    )


COMPOSE_FILES = ("docker-compose.prod.yml", "docker-compose.yml")
SOCKET_NAMES = (
    "docker.sock",
    "containerd.sock",
    "podman.sock",
    "crio.sock",
    "cri-dockerd.sock",
)


def _load(name: str) -> dict:
    return parse_compose((REPO_ROOT / name).read_text(encoding="utf-8"))


def _service(compose: dict, name: str) -> dict:
    services = compose.get("services", {})
    assert name in services, f"сервис {name} не найден"
    return services[name]


HOST_DIRS_CONTAINING_SOCKET = {
    "/", "/var", "/var/run", "/run", "/var/lib", "/var/lib/docker", "/var/lib/containerd",
}
DANGEROUS_CAPS = {"ALL", "SYS_ADMIN", "SYS_PTRACE", "SYS_MODULE", "DAC_READ_SEARCH"}
HOST_MODES = ("pid", "network_mode", "userns_mode")


def _bind_source(volume: str | dict) -> str:
    if isinstance(volume, str):
        source, separator, _ = volume.partition(":")
        return source if separator else ""
    if volume.get("type") == "bind":
        return volume.get("source", "")
    return ""


def _mount_offences(
    compose: dict, service: str, seen: frozenset[str] = frozenset()
) -> list[str]:
    if service in seen:
        return []
    config = _service(compose, service)
    violations = []
    for volume in config.get("volumes", []):
        source = posixpath.normpath(_bind_source(volume))
        if source.endswith(SOCKET_NAMES) or source in HOST_DIRS_CONTAINING_SOCKET:
            violations.append(f"volume {volume!r}")

    for entry in config.get("volumes_from", []):
        if entry.startswith("container:"):
            violations.append(f"volumes_from {entry!r}")
            continue
        donor = entry.partition(":")[0]
        violations.extend(
            f"volumes_from {donor}: {violation}"
            for violation in _mount_offences(compose, donor, seen | {service})
        )
    return violations


def offences(compose: dict, service: str = "web") -> list[str]:
    """Проверка Compose по классам RESEARCH Q-K.

    Тома, DOCKER_HOST, привилегии и режимы хоста, capabilities, устройства,
    volumes_from. Владелец сокета celery-worker-default служит контролем,
    а результат гейта определяется только сервисом web.

    Проверка ограничена этими YAML-файлами. Для env_file, именованных томов
    с driver_opts, дополнительных Compose-файлов и ручного запуска нужны
    сведения о развёртывании.
    """
    config = _service(compose, service)
    violations = _mount_offences(compose, service)

    environment = config.get("environment", {})
    if isinstance(environment, list):
        environment = {entry.partition("=")[0] for entry in environment}
    if "DOCKER_HOST" in environment:
        violations.append("environment DOCKER_HOST")

    if config.get("privileged") is True:
        violations.append("privileged: true")
    for mode in HOST_MODES:
        if config.get(mode) == "host":
            violations.append(f"{mode}: host")
    for capability in config.get("cap_add", []):
        if capability.upper().removeprefix("CAP_") in DANGEROUS_CAPS:
            violations.append(f"cap_add {capability!r}")
    for device in config.get("devices", []):
        violations.append(f"devices {device!r}")

    return violations

@pytest.mark.parametrize("name", COMPOSE_FILES)
def test_web_has_no_root_equivalent_docker_access(name):
    violations = offences(_load(name))
    assert violations == [], f"web держит root-эквивалентный доступ к Docker: {violations}"


@pytest.mark.parametrize("name", COMPOSE_FILES)
def test_control_the_socket_owner_keeps_its_socket(name):
    violations = offences(_load(name), "celery-worker-default")
    assert any(item.startswith("volume ") and "docker.sock" in item for item in violations)


def test_control_a_lost_web_service_is_named_not_green():
    compose = _load("docker-compose.prod.yml")
    del compose["services"]["web"]
    with pytest.raises(AssertionError, match="сервис web не найден"):
        offences(compose)


# Каждый пример меняет только загруженный словарь. Docker не запускается.
_COMPOSE_CONTROLS = [
    pytest.param(
        {"volumes": [{"type": "bind", "source": "/var/run/docker.sock", "target": "/run/docker.sock"}]},
        id="long-bind",
    ),
    pytest.param({"volumes": ["/run/docker.sock:/var/run/docker.sock:ro"]}, id="read-only"),
    pytest.param({"volumes": ["/var/run:/var/run"]}, id="runtime-directory"),
    pytest.param({"volumes": ["/:/host"]}, id="host-root"),
    pytest.param({"environment": {"DOCKER_HOST": "tcp://proxy:2375"}}, id="docker-host-mapping"),
    pytest.param({"environment": ["DOCKER_HOST=tcp://proxy:2375"]}, id="docker-host-list"),
    pytest.param({"privileged": True}, id="privileged"),
    pytest.param({"pid": "host"}, id="pid-host"),
    pytest.param({"network_mode": "host"}, id="network-host"),
    pytest.param({"userns_mode": "host"}, id="userns-host"),
    pytest.param({"cap_add": ["SYS_ADMIN"]}, id="SYS_ADMIN"),
    pytest.param({"cap_add": ["CAP_SYS_ADMIN"]}, id="CAP_SYS_ADMIN"),
    pytest.param({"devices": ["/dev/kmsg:/dev/kmsg"]}, id="devices"),
]


@pytest.mark.parametrize(
    "change",
    [
        *_COMPOSE_CONTROLS,
        pytest.param({"volumes_from": ["celery-worker-default:ro"]}, id="volumes_from"),
        pytest.param(None, id="yaml-anchor"),
    ],
)
def test_control_every_root_equivalent_spelling_reddens_the_rule(change):
    name = "docker-compose.prod.yml"
    if change is None:
        original = (REPO_ROOT / name).read_text(encoding="utf-8")
        anchor = "x-app-base: &app-base\n"
        assert anchor in original
        compose = parse_compose(original.replace(
            anchor, anchor + "  volumes: [/var/run/docker.sock:/var/run/docker.sock]\n", 1
        ))
    else:
        compose = _load(name)
        _service(compose, "web").update(change)

    assert offences(compose), f"правило пропустило root-эквивалент: {change}"


@pytest.mark.parametrize("change", _COMPOSE_CONTROLS)
def test_control_the_same_spelling_on_another_service_stays_green(change):
    compose = _load("docker-compose.prod.yml")
    _service(compose, "celery-beat").update(change)

    assert offences(compose) == []


def test_volume_inheritance_does_not_inherit_the_donors_environment():
    compose = _load("docker-compose.prod.yml")
    _service(compose, "web")["volumes_from"] = ["celery-beat"]
    _service(compose, "celery-beat").update(
        volumes=["cache:/cache"], environment={"DOCKER_HOST": "tcp://proxy:2375"}
    )
    assert offences(compose) == []
