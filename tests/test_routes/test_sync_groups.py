import contextlib

import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.application.accounts.group_resync import UNEXPECTED_FAILURE_MESSAGE
from app.config import Settings
from app.database import Base
from app.dependencies import get_db, get_settings
from app.main import create_app
from app.models.group import Group
from app.models.messenger_account import MessengerAccount


@pytest_asyncio.fixture
async def sync_setup():
    """Full setup with db session factory for sync-groups tests."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    settings = Settings(
        _env_file=None,
        database_url="sqlite+aiosqlite:///:memory:",
        redis_url="redis://localhost:6379/0",
        secret_key="test-secret",
        telegram_api_id=12345,
        telegram_api_hash="test_api_hash",
    )
    app = create_app(settings=settings)

    async def override_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_settings] = lambda: settings

    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test", follow_redirects=True
    ) as client:
        yield client, session_factory

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


async def _login(client: AsyncClient) -> None:
    """Register and login via API + page forms, storing cookie on the client."""
    await client.post("/api/auth/register", json={
        "email": "sync@test.com", "password": "pass123", "name": "Sync User",
    })
    await client.post("/login", data={"email": "sync@test.com", "password": "pass123"})


async def _make_account(session_factory, *, email: str = "sync@test.com",
                        type_: str = "tg_user", status: str = "active") -> int:
    """Создаёт аккаунт указанного пользователя и возвращает его id."""
    from app.models.user import User

    async with session_factory() as session:
        user = (
            await session.execute(select(User).where(User.email == email))
        ).scalar_one()
        account = MessengerAccount(
            user_id=user.id,
            type=type_,
            credentials="session-string",
            status=status,
        )
        session.add(account)
        await session.commit()
        return account.id


async def _add_group(session_factory, account_id: int, external_id: str, name: str,
                     *, is_active: bool = True) -> int:
    """Кладёт группу в базу от имени владельца аккаунта."""
    async with session_factory() as session:
        account = await session.get(MessengerAccount, account_id)
        group = Group(
            user_id=account.user_id,
            account_id=account_id,
            messenger_type=account.type,
            group_external_id=external_id,
            name=name,
            is_active=is_active,
        )
        session.add(group)
        await session.commit()
        return group.id


async def _account_result(session_factory, account_id: int):
    """Возвращает (last_synced_at, разобранный last_sync_result) аккаунта."""
    from app.application.accounts.group_resync import parse_sync_result

    async with session_factory() as session:
        account = await session.get(MessengerAccount, account_id)
        return account.last_synced_at, parse_sync_result(account.last_sync_result)


@pytest.mark.asyncio
async def test_sync_groups_creates_groups(sync_setup):
    client, session_factory = sync_setup
    await _login(client)

    # Create tg_user account directly in DB
    async with session_factory() as session:
        # Find user
        from app.models.user import User

        user = (await session.execute(select(User))).scalar_one()
        account = MessengerAccount(
            user_id=user.id,
            type="tg_user",
            credentials="session-string",
            status="active",
        )
        session.add(account)
        await session.commit()
        account_id = account.id

    # Mock TelegramUserMessenger.get_groups
    mock_groups = [
        {"id": "-100111", "name": "Group A"},
        {"id": "-100222", "name": "Group B"},
    ]

    with patch(
        "app.pages.accounts.TelegramUserMessenger"
    ) as MockMessenger:
        instance = MockMessenger.return_value
        instance.get_groups = AsyncMock(return_value=mock_groups)

        resp = await client.post(f"/accounts/{account_id}/sync-groups")

    assert resp.status_code == 200  # followed redirect to /groups

    async with session_factory() as session:
        result = await session.execute(
            select(Group).where(Group.account_id == account_id).order_by(Group.id)
        )
        groups = result.scalars().all()
        assert len(groups) == 2
        assert groups[0].name == "Group A"
        assert groups[0].group_external_id == "-100111"
        assert groups[1].name == "Group B"
        assert groups[1].group_external_id == "-100222"


@pytest.mark.asyncio
async def test_sync_groups_uses_settings_api_credentials(sync_setup):
    """Verify that sync_groups passes api_id/api_hash from settings to TelegramUserMessenger."""
    client, session_factory = sync_setup
    await _login(client)

    async with session_factory() as session:
        from app.models.user import User

        user = (await session.execute(select(User))).scalar_one()
        account = MessengerAccount(
            user_id=user.id,
            type="tg_user",
            credentials="session-string",
            status="active",
        )
        session.add(account)
        await session.commit()
        account_id = account.id

    with patch(
        "app.pages.accounts.TelegramUserMessenger"
    ) as MockMessenger:
        instance = MockMessenger.return_value
        instance.get_groups = AsyncMock(return_value=[])

        await client.post(f"/accounts/{account_id}/sync-groups")

        MockMessenger.assert_called_once_with(
            session_string="session-string",
            api_id=12345,
            api_hash="test_api_hash",
        )


@pytest.mark.asyncio
async def test_sync_groups_always_uses_settings_credentials(sync_setup):
    """Sync groups always uses api_id/api_hash from settings, even when zero."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    # Settings with no telegram_api_id
    settings = Settings(
        _env_file=None,
        database_url="sqlite+aiosqlite:///:memory:",
        redis_url="redis://localhost:6379/0",
        secret_key="test-secret",
        telegram_api_id=0,
        telegram_api_hash="",
    )
    app = create_app(settings=settings)

    async def override_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_settings] = lambda: settings

    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport, base_url="http://test", follow_redirects=True
    ) as client:
        await client.post("/api/auth/register", json={
            "email": "fallback@test.com", "password": "pass123", "name": "Fallback User",
        })
        await client.post("/login", data={"email": "fallback@test.com", "password": "pass123"})

        async with session_factory() as session:
            from app.models.user import User

            user = (await session.execute(select(User))).scalar_one()
            account = MessengerAccount(
                user_id=user.id,
                type="tg_user",
                credentials="session-string",
                status="active",
            )
            session.add(account)
            await session.commit()
            account_id = account.id

        with patch(
            "app.pages.accounts.TelegramUserMessenger"
        ) as MockMessenger:
            instance = MockMessenger.return_value
            instance.get_groups = AsyncMock(return_value=[])

            await client.post(f"/accounts/{account_id}/sync-groups")

            MockMessenger.assert_called_once_with(
                session_string="session-string",
                api_id=0,
                api_hash="",
            )

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.mark.asyncio
async def test_sync_groups_skips_existing(sync_setup):
    client, session_factory = sync_setup
    await _login(client)

    # Create tg_user account and one existing group
    async with session_factory() as session:
        from app.models.user import User

        user = (await session.execute(select(User))).scalar_one()
        account = MessengerAccount(
            user_id=user.id,
            type="tg_user",
            credentials="session-string",
            status="active",
        )
        session.add(account)
        await session.flush()

        existing_group = Group(
            user_id=user.id,
            account_id=account.id,
            messenger_type="tg_user",
            group_external_id="-100111",
            name="Existing Group A",
        )
        session.add(existing_group)
        await session.commit()
        account_id = account.id

    mock_groups = [
        {"id": "-100111", "name": "Group A (updated name)"},
        {"id": "-100333", "name": "Group C"},
    ]

    with patch(
        "app.pages.accounts.TelegramUserMessenger"
    ) as MockMessenger:
        instance = MockMessenger.return_value
        instance.get_groups = AsyncMock(return_value=mock_groups)

        await client.post(f"/accounts/{account_id}/sync-groups")

    async with session_factory() as session:
        result = await session.execute(
            select(Group).where(Group.account_id == account_id).order_by(Group.id)
        )
        groups = result.scalars().all()
        # Should have 2: existing + new, no duplicate
        assert len(groups) == 2
        # D-11: имя существующей группы обновляется ответом мессенджера,
        # второй строки при этом не появляется
        assert groups[0].name == "Group A (updated name)"
        assert groups[0].group_external_id == "-100111"
        # New group created
        assert groups[1].name == "Group C"
        assert groups[1].group_external_id == "-100333"


# --- План 03-04: TG-синк через общий хелпер, результат на аккаунте (D-09…D-12) ---


@pytest.mark.asyncio
async def test_sync_records_result_on_account(sync_setup):
    """После успешного синка на аккаунте есть время синка и разбираемая сводка."""
    client, session_factory = sync_setup
    await _login(client)
    account_id = await _make_account(session_factory)

    mock_groups = [
        {"id": "-1", "name": "Один"},
        {"id": "-2", "name": "Два"},
        {"id": "-3", "name": "Три"},
    ]

    with patch("app.pages.accounts.TelegramUserMessenger") as MockMessenger:
        MockMessenger.return_value.get_groups = AsyncMock(return_value=mock_groups)
        await client.post(f"/accounts/{account_id}/sync-groups")

    async with session_factory() as session:
        groups = (
            await session.execute(select(Group).where(Group.account_id == account_id))
        ).scalars().all()
        assert len(groups) == 3

    last_synced_at, result = await _account_result(session_factory, account_id)
    assert last_synced_at is not None
    assert result is not None
    assert result["found"] == 3
    assert result["new"] == 3
    assert result["renamed"] == 0
    assert result["missing"] == 0
    assert result["error"] is None


@pytest.mark.asyncio
async def test_sync_renames_existing_group(sync_setup):
    """D-11: изменившееся в мессенджере имя доезжает до строки и считается."""
    client, session_factory = sync_setup
    await _login(client)
    account_id = await _make_account(session_factory)
    group_id = await _add_group(session_factory, account_id, "-1", "Старое имя")

    with patch("app.pages.accounts.TelegramUserMessenger") as MockMessenger:
        MockMessenger.return_value.get_groups = AsyncMock(
            return_value=[{"id": "-1", "name": "Новое имя"}]
        )
        await client.post(f"/accounts/{account_id}/sync-groups")

    async with session_factory() as session:
        group = await session.get(Group, group_id)
        assert group.name == "Новое имя"

    _, result = await _account_result(session_factory, account_id)
    assert result["renamed"] == 1
    assert result["new"] == 0


@pytest.mark.asyncio
async def test_sync_marks_missing_group_but_keeps_it(sync_setup):
    """D-11: не вернувшаяся группа помечается, но остаётся в базе.

    Ответ содержит ДРУГУЮ группу, а не пуст: пустой ответ при непустом составе
    отклоняется предохранителем `apply_group_resync` как вырожденный, и на нём
    эта проверка проходила бы по совсем другой ветке.
    """
    client, session_factory = sync_setup
    await _login(client)
    account_id = await _make_account(session_factory)
    group_id = await _add_group(session_factory, account_id, "-1", "Пропавшая")

    with patch("app.pages.accounts.TelegramUserMessenger") as MockMessenger:
        MockMessenger.return_value.get_groups = AsyncMock(
            return_value=[{"id": "-2", "name": "Оставшаяся"}]
        )
        await client.post(f"/accounts/{account_id}/sync-groups")

    async with session_factory() as session:
        group = await session.get(Group, group_id)
        assert group is not None, "синк не имеет права удалять группы пользователя"
        assert group.missing_since is not None

    _, result = await _account_result(session_factory, account_id)
    assert result["missing"] == 1


@pytest.mark.asyncio
async def test_sync_refuses_to_mark_everything_on_an_empty_response(sync_setup):
    """Пустой ответ при непустом составе не помечает НИ ОДНОЙ группы.

    Достижимо независимо от отказа адаптера: WA/MAX-мост при `state == "ready"`
    вправе положить в `groups` `null` или `[]`, а разлогиненная сессия отдаёт
    200 с пустым списком. Зелёная сводка «не найдено 42» на таком ответе
    обесценивала признак «не найдена при синке» целиком.
    """
    client, session_factory = sync_setup
    await _login(client)
    account_id = await _make_account(session_factory)
    first = await _add_group(session_factory, account_id, "-1", "Первая")
    second = await _add_group(session_factory, account_id, "-2", "Вторая")

    with patch("app.pages.accounts.TelegramUserMessenger") as MockMessenger:
        MockMessenger.return_value.get_groups = AsyncMock(return_value=[])
        await client.post(f"/accounts/{account_id}/sync-groups")

    async with session_factory() as session:
        for group_id in (first, second):
            group = await session.get(Group, group_id)
            assert group.missing_since is None

    _, result = await _account_result(session_factory, account_id)
    assert result["missing"] == 0
    assert result["error"], "вырожденный ответ обязан объяснить себя пользователю"


@pytest.mark.asyncio
async def test_sync_keeps_disabled_group_disabled(sync_setup):
    """D-11: включённость — выбор пользователя, синк её не переписывает."""
    client, session_factory = sync_setup
    await _login(client)
    account_id = await _make_account(session_factory)
    group_id = await _add_group(
        session_factory, account_id, "-1", "Выключенная", is_active=False
    )

    with patch("app.pages.accounts.TelegramUserMessenger") as MockMessenger:
        MockMessenger.return_value.get_groups = AsyncMock(
            return_value=[{"id": "-1", "name": "Выключенная"}]
        )
        await client.post(f"/accounts/{account_id}/sync-groups")

    async with session_factory() as session:
        group = await session.get(Group, group_id)
        assert group.is_active is False

    # Сводка обязана подтвердить, что группа была УВИДЕНА синком: иначе тест
    # зеленел бы и на пути, который до неё просто не дошёл.
    _, result = await _account_result(session_factory, account_id)
    assert result["found"] == 1
    assert result["new"] == 0


@pytest.mark.asyncio
async def test_sync_redirects_to_account_groups_screen(sync_setup):
    """Пользователь возвращается на экран групп ТОГО аккаунта, с которым работал."""
    client, session_factory = sync_setup
    await _login(client)
    account_id = await _make_account(session_factory)

    with patch("app.pages.accounts.TelegramUserMessenger") as MockMessenger:
        MockMessenger.return_value.get_groups = AsyncMock(return_value=[])
        resp = await client.post(
            f"/accounts/{account_id}/sync-groups", follow_redirects=False
        )

    assert resp.status_code == 302
    assert resp.headers["location"] == f"/accounts/{account_id}/groups"


@pytest.mark.asyncio
async def test_sync_while_syncing_does_not_touch_messenger(sync_setup):
    """Guard повторного запуска: второй запрос не идёт в мессенджер."""
    client, session_factory = sync_setup
    await _login(client)
    account_id = await _make_account(session_factory, status="syncing")

    with patch("app.pages.accounts.TelegramUserMessenger") as MockMessenger:
        resp = await client.post(
            f"/accounts/{account_id}/sync-groups", follow_redirects=False
        )

    assert resp.status_code == 302
    assert resp.headers["location"] == f"/accounts/{account_id}/groups"
    MockMessenger.assert_not_called()

    last_synced_at, result = await _account_result(session_factory, account_id)
    assert last_synced_at is None
    assert result is None


@pytest.mark.asyncio
async def test_sync_foreign_account_changes_nothing(sync_setup):
    """T-03-14: чужой account_id не запускает синк и не меняет состояния."""
    client, session_factory = sync_setup
    await _login(client)

    await client.post("/api/auth/register", json={
        "email": "other@test.com", "password": "pass123", "name": "Other User",
    })
    foreign_id = await _make_account(session_factory, email="other@test.com")

    with patch("app.pages.accounts.TelegramUserMessenger") as MockMessenger:
        resp = await client.post(
            f"/accounts/{foreign_id}/sync-groups", follow_redirects=False
        )

    assert resp.status_code == 302
    assert resp.headers["location"] == "/accounts"
    MockMessenger.assert_not_called()

    last_synced_at, result = await _account_result(session_factory, foreign_id)
    assert last_synced_at is None
    assert result is None
    async with session_factory() as session:
        groups = (
            await session.execute(select(Group).where(Group.account_id == foreign_id))
        ).scalars().all()
        assert groups == []


@pytest.mark.asyncio
async def test_sync_failure_is_recorded_not_swallowed(sync_setup):
    """Неожиданный отказ записывается на аккаунт — но СВОИМ текстом.

    `RuntimeError` ловит ШИРОКИЙ except, а туда долетает что угодно, включая
    `IntegrityError` с полным SQL и значениями параметров или адрес моста из
    менеджера контейнеров. Значение `error` шаблон печатает пользователю
    дословно, поэтому проверяется не только «отказ не потерян», но и «детали
    исключения на экран не уехали» (T-03-17). Исходный текст живёт в логе.
    """
    client, session_factory = sync_setup
    await _login(client)
    account_id = await _make_account(session_factory)

    with patch("app.pages.accounts.TelegramUserMessenger") as MockMessenger:
        MockMessenger.return_value.get_groups = AsyncMock(
            side_effect=RuntimeError("сессия Telegram протухла")
        )
        resp = await client.post(
            f"/accounts/{account_id}/sync-groups", follow_redirects=False
        )

    assert resp.status_code == 302
    assert resp.headers["location"] == f"/accounts/{account_id}/groups"

    last_synced_at, result = await _account_result(session_factory, account_id)
    # Провал не переставляет время последнего синка: аккаунт, у которого синк
    # не удавался ни разу, обязан остаться «синхронизация ещё не выполнялась».
    assert last_synced_at is None
    assert result is not None
    assert result["error"] == UNEXPECTED_FAILURE_MESSAGE
    assert "сессия Telegram протухла" not in result["error"], (
        "текст произвольного исключения уехал в пользовательскую плашку"
    )


@pytest.mark.asyncio
async def test_failed_first_sync_leaves_the_screen_saying_groups_not_fetched_yet(
    sync_setup,
):
    """Провал первого синка не превращает пустой экран в «Все группы удалены».

    Ветка пустого состояния различает «синк был, групп нет» и «синка не было»
    по `last_synced_at`. Пока провал переставлял эту колонку, аккаунт, у
    которого синхронизация не удавалась НИ РАЗУ, а групп никогда не было,
    получал утверждение об удалении — и следующий шаг пользователю
    предлагался неверный.
    """
    client, session_factory = sync_setup
    await _login(client)
    account_id = await _make_account(session_factory)

    with patch("app.pages.accounts.TelegramUserMessenger") as MockMessenger:
        MockMessenger.return_value.get_groups = AsyncMock(
            side_effect=RuntimeError("мост не ответил")
        )
        await client.post(f"/accounts/{account_id}/sync-groups")

    html = (await client.get(f"/accounts/{account_id}/groups")).text
    assert "Все группы удалены" not in html
    assert "Групп пока нет" in html
    # Шапка тоже обязана остаться честной — «только что» здесь было бы ложью
    # рядом с красной плашкой «Синхронизация не удалась».
    assert "синхронизация ещё не выполнялась" in html
    assert "Синхронизация не удалась" in html


@pytest.mark.asyncio
async def test_constraint_conflict_becomes_a_summary_not_a_json_five_hundred(
    sync_setup,
):
    """Гонка двойного нажатия заканчивается плашкой, а не сырым JSON-ом.

    Комментарий обработчика объявляет размен осознанным: «гонка заканчивается
    IntegrityError на коммите одного из двух запросов». Но пока коммит стоял вне
    `except`, исключение уходило в `generic_error_handler`, и пользователь,
    отправивший обычную HTML-форму, получал `{"detail": "Internal server
    error"}`. Хуже того, на аккаунт не ложилось НИЧЕГО — у отказа не оставалось
    следа в UI.

    Гонка воспроизводится подменой переинвентаризации: фейк добавляет вторую
    строку на ту же пару `(account_id, group_external_id)` — ровно то, что
    сделал бы параллельный запрос, прочитавший тот же состав.
    """
    client, session_factory = sync_setup
    await _login(client)
    account_id = await _make_account(session_factory)
    await _add_group(session_factory, account_id, "-100", "Уже записана")

    async def _fake_resync(session, account, fetched, **kwargs):
        session.add(
            Group(
                user_id=account.user_id,
                account_id=account.id,
                messenger_type=account.type,
                group_external_id="-100",
                name="Она же, второй раз",
            )
        )
        return None

    with patch("app.pages.accounts.TelegramUserMessenger") as MockMessenger, \
         patch("app.pages.accounts.apply_group_resync", side_effect=_fake_resync):
        MockMessenger.return_value.get_groups = AsyncMock(
            return_value=[{"id": "-100", "name": "Уже записана"}]
        )
        resp = await client.post(
            f"/accounts/{account_id}/sync-groups", follow_redirects=False
        )

    assert resp.status_code == 302, "конфликт ограничения обязан вернуть редирект"
    assert resp.headers["location"] == f"/accounts/{account_id}/groups"

    _, result = await _account_result(session_factory, account_id)
    assert result is not None, "у отказа не осталось следа на аккаунте"
    assert "Синхронизация уже выполнялась" in result["error"]
    # Детали схемы и значения параметров на экран не уезжают (T-03-17).
    assert "INSERT" not in result["error"] and "UNIQUE" not in result["error"]

    # Вторая строка не записана: откат обязателен, иначе дубль пережил бы отказ.
    async with session_factory() as session:
        rows = (
            await session.execute(select(Group).where(Group.account_id == account_id))
        ).scalars().all()
        assert len(rows) == 1


@pytest.mark.asyncio
async def test_bridge_failure_reaches_the_account_through_the_real_adapter(sync_setup):
    """Отказ моста доезжает до сводки через НАСТОЯЩИЙ класс адаптера.

    Соседний test_sync_failure_is_recorded_not_swallowed подменяет сам метод
    `get_groups` моком с side_effect — то есть проверяет контракт, которого у
    настоящего класса могло и не быть: пока адаптеры глушили исключение и
    возвращали `[]`, тест зеленел, а прод молча помечал пропавшими все группы
    аккаунта. Здесь подменён только HTTP-слой, а `WhatsAppMessenger` — живой,
    поэтому тест падает ровно тогда, когда контракт адаптера ломается.
    """
    client, session_factory = sync_setup
    await _login(client)
    account_id = await _make_account(session_factory, type_="wa")
    group_id = await _add_group(session_factory, account_id, "-1@g.us", "Живая")

    mock_response = MagicMock()
    mock_response.status_code = 502

    # Фаза 22, D-07: адрес воркера приходит от шва `worker_control`, а не из пути
    # Docker мессенджера; подмена шва стоит там же, где стоял Docker.
    from tests.test_pages.test_connect_workers_via_celery import worker_up

    with worker_up("http://fake:3000"), \
         patch("app.messengers.whatsapp.get_http_client") as mock_get_client:
        mock_client = AsyncMock()
        mock_client.get = AsyncMock(return_value=mock_response)
        mock_get_client.return_value = mock_client

        resp = await client.post(
            f"/accounts/{account_id}/sync-groups", follow_redirects=False
        )

    assert resp.status_code == 302

    _, result = await _account_result(session_factory, account_id)
    assert result is not None
    assert result["error"], "отказ моста обязан лечь на аккаунт ошибкой, а не сводкой успеха"
    assert "502" in result["error"]

    # И главное следствие: ни одна группа не помечена пропавшей.
    async with session_factory() as session:
        group = await session.get(Group, group_id)
        assert group.missing_since is None, (
            "сбой моста не имеет права выглядеть как исчезновение групп"
        )


@pytest.mark.asyncio
async def test_second_sync_during_a_running_sync_does_not_reach_the_messenger(sync_setup):
    """Второй POST, пришедший ПОКА первый внутри мессенджера, туда не доходит.

    Контракт несут два счёта — конструктор адаптера и `get_groups`: они не
    зависят ни от состояния БД, ни от режима перенаправлений. Оба запроса
    отправляются с `follow_redirects=False`, как это делают остальные тесты
    файла: фикстура строит клиент с `follow_redirects=True`, и без явного
    отключения утверждение о 302 не могло бы выполниться в принципе.

    Ограничитель повторного входа обязателен: вложенный POST отправляется
    ТОЛЬКО на первом вызове, иначе тест ушёл бы в рекурсию.
    """
    client, session_factory = sync_setup
    await _login(client)
    account_id = await _make_account(session_factory)

    calls = {"n": 0}
    nested: dict = {}

    with patch("app.pages.accounts.TelegramUserMessenger") as MockMessenger:
        async def _get_groups():
            calls["n"] += 1
            if calls["n"] == 1:
                nested["resp"] = await client.post(
                    f"/accounts/{account_id}/sync-groups", follow_redirects=False
                )
            return []

        MockMessenger.return_value.get_groups = _get_groups
        outer = await client.post(
            f"/accounts/{account_id}/sync-groups", follow_redirects=False
        )

    assert MockMessenger.call_count == 1, (
        "за один цикл синхронизации адаптер конструируется ровно один раз"
    )
    assert calls["n"] == 1, "второй запрос не имеет права дойти до мессенджера"
    assert outer.status_code == 302
    assert nested["resp"].status_code == 302
    assert nested["resp"].headers["location"] == f"/accounts/{account_id}/groups"


@pytest.mark.asyncio
async def test_sync_does_not_persist_syncing_for_the_page_path(sync_setup):
    """Страничный синк НЕ пишет `syncing` в `MessengerAccount.status`.

    Иначе диспетчеризация отправок увидела бы неактивный аккаунт и потеряла
    подошедший слот: `app/application/scheduling/use_cases.py:98` пересчитал бы
    `next_run_at` вперёд и сделал `continue` — потеря МОЛЧАЛИВАЯ; `:280`
    записал бы `SendLog` со `status="account_disconnected"` — потеря ВИДИМАЯ.

    Утверждений два, и оба обязательны.

    (а) Чтение ПОСЛЕ запроса — надёжное: внешняя транзакция закрыта.

    (б) Чтение ВНУТРИ подменённого `get_groups`. Оговорка, которую нельзя
    потерять: фикстура поднимает `sqlite+aiosqlite:///:memory:` БЕЗ явного
    пула, то есть на `StaticPool`, где ВСЕ сессии делят ОДНО DBAPI-соединение.
    Вложенная сессия поэтому НЕ моделирует второй процесс — она видит
    незакоммиченное состояние той же транзакции. Как ДЕТЕКТОР записи статуса
    внутри запроса чтение работает (запись обработчика была бы видна на общем
    соединении), но выдавать его за проверку МЕЖПРОЦЕССНОЙ видимости запрещено.

    Тест read-only: из вложенной сессии не пишется ничего.
    """
    client, session_factory = sync_setup
    await _login(client)
    account_id = await _make_account(session_factory)

    seen_inside: dict = {}

    with patch("app.pages.accounts.TelegramUserMessenger") as MockMessenger:
        async def _get_groups():
            async with session_factory() as session:
                account = await session.get(MessengerAccount, account_id)
                seen_inside["status"] = account.status
            return []

        MockMessenger.return_value.get_groups = _get_groups
        resp = await client.post(
            f"/accounts/{account_id}/sync-groups", follow_redirects=False
        )

    assert resp.status_code == 302
    assert seen_inside["status"] == "active", (
        "заявка на синхронизацию не имеет права жить в колонке статуса"
    )

    async with session_factory() as session:
        account = await session.get(MessengerAccount, account_id)
        assert account.status == "active"


@pytest.mark.asyncio
async def test_sync_slot_is_per_account(sync_setup):
    """Занятая заявка одного аккаунта не мешает синхронизировать другой.

    Ловит глобальный флаг, поставленный вместо реестра по идентификатору.
    """
    client, session_factory = sync_setup
    await _login(client)
    first_id = await _make_account(session_factory)
    second_id = await _make_account(session_factory)

    calls = {"n": 0}
    nested: dict = {}

    with patch("app.pages.accounts.TelegramUserMessenger") as MockMessenger:
        async def _get_groups():
            calls["n"] += 1
            if calls["n"] == 1:
                nested["resp"] = await client.post(
                    f"/accounts/{second_id}/sync-groups", follow_redirects=False
                )
            return []

        MockMessenger.return_value.get_groups = _get_groups
        outer = await client.post(
            f"/accounts/{first_id}/sync-groups", follow_redirects=False
        )

    assert MockMessenger.call_count == 2, (
        "синк ВТОРОГО аккаунта обязан дойти до мессенджера, пока идёт синк первого"
    )
    assert calls["n"] == 2
    assert outer.status_code == 302
    assert nested["resp"].status_code == 302


# Четыре теста ниже — негативные тесты прохибиции «guard не имеет права
# оставить пользователя без синхронизации». Форма у всех одна: довести
# обработчик до нужной точки выхода, затем выполнить ОБЫЧНУЮ синхронизацию того
# же аккаунта и убедиться, что она снова дошла до мессенджера.


@pytest.mark.asyncio
async def test_slot_is_released_after_a_successful_sync(sync_setup):
    """Выход первый — успешный возврат."""
    client, session_factory = sync_setup
    await _login(client)
    account_id = await _make_account(session_factory)

    with patch("app.pages.accounts.TelegramUserMessenger") as MockMessenger:
        MockMessenger.return_value.get_groups = AsyncMock(
            return_value=[{"id": "g-1", "name": "Первая"}]
        )
        first = await client.post(
            f"/accounts/{account_id}/sync-groups", follow_redirects=False
        )
        second = await client.post(
            f"/accounts/{account_id}/sync-groups", follow_redirects=False
        )

    assert first.status_code == 302
    assert second.status_code == 302
    assert MockMessenger.call_count == 2, "заявка не освобождена после успеха"

    _, result = await _account_result(session_factory, account_id)
    assert result["error"] is None
    assert result["found"] == 1


@pytest.mark.asyncio
async def test_slot_is_released_after_a_fetch_error(sync_setup):
    """Выход второй — узкий `except MessengerFetchError`."""
    from app.messengers.base import MessengerFetchError

    client, session_factory = sync_setup
    await _login(client)
    account_id = await _make_account(session_factory)

    calls = {"n": 0}

    with patch("app.pages.accounts.TelegramUserMessenger") as MockMessenger:
        async def _get_groups():
            calls["n"] += 1
            if calls["n"] == 1:
                raise MessengerFetchError("мост не ответил")
            return [{"id": "g-1", "name": "Первая"}]

        MockMessenger.return_value.get_groups = _get_groups
        first = await client.post(
            f"/accounts/{account_id}/sync-groups", follow_redirects=False
        )
        second = await client.post(
            f"/accounts/{account_id}/sync-groups", follow_redirects=False
        )

    assert first.status_code == 302
    assert second.status_code == 302
    assert MockMessenger.call_count == 2, "заявка не освобождена после отказа мессенджера"

    # Второй синк не просто дошёл — он записал УСПЕШНУЮ сводку поверх отказа.
    _, result = await _account_result(session_factory, account_id)
    assert result["error"] is None
    assert result["found"] == 1


@pytest.mark.asyncio
async def test_slot_is_released_after_an_unexpected_error(sync_setup):
    """Выход третий — широкий `except Exception`."""
    client, session_factory = sync_setup
    await _login(client)
    account_id = await _make_account(session_factory)

    calls = {"n": 0}

    with patch("app.pages.accounts.TelegramUserMessenger") as MockMessenger:
        async def _get_groups():
            calls["n"] += 1
            if calls["n"] == 1:
                raise RuntimeError("сессия Telegram протухла")
            return [{"id": "g-1", "name": "Первая"}]

        MockMessenger.return_value.get_groups = _get_groups
        first = await client.post(
            f"/accounts/{account_id}/sync-groups", follow_redirects=False
        )
        second = await client.post(
            f"/accounts/{account_id}/sync-groups", follow_redirects=False
        )

    assert first.status_code == 302
    assert second.status_code == 302
    assert MockMessenger.call_count == 2, (
        "заявка не освобождена после неожиданного отказа"
    )

    _, result = await _account_result(session_factory, account_id)
    assert result["error"] is None
    assert result["found"] == 1


@pytest.mark.asyncio
async def test_slot_is_released_after_an_integrity_conflict(sync_setup):
    """Выход четвёртый — ветка конфликта уникальности.

    Ветка обязана быть ФАКТИЧЕСКИ пройдена, поэтому проверяется не только
    освобождение заявки, но и записанная ею сводка. Конфликт вызывается
    подменой переинвентаризации, которая на первом вызове кладёт строку,
    нарушающую `uq_groups_account_external`: коммит обработчика падает
    `IntegrityError`.

    Освобождение здесь ценнее всего: сессия после `IntegrityError` непригодна
    ни для чего, кроме отката, а `_release_sync_slot` к БД не обращается.
    """
    from app.application.accounts.group_resync import apply_group_resync as real_resync

    client, session_factory = sync_setup
    await _login(client)
    account_id = await _make_account(session_factory)
    await _add_group(session_factory, account_id, "g-1", "Первая")

    calls = {"n": 0}

    async def _resync(session, account, fetched, *, messenger_type):
        calls["n"] += 1
        if calls["n"] == 1:
            session.add(
                Group(
                    user_id=account.user_id,
                    account_id=account.id,
                    messenger_type=messenger_type,
                    group_external_id="g-1",
                    name="Дубль",
                )
            )
            return None
        return await real_resync(session, account, fetched, messenger_type=messenger_type)

    with patch("app.pages.accounts.TelegramUserMessenger") as MockMessenger, \
         patch("app.pages.accounts.apply_group_resync", _resync):
        MockMessenger.return_value.get_groups = AsyncMock(
            return_value=[{"id": "g-1", "name": "Первая"}]
        )
        first = await client.post(
            f"/accounts/{account_id}/sync-groups", follow_redirects=False
        )

        assert first.status_code == 302
        _, conflict_result = await _account_result(session_factory, account_id)
        assert conflict_result is not None
        assert (
            conflict_result["error"]
            == "Синхронизация уже выполнялась — откройте экран заново"
        ), "ветка конфликта уникальности не пройдена — тест проверяет не то, что заявлено"

        second = await client.post(
            f"/accounts/{account_id}/sync-groups", follow_redirects=False
        )

    assert second.status_code == 302
    assert MockMessenger.call_count == 2, "заявка не освобождена после конфликта"

    _, result = await _account_result(session_factory, account_id)
    assert result["error"] is None
    assert result["found"] == 1


# --- Фаза 11, план 11-17: синхронизация групп на слое ответа (FORM-04, D-02) ---
#
# Действие НАВИГАЦИОННОЕ: синхронизация заменяет список групп целиком, и
# нажатие уводит на экран групп аккаунта. Слою письма уходит 204 с
# `HX-Location` на ТОТ ЖЕ адрес, что без htmx уезжает 302.
#
# ⚠️ ПРЕДМЕТ ЗДЕСЬ НЕ ТОЛЬКО ФОРМА ОТВЕТА, НО И ЗАЯВКА `_SYNC_IN_FLIGHT`
# (Pitfall 8, угроза T-11-28). Выход htmx, собранный ДО внешнего `try` или
# минующий его `finally`, оставил бы аккаунт «занятым» до перезапуска процесса.
# Тест, проверяющий только `204` и заголовок, на такой утечке ЗЕЛЕНЕЕТ —
# поэтому каждый исход ниже доказывает освобождение ПОВЕДЕНИЕМ: следующая
# синхронизация того же аккаунта обязана дойти до мессенджера.

HTMX = {"HX-Request": "true"}
SYNC_OUTCOMES = ("успех", "отказ моста", "неожиданное исключение", "конфликт уникальности")


@contextlib.contextmanager
def _sync_outcome(outcome: str):
    """Доводит обработчик до выхода `outcome`; отдаёт подменённый класс адаптера."""
    from app.messengers.base import MessengerFetchError

    with contextlib.ExitStack() as stack:
        messenger = stack.enter_context(patch("app.pages.accounts.TelegramUserMessenger"))
        if outcome == "успех":
            messenger.return_value.get_groups = AsyncMock(
                return_value=[{"id": "g-1", "name": "Первая"}]
            )
        elif outcome == "отказ моста":
            messenger.return_value.get_groups = AsyncMock(
                side_effect=MessengerFetchError("мост не ответил")
            )
        elif outcome == "неожиданное исключение":
            messenger.return_value.get_groups = AsyncMock(
                side_effect=RuntimeError("сессия Telegram протухла")
            )
        else:
            assert outcome == "конфликт уникальности", outcome
            messenger.return_value.get_groups = AsyncMock(
                return_value=[{"id": "g-1", "name": "Первая"}]
            )

            async def _duplicate(session, account, fetched, *, messenger_type):
                session.add(
                    Group(
                        user_id=account.user_id,
                        account_id=account.id,
                        messenger_type=messenger_type,
                        group_external_id="g-1",
                        name="Дубль",
                    )
                )

            stack.enter_context(patch("app.pages.accounts.apply_group_resync", _duplicate))
        yield messenger


# Что ОБЯЗАН записать на аккаунт каждый исход: так тест доказывает, что ветка
# ФАКТИЧЕСКИ пройдена, а не что ответ совпал случайно.
_EXPECTED_ERROR = {
    "успех": None,
    "отказ моста": "мост не ответил",
    "неожиданное исключение": UNEXPECTED_FAILURE_MESSAGE,
    "конфликт уникальности": "Синхронизация уже выполнялась — откройте экран заново",
}


@pytest.mark.parametrize("outcome", SYNC_OUTCOMES)
@pytest.mark.asyncio
async def test_sync_groups_over_htmx_releases_the_claim_on_every_exit(
    sync_setup, outcome
):
    """Каждый выход ПОСЛЕ занятия заявки: 204 + `HX-Location` и свободная заявка."""
    from app.pages import accounts as accounts_page

    client, session_factory = sync_setup
    await _login(client)
    groups_url = None
    try:
        # Путь деградации: прежний 302 на тот же адрес, заявка свободна.
        degraded_id = await _make_account(session_factory)
        await _add_group(session_factory, degraded_id, "g-1", "Первая")
        with _sync_outcome(outcome):
            without = await client.post(
                f"/accounts/{degraded_id}/sync-groups", follow_redirects=False
            )
        assert without.status_code == 302, outcome
        assert without.headers["location"] == f"/accounts/{degraded_id}/groups"
        assert degraded_id not in accounts_page._SYNC_IN_FLIGHT, (
            f"{outcome}: путь деградации оставил заявку занятой"
        )

        account_id = await _make_account(session_factory)
        await _add_group(session_factory, account_id, "g-1", "Первая")
        groups_url = f"/accounts/{account_id}/groups"
        with _sync_outcome(outcome) as messenger:
            resp = await client.post(
                f"/accounts/{account_id}/sync-groups",
                headers=HTMX,
                follow_redirects=False,
            )
        assert messenger.call_count == 1, f"{outcome}: обработчик не дошёл до мессенджера"
        assert resp.status_code == 204, f"{outcome}: {resp.status_code} {resp.text[:200]}"
        assert resp.headers.get("HX-Location") == groups_url
        assert "location" not in resp.headers, f"{outcome}: слою письма ушло перенаправление"
        assert resp.content == b""

        # Ветка пройдена на самом деле — у неё свой след на аккаунте.
        _, result = await _account_result(session_factory, account_id)
        assert result is not None, f"{outcome}: на аккаунт не легло ничего"
        expected_error = _EXPECTED_ERROR[outcome]
        if expected_error is None:
            assert result["error"] is None
        else:
            assert expected_error in (result["error"] or ""), (
                f"{outcome}: ветка не пройдена — на аккаунте {result['error']!r}"
            )

        # Заявка освобождена — сначала по реестру, затем ПОВЕДЕНИЕМ.
        assert account_id not in accounts_page._SYNC_IN_FLIGHT, (
            f"{outcome}: htmx-выход оставил заявку занятой — аккаунт заперт до "
            "перезапуска процесса"
        )
        with _sync_outcome("успех") as again:
            follow_up = await client.post(
                f"/accounts/{account_id}/sync-groups",
                headers=HTMX,
                follow_redirects=False,
            )
        assert again.call_count == 1, (
            f"{outcome}: следующая синхронизация не дошла до мессенджера — "
            "заявка осталась занятой после htmx-выхода"
        )
        assert follow_up.status_code == 204
        assert follow_up.headers.get("HX-Location") == groups_url
        _, result = await _account_result(session_factory, account_id)
        assert result["error"] is None and result["found"] == 1
    finally:
        # Утечка одного случая не имеет права ронять соседние тесты процесса.
        accounts_page._SYNC_IN_FLIGHT.clear()


@pytest.mark.asyncio
async def test_sync_groups_over_htmx_busy_claim_is_not_released_by_the_refused_request(
    sync_setup,
):
    """Выход «заявка занята» стоит ДО занятия и чужую заявку не освобождает.

    Отказанный запрос заявку не брал; освободи он её — идущая синхронизация
    потеряла бы защиту, и третий запрос прошёл бы в мессенджер параллельно.
    """
    from app.pages import accounts as accounts_page

    client, session_factory = sync_setup
    await _login(client)
    account_id = await _make_account(session_factory)
    try:
        accounts_page._SYNC_IN_FLIGHT.add(account_id)
        for headers, follow in ((HTMX, "htmx"), ({}, "без htmx")):
            with patch("app.pages.accounts.TelegramUserMessenger") as messenger:
                resp = await client.post(
                    f"/accounts/{account_id}/sync-groups",
                    headers=headers,
                    follow_redirects=False,
                )
            messenger.assert_not_called()
            if headers:
                assert resp.status_code == 204, resp.status_code
                assert resp.headers.get("HX-Location") == f"/accounts/{account_id}/groups"
            else:
                assert resp.status_code == 302
                assert resp.headers["location"] == f"/accounts/{account_id}/groups"
            assert account_id in accounts_page._SYNC_IN_FLIGHT, (
                f"{follow}: отказанный запрос освободил ЧУЖУЮ заявку"
            )
    finally:
        accounts_page._SYNC_IN_FLIGHT.clear()


@pytest.mark.parametrize(
    "exit_name", ("нет сессии", "аккаунта нет", "тип не поддержан", "статус syncing")
)
@pytest.mark.asyncio
async def test_sync_groups_over_htmx_exits_before_the_claim(sync_setup, exit_name):
    """Выходы ДО заявки: переход на обоих транспортах, заявка не тронута."""
    from app.pages import accounts as accounts_page

    client, session_factory = sync_setup
    await _login(client)
    if exit_name == "аккаунта нет":
        account_id, landing = 987654, "/accounts"
    else:
        type_ = "tg_bot" if exit_name == "тип не поддержан" else "tg_user"
        status = "syncing" if exit_name == "статус syncing" else "active"
        account_id = await _make_account(session_factory, type_=type_, status=status)
        landing = f"/accounts/{account_id}/groups"
    if exit_name == "нет сессии":
        landing = "/login"

    try:
        for headers in ({}, HTMX):
            if exit_name == "нет сессии":
                client.cookies.clear()
            with patch("app.pages.accounts.TelegramUserMessenger") as messenger:
                resp = await client.post(
                    f"/accounts/{account_id}/sync-groups",
                    headers=headers,
                    follow_redirects=False,
                )
            messenger.assert_not_called()
            if headers:
                assert resp.status_code == 204, f"{exit_name}: {resp.status_code}"
                assert resp.headers.get("HX-Location") == landing
                assert resp.content == b""
            else:
                assert resp.status_code == 302
                assert resp.headers["location"] == landing
            assert not accounts_page._SYNC_IN_FLIGHT, (
                f"{exit_name}: выход до заявки оставил запись в реестре"
            )
    finally:
        accounts_page._SYNC_IN_FLIGHT.clear()


