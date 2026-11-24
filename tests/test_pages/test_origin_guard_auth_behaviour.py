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


# --- Вход: чужой источник на обоих транспортах; свой и без заголовков проходят ---

TRANSPORTS = (
    pytest.param({}, id="plain"),
    pytest.param(HTMX, id="htmx"),
)


@pytest.mark.asyncio
@pytest.mark.parametrize("transport", TRANSPORTS)
@pytest.mark.parametrize(
    "foreign", CROSS_ORIGIN_HEADER_SETS, ids=("cross-site", "evil-origin")
)
async def test_a_cross_origin_login_is_refused_on_both_transports(
    client: AsyncClient, foreign: dict, transport: dict
):
    """Чужой источник: пустой 403 и ни одного заголовка `set-cookie` сессии."""
    email = "foreign-login@test.com"
    await _register(client, email)
    client.cookies.clear()

    response = await client.post(
        "/login",
        data={"email": email, "password": PASSWORD},
        headers={**foreign, **transport},
        follow_redirects=False,
    )

    assert response.status_code == 403, (
        f"межсайтовый вход не отказан: код {response.status_code} вместо 403"
    )
    assert response.text == ""
    assert _no_session_cookie_at_all(response)


def _own_page_cases():
    """Свой источник x транспорт и случай без заголовков источника."""
    cases = []
    for own, own_id in zip(OWN_ORIGIN_HEADER_SETS, ("same-origin", "own-origin")):
        cases.append(pytest.param(own, {}, id=f"{own_id}-plain"))
        cases.append(pytest.param(own, HTMX, id=f"{own_id}-htmx"))
    cases.append(pytest.param({}, {}, id="headerless-plain"))
    cases.append(pytest.param({}, HTMX, id="headerless-htmx"))
    return cases


@pytest.mark.asyncio
@pytest.mark.parametrize("own, transport", _own_page_cases())
async def test_the_own_page_and_a_headerless_client_still_log_in(
    client: AsyncClient, own: dict, transport: dict
):
    """Граница D-01 не сдвинута: свой источник и запрос без заголовков входят как прежде."""
    email = "own-login@test.com"
    await _register(client, email)
    client.cookies.clear()

    response = await client.post(
        "/login",
        data={"email": email, "password": PASSWORD},
        headers={**own, **transport},
        follow_redirects=False,
    )

    assert _session_cookie_set(response), "вход не выдал cookie сессии"
    if transport:
        assert response.headers["hx-redirect"] == "/dashboard"
    else:
        assert response.headers["location"] == "/dashboard"

    wrong = await client.post(
        "/login",
        data={"email": email, "password": "wrong-pass-987"},
        headers={**own, **transport},
        follow_redirects=False,
    )
    assert wrong.status_code == 422, (
        "неверный пароль со своего источника перестал отвечать 422"
    )
    assert not _session_cookie_set(wrong)
