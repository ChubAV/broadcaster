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
import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from tests.test_pages.test_auth_transport import (
    HTMX_HEADERS,
    NEW_PASSWORD,
    RESET_DONE_LANDING,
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
