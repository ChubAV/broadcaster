import pytest
from httpx import ASGITransport, AsyncClient

from app.config import Settings
from app.main import create_app


def test_settings_defaults():
    s = Settings(
        _env_file=None,
        database_url="postgresql+asyncpg://u:p@localhost/db",
        redis_url="redis://localhost:6379/0",
        secret_key="test-secret",
    )
    assert s.app_name == "Broadcaster"
    assert s.database_url == "postgresql+asyncpg://u:p@localhost/db"
    assert s.secret_key == "test-secret"


def test_log_level_default():
    """LOG_LEVEL defaults to INFO."""
    from app.config import Settings
    s = Settings(
        _env_file=None,
        database_url="sqlite:///:memory:",
        secret_key="test",
    )
    assert s.log_level == "INFO"
    assert s.log_format == "json"


def test_log_level_override():
    """LOG_LEVEL can be set via env."""
    import os
    os.environ["LOG_LEVEL"] = "DEBUG"
    os.environ["LOG_FORMAT"] = "console"
    from app.config import Settings
    # _env_file=None отключает чтение файла .env, но НЕ переменные окружения —
    # именно их этот тест и проверяет.
    s = Settings(
        _env_file=None,
        database_url="sqlite:///:memory:",
        secret_key="test",
    )
    assert s.log_level == "DEBUG"
    assert s.log_format == "console"
    del os.environ["LOG_LEVEL"]
    del os.environ["LOG_FORMAT"]


@pytest.mark.asyncio
@pytest.mark.parametrize("value", ["0.05", "abc", "-5"])
async def test_the_app_starts_with_an_implausible_price(value):
    """Приложение стартует с ЛЮБОЙ ценой: правдоподобие судит оплата, а не запуск.

    Запрет Фазы 5 (`05-28-PLAN.md`, `05-34-PLAN.md`) на стартовую валидацию цены:
    проверка идёт в работе, на каждом платеже, и видит текущее значение.
    """
    settings = Settings(
        _env_file=None,
        database_url="sqlite+aiosqlite:///:memory:",
        secret_key="t",
        subscription_price=value,
    )
    assert settings.subscription_price == value

    app = create_app(settings=settings)
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        response = await client.get("/health")

    assert response.status_code == 200
