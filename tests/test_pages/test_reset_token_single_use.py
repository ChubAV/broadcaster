"""ОДНОРАЗОВОСТЬ ТОКЕНА ВОССТАНОВЛЕНИЯ И НЕПОДВИЖНОЕ ОКНО (Фаза 21; RESET-01, RESET-02).

Предмет — две дыры CR-02 Фазы 14. Первая: подтверждённый токен восстановления
после успешной смены пароля годился ещё раз (RESET-01) — теперь он несёт
отпечаток текущего хеша пароля, смена пароля двигает хеш, и повтор получает
уже существующий отказ «Ссылка устарела». Вторая: отказ «короткий пароль»
чеканил свежий токен с новым сроком (RESET-02) — теперь на экран возвращается
ВХОДЯЩИЙ токен, и окно восстановления считается от подтверждения кода.

⚠️ ПОТОК НАСТОЯЩИЙ. Токен здесь не куётся: живой код → `/forgot-password/verify`
→ скрытое поле `token` → `/forgot-password/reset`. Кованый токен не нёс бы
отпечатка и проверял бы не тот обработчик, который выпускает токен человеку.

⚠️ ТЕКСТЫ ВЫПИСАНЫ БУКВАЛЬНО, А НЕ ВВЕЗЕНЫ из проверяемого модуля (идиома
`tests/test_pages/test_send_code_parity.py:26-27`): константа, ввезённая из
`app/pages/auth.py`, равна себе при любой правке.

⚠️ КОД ОТВЕТА С ЧИСЛОМ 302 В ЭТОМ МОДУЛЕ НЕ СРАВНИВАЕТСЯ НИ РАЗУ. Реестр пар
`tests/test_pages/test_htmx_post_pairs.py` держит ОБЪЯВЛЕННОЕ число таких
утверждений (`PAIRED_302_ASSERTIONS_DECLARED`), и новое сравнение сдвинуло бы
его без нужды. Исход перехода утверждается заголовком `location` /
`HX-Redirect`, cookie и строкой базы.
"""
import ast
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.services.auth_service import (
    create_verification_token,
    decode_verification_token,
    password_fingerprint,
)
from tests.test_pages.test_auth_transport import (
    HTMX_HEADERS,
    NEW_PASSWORD,
    RESET_DONE_LANDING,
    SHORT_PASSWORD,
    SHORT_PASSWORD_ERROR,
    TOKEN_FIELD,
    _recovered_token,
    _register,
    _session_cookie_set,
)

RESET_STALE_LINK = "Ссылка устарела. Начните сброс пароля заново."
SECOND_PASSWORD = "second-pass-789"


async def _stored_hash(db_session: AsyncSession, email: str) -> str:
    """Хеш пароля, прочитанный заново — клиент и приложение делят одну сессию."""
    db_session.expire_all()
    return (
        await db_session.execute(select(User.password_hash).where(User.email == email))
    ).scalar_one()


@pytest.mark.asyncio
async def test_tracer_a_used_reset_token_is_refused_and_the_password_stays(
    client: AsyncClient, db_session: AsyncSession, test_settings
):
    """ТРАСЕР RESET-01: тот же токен второй раз — «Ссылка устарела», пароль неподвижен."""
    email = "single-use-bare@test.com"
    await _register(client, email)
    client.cookies.clear()
    token = await _recovered_token(client, db_session, email, test_settings.secret_key)

    first = await client.post(
        "/forgot-password/reset",
        data={"token": token, "password": NEW_PASSWORD},
        follow_redirects=False,
    )
    assert first.headers.get("location") == RESET_DONE_LANDING, (
        "первая смена пароля увела не на вход с кодом исхода"
    )
    after_first = await _stored_hash(db_session, email)

    replay = await client.post(
        "/forgot-password/reset",
        data={"token": token, "password": SECOND_PASSWORD},
        follow_redirects=False,
    )
    assert replay.status_code == 200 and RESET_STALE_LINK in replay.text, (
        "повтор подтверждённого токена принят: после смены пароля тот же токен "
        "уводит на вход и меняет пароль второй раз"
    )
    assert await _stored_hash(db_session, email) == after_first, (
        "повтор токена сменил хеш пароля второй раз"
    )

    fresh = await client.post(
        "/login",
        data={"email": email, "password": NEW_PASSWORD},
        follow_redirects=False,
    )
    assert _session_cookie_set(fresh) and fresh.headers.get("location") == "/dashboard", (
        "вход первым новым паролем не прошёл — первая смена не удалась"
    )
    client.cookies.clear()
    second = await client.post(
        "/login",
        data={"email": email, "password": SECOND_PASSWORD},
        follow_redirects=False,
    )
    assert second.status_code == 422, (
        "вход вторым паролем, присланным в повторе, прошёл — повтор токена его принял"
    )


@pytest.mark.asyncio
async def test_a_short_password_returns_the_same_token_and_never_extends_the_window(
    client: AsyncClient, db_session: AsyncSession, test_settings
):
    """RESET-02: короткий пароль возвращает ВХОДЯЩИЙ токен, `exp` не растёт.

    Входящий токен выпущен на 5 минут: прежний код чеканил бы на отказе новый, на
    30, и `exp` разошёлся бы на ~25 минут (повтор в ту же секунду побайтно
    идентичен, поэтому короткий срок — единственный способ различить).
    """
    email = "short-window@test.com"
    await _register(client, email)
    client.cookies.clear()
    stored = await _stored_hash(db_session, email)
    incoming = create_verification_token(
        email,
        test_settings.secret_key,
        verified=True,
        purpose="password_reset",
        expires_minutes=5,
        fingerprint=password_fingerprint(stored, test_settings.secret_key),
    )
    incoming_exp = decode_verification_token(incoming, test_settings.secret_key)["exp"]

    for headers in ({}, HTMX_HEADERS):
        transport = "htmx" if headers else "без htmx"
        response = await client.post(
            "/forgot-password/reset",
            data={"token": incoming, "password": SHORT_PASSWORD},
            headers=headers,
            follow_redirects=False,
        )
        assert response.status_code == 422, (
            f"короткий пароль ({transport}) ответил {response.status_code} вместо 422"
        )
        assert SHORT_PASSWORD_ERROR in response.text, (
            f"короткий пароль ({transport}) не назван прежними словами"
        )
        assert SHORT_PASSWORD not in response.text, (
            f"присланный пароль ({transport}) вернулся в ответ"
        )
        assert TOKEN_FIELD.findall(response.text) == [incoming], (
            f"короткий пароль выпустил новый токен ({transport}): скрытое поле "
            "несёт не тот токен, что прислан"
        )
        shown = decode_verification_token(
            TOKEN_FIELD.findall(response.text)[0], test_settings.secret_key
        )
        assert shown is not None and shown["exp"] == incoming_exp, (
            f"короткий пароль ({transport}) продлил окно восстановления"
        )

    final = await client.post(
        "/forgot-password/reset",
        data={"token": incoming, "password": NEW_PASSWORD},
        follow_redirects=False,
    )
    assert final.headers.get("location") == RESET_DONE_LANDING, (
        "после двух отказов тот же токен не сменил пароль"
    )


@pytest.mark.asyncio
async def test_a_used_reset_token_is_refused_on_the_htmx_transport_too(
    client: AsyncClient, db_session: AsyncSession, test_settings
):
    """RESET-01 на htmx: первый сброс — `HX-Redirect`; повтор — 200 «Ссылка устарела»."""
    email = "single-use-htmx@test.com"
    await _register(client, email)
    client.cookies.clear()
    token = await _recovered_token(client, db_session, email, test_settings.secret_key)

    first = await client.post(
        "/forgot-password/reset",
        data={"token": token, "password": NEW_PASSWORD},
        headers=HTMX_HEADERS,
        follow_redirects=False,
    )
    assert first.headers.get("HX-Redirect") == RESET_DONE_LANDING, (
        "первая смена пароля на htmx ушла не заголовком полной перезагрузки на вход"
    )
    after_first = await _stored_hash(db_session, email)

    replay = await client.post(
        "/forgot-password/reset",
        data={"token": token, "password": SECOND_PASSWORD},
        headers=HTMX_HEADERS,
        follow_redirects=False,
    )
    assert replay.status_code == 200 and RESET_STALE_LINK in replay.text, (
        "повтор подтверждённого токена на htmx принят: нет экрана «Ссылка устарела»"
    )
    assert "HX-Redirect" not in replay.headers, (
        "повтор токена на htmx увёл человека на вход, как успех"
    )
    assert await _stored_hash(db_session, email) == after_first, (
        "повтор токена на htmx сменил хеш пароля второй раз"
    )


@pytest.mark.asyncio
async def test_a_token_from_a_parallel_recovery_dies_with_the_password_change(
    client: AsyncClient, db_session: AsyncSession, test_settings
):
    """Токен B, выданный вторым подтверждением ДО смены пароля, после смены токеном A отказывает."""
    email = "parallel-recovery@test.com"
    await _register(client, email)
    client.cookies.clear()
    token_a = await _recovered_token(client, db_session, email, test_settings.secret_key)
    token_b = await _recovered_token(client, db_session, email, test_settings.secret_key)

    changed = await client.post(
        "/forgot-password/reset",
        data={"token": token_a, "password": NEW_PASSWORD},
        follow_redirects=False,
    )
    assert changed.headers.get("location") == RESET_DONE_LANDING, (
        "сброс токеном A не прошёл — правило проверило бы не то"
    )
    after_a = await _stored_hash(db_session, email)

    parallel = await client.post(
        "/forgot-password/reset",
        data={"token": token_b, "password": SECOND_PASSWORD},
        follow_redirects=False,
    )
    assert parallel.status_code == 200 and RESET_STALE_LINK in parallel.text, (
        "токен параллельного восстановления пережил смену пароля"
    )
    assert await _stored_hash(db_session, email) == after_a, (
        "токен параллельного восстановления сменил хеш пароля второй раз"
    )


@pytest.mark.asyncio
async def test_a_verified_token_without_a_fingerprint_is_refused_and_changes_nothing(
    client: AsyncClient, db_session: AsyncSession, test_settings
):
    """Токен, выпущенный до выката (без `pwf`), отказывает на обоих транспортах; пароль цел."""
    email = "no-fingerprint@test.com"
    await _register(client, email)
    client.cookies.clear()
    before = await _stored_hash(db_session, email)
    legacy = create_verification_token(
        email, test_settings.secret_key, verified=True, purpose="password_reset"
    )

    for headers in ({}, HTMX_HEADERS):
        transport = "htmx" if headers else "без htmx"
        response = await client.post(
            "/forgot-password/reset",
            data={"token": legacy, "password": NEW_PASSWORD},
            headers=headers,
            follow_redirects=False,
        )
        assert response.status_code == 200 and RESET_STALE_LINK in response.text, (
            f"токен без отпечатка принят ({transport})"
        )
        assert await _stored_hash(db_session, email) == before, (
            f"токен без отпечатка сменил пароль ({transport})"
        )


def test_the_reset_reads_the_user_under_a_row_lock():
    """Выборка пользователя в `forgot_password_reset` берёт блокировку строки (T-21-05).

    Правило по ДЕРЕВУ: на SQLite блокировка не рисуется, и поведением её не
    поймать. Исход двух одновременных повторов — ручная строка `21-VALIDATION.md`.
    """
    source = (Path(__file__).resolve().parents[2] / "app" / "pages" / "auth.py").read_text(
        encoding="utf-8"
    )
    handler = next(
        node
        for node in ast.walk(ast.parse(source))
        if isinstance(node, ast.AsyncFunctionDef) and node.name == "forgot_password_reset"
    )

    def _starts_at_select_user(call: ast.Call) -> bool:
        node: ast.AST = call
        while isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            node = node.func.value
        return (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "select"
            and len(node.args) == 1
            and isinstance(node.args[0], ast.Name)
            and node.args[0].id == "User"
        )

    locked = [
        node
        for node in ast.walk(handler)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "with_for_update"
        and _starts_at_select_user(node)
    ]
    assert locked, (
        "выборка пользователя в `forgot_password_reset` не берёт блокировку строки: "
        "два одновременных повтора токена прошли бы оба"
    )
