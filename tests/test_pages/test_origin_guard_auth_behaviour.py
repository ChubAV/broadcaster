"""ORIG-01 (CR-01 Фазы 14): межсайтовая форма не входит и не регистрирует от имени человека.

Пять изменяющих POST `app/pages/auth.py` — вход (`/login`) и четыре шага
регистрации (`/register/send-code`, `/register/verify`, `/register/resend-code`,
`/register/complete`) — несут сверку источника ПЕРВОЙ инструкцией тела, до любого
обращения к базе. Чужому источнику отвечает голый 403 без тела по решению
владельца D-01 Фазы 21 (`21-CONTEXT.md`). Четыре шага восстановления пароля
дописывает план 21-04.

⚠️ ЗАГОЛОВКИ ИСТОЧНИКА ВЫСТАВЛЕНЫ ЯВНО, И ЭТО НЕ УКРАШЕНИЕ. Тест-клиент `httpx`
не шлёт ни `Origin`, ни `Sec-Fetch-Site`, а `is_same_origin` пропускает запрос
без обоих (объявленная граница D-01): тест без явных заголовков прошёл бы и на
дереве без единой строки сверки — это Pitfall 1 разведки Фазы 21.

⚠️ ФОРМА ПОЛНАЯ. Поля `Form(...)` разбираются фреймворком ДО тела обработчика:
неполная форма дала бы 422 и до сверки, и тест утверждал бы не то, что хотел.

⚠️ «ПИСЬМО НЕ УШЛО» ТРЕБУЕТ НЕПУСТОГО `smtp_host`. При пустом хосте отправители
выходят молча, и «не вызвано» было бы верно на любом дереве; фикстура `mail`
ставит хост и подменяет ВСЕ отправители модуля `app.pages.auth`.

⚠️ ИСХОД ВХОДА УТВЕРЖДАЕТСЯ COOKIE И ЗАГОЛОВКОМ ПЕРЕХОДА, А НЕ КОДОМ 302. Число
утверждений с этим кодом в дереве объявлено (`PAIRED_302_ASSERTIONS_DECLARED` в
`test_htmx_post_pairs.py`), и лишнее сравнение двигает число чужого гейта.
"""

import pytest
from httpx import AsyncClient

from tests.test_pages.test_auth_transport import (
    PASSWORD,
    _no_session_cookie_at_all,
    _register,
    _session_cookie_set,
)

# Чужой источник — двумя независимыми признаками: сам браузер называет сайт
# отправителя (`Sec-Fetch-Site`), либо старый браузер называет `Origin`.
CROSS_ORIGIN_HEADER_SETS = (
    {"Sec-Fetch-Site": "cross-site"},
    {"Origin": "https://evil.example"},
)
# Свой источник. Базовый адрес тест-клиента — `http://test`.
OWN_ORIGIN_HEADER_SETS = (
    {"Sec-Fetch-Site": "same-origin"},
    {"Origin": "http://test"},
)
HTMX = {"HX-Request": "true"}


@pytest.mark.asyncio
async def test_tracer_a_cross_site_login_gets_a_bare_403_and_no_session(
    client: AsyncClient,
):
    """Сквозной срез ORIG-01: чужая форма входа получает пустой 403 и не выдаёт сессию."""
    email = "tracer-login@test.com"
    await _register(client, email)
    client.cookies.clear()

    refused = await client.post(
        "/login",
        data={"email": email, "password": PASSWORD},
        headers={"Sec-Fetch-Site": "cross-site"},
        follow_redirects=False,
    )

    assert refused.status_code == 403, (
        "межсайтовая форма входа выдала сессию: "
        f"код {refused.status_code} вместо 403"
    )
    assert refused.text == ""
    assert _no_session_cookie_at_all(refused)

    own = await client.post(
        "/login",
        data={"email": email, "password": PASSWORD},
        headers={"Sec-Fetch-Site": "same-origin"},
        follow_redirects=False,
    )

    assert _session_cookie_set(own), "свой источник перестал входить"
    assert own.headers["location"] == "/dashboard"
