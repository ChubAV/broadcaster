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

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.email_verification import EmailVerificationCode
from app.models.user import User
from app.services.auth_service import (
    create_verification_token,
    decode_verification_token,
)
from tests.test_pages.test_auth_transport import (
    IMPERSONATION_REFUSED_LOCATION,
    NEW_PASSWORD,
    PASSWORD,
    RESET_DONE_LANDING,
    SEEDED_CODE,
    TOKEN_FIELD,
    _no_session_cookie_at_all,
    _recovered_token,
    _register,
    _reset_token,
    _seed_code,
    _seed_recovery_code,
    _session_cookie_set,
)
from tests.test_pages.test_send_code_parity import _make_user, _records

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


# --- Регистрация: четыре шага ---------------------------------------------------


@pytest_asyncio.fixture
async def mail(test_settings):
    """SMTP «настроен», все отправители модуля подменены — настоящий не пойдёт.

    Локальная копия фикстуры `test_send_code_parity.py` (фикстура локальна в
    своём файле). Ставя `smtp_host`, правило ОБЯЗАНО подменить ВСЕ отправители
    модуля `app.pages.auth`: иначе пойдёт настоящий SMTP, а без хоста «не
    вызвано» верно на любом дереве.
    """
    test_settings.smtp_host = "smtp.test"
    with patch(
        "app.pages.auth.send_password_reset_email", new_callable=AsyncMock
    ) as reset, patch(
        "app.pages.auth.send_verification_email", new_callable=AsyncMock
    ) as verification, patch(
        "app.pages.auth.send_registration_attempt_email", new_callable=AsyncMock
    ) as attempt:
        yield {"reset": reset, "verification": verification, "attempt": attempt}


def _nothing_was_sent(mail: dict) -> None:
    for name, sender in mail.items():
        assert not sender.called, f"отправитель `{name}` вызван чужим источником"


REGISTRATION_STEPS = ("send-code", "verify", "resend-code", "complete")
CODE = "123456"


async def _arrange_step(
    step: str, db_session: AsyncSession, email: str, secret_key: str
) -> dict:
    """Посев шага: токен и поля формы — ПОЛНЫЕ, иначе фреймворк ответит 422 раньше тела."""
    if step == "send-code":
        return {"email": email}
    if step == "verify":
        await _seed_code(db_session, email, age_seconds=0)
        return {"token": create_verification_token(email, secret_key), "code": CODE}
    if step == "resend-code":
        await _seed_code(db_session, email, age_seconds=120)
        return {"token": create_verification_token(email, secret_key)}
    return {
        "token": create_verification_token(email, secret_key, verified=True),
        "name": "Чужая форма",
        "password": PASSWORD,
    }


async def _post_step(client: AsyncClient, step: str, data: dict, headers: dict):
    """Адреса записаны ЛИТЕРАЛАМИ (гейт `test_htmx_post_pairs.py`)."""
    if step == "send-code":
        return await client.post(
            "/register/send-code", data=data, headers=headers, follow_redirects=False
        )
    if step == "verify":
        return await client.post(
            "/register/verify", data=data, headers=headers, follow_redirects=False
        )
    if step == "resend-code":
        return await client.post(
            "/register/resend-code", data=data, headers=headers, follow_redirects=False
        )
    return await client.post(
        "/register/complete", data=data, headers=headers, follow_redirects=False
    )


async def _user_with(db_session: AsyncSession, email: str) -> User | None:
    db_session.expire_all()
    return (
        await db_session.execute(select(User).where(User.email == email))
    ).scalar_one_or_none()


@pytest.mark.asyncio
@pytest.mark.parametrize("transport", TRANSPORTS)
@pytest.mark.parametrize(
    "foreign", CROSS_ORIGIN_HEADER_SETS, ids=("cross-site", "evil-origin")
)
@pytest.mark.parametrize("step", REGISTRATION_STEPS)
async def test_a_cross_origin_registration_step_is_refused_and_changes_nothing(
    client: AsyncClient,
    db_session: AsyncSession,
    test_settings,
    mail: dict,
    step: str,
    foreign: dict,
    transport: dict,
):
    """Чужой источник: пустой 403 и ни одного побочного эффекта шага (D-07)."""
    tag = f"{'cross' if 'Sec-Fetch-Site' in foreign else 'evil'}-{'htmx' if transport else 'plain'}"
    email = f"refused-{step}-{tag}@test.com"
    data = await _arrange_step(step, db_session, email, test_settings.secret_key)

    response = await _post_step(client, step, data, {**foreign, **transport})

    assert response.status_code == 403, (
        f"межсайтовый шаг регистрации изменил состояние ({step}): "
        f"код {response.status_code} вместо 403"
    )
    assert response.text == ""
    assert not TOKEN_FIELD.search(response.text)
    assert _no_session_cookie_at_all(response)
    _nothing_was_sent(mail)

    db_session.expire_all()
    records = await _records(db_session, email, "registration")
    if step == "send-code":
        assert records == [], "чужой источник завёл запись кода"
    elif step == "verify":
        (record,) = records
        assert record.attempts == 0, "чужой источник потратил попытку кода"
        assert record.verified_at is None, "чужой источник погасил код"
    elif step == "resend-code":
        assert len(records) == 1, "чужой источник завёл вторую запись кода"
    else:
        assert await _user_with(db_session, email) is None, "чужой источник завёл учётку"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "foreign", CROSS_ORIGIN_HEADER_SETS, ids=("cross-site", "evil-origin")
)
async def test_a_cross_origin_send_code_answers_a_known_and_a_new_address_alike(
    client: AsyncClient,
    db_session: AsyncSession,
    mail: dict,
    foreign: dict,
):
    """Отказ по источнику не различает занятый и свободный адрес (quick 261124-ei9).

    Сверка стоит выше вопроса об учётке, поэтому оба ответа — один и тот же
    пустой 403, записей кода нет ни для одного, и ни один из трёх отправителей
    не вызван.
    """
    tag = "cross" if "Sec-Fetch-Site" in foreign else "evil"
    known = f"alike-known-{tag}@test.com"
    fresh = f"alike-fresh-{tag}@test.com"
    # Занятый адрес заводится ORM, а не прикладной регистрацией: при непустом
    # `smtp_host` (его ставит фикстура `mail`) та требует подтверждения почты.
    await _make_user(db_session, known)

    answers = []
    for email in (known, fresh):
        response = await client.post(
            "/register/send-code",
            data={"email": email},
            headers=foreign,
            follow_redirects=False,
        )
        answers.append((response.status_code, response.text))
        db_session.expire_all()
        assert await _records(db_session, email, "registration") == [], (
            "чужой источник завёл запись кода"
        )

    assert answers[0] == answers[1] == (403, ""), (
        f"ответы для занятого и свободного адреса различаются или не пусты: {answers}"
    )
    _nothing_was_sent(mail)


def _registration_own_page_cases():
    """Шаг x (свой источник x транспорт и запрос без заголовков) = 20 случаев."""
    cases = []
    for step in REGISTRATION_STEPS:
        for own, own_id in zip(OWN_ORIGIN_HEADER_SETS, ("same-origin", "own-origin")):
            cases.append(pytest.param(step, own, {}, id=f"{step}-{own_id}-plain"))
            cases.append(pytest.param(step, own, HTMX, id=f"{step}-{own_id}-htmx"))
        cases.append(pytest.param(step, {}, {}, id=f"{step}-headerless"))
    return cases


@pytest.mark.asyncio
@pytest.mark.parametrize("step, own, transport", _registration_own_page_cases())
async def test_the_own_page_and_a_headerless_client_still_pass_every_registration_step(
    client: AsyncClient,
    db_session: AsyncSession,
    test_settings,
    mail: dict,
    step: str,
    own: dict,
    transport: dict,
):
    """Граница D-01 не сдвинута: свой источник и запрос без заголовков проходят шаг."""
    tag = "".join(
        [
            "own" if "Origin" in own else "same" if own else "none",
            "-htmx" if transport else "-plain",
        ]
    )
    email = f"passes-{step}-{tag}@test.com"
    data = await _arrange_step(step, db_session, email, test_settings.secret_key)

    response = await _post_step(client, step, data, {**own, **transport})

    assert response.status_code != 403, "свой источник отказан"
    db_session.expire_all()
    records = await _records(db_session, email, "registration")
    if step == "send-code":
        assert len(records) == 1, "код не заведён"
        mail["verification"].assert_called_once()
    elif step == "verify":
        tokens = TOKEN_FIELD.findall(response.text)
        assert len(tokens) == 1, f"на экране {len(tokens)} токенов вместо одного"
        payload = decode_verification_token(tokens[0], test_settings.secret_key)
        assert payload and payload["verified"], "токен экрана пароля не подтверждён"
        (record,) = records
        assert record.verified_at is not None, "код не погашен"
    elif step == "resend-code":
        assert len(records) == 2, "новая запись кода не заведена"
        mail["verification"].assert_called_once()
    else:
        assert await _user_with(db_session, email) is not None, "учётка не создана"
        assert _session_cookie_set(response), "cookie сессии не выдана"


# --- Восстановление пароля: четыре шага (план 21-04) ----------------------------


@pytest.mark.asyncio
async def test_tracer_a_cross_site_recovery_request_sends_nothing(
    client: AsyncClient, db_session: AsyncSession, mail: dict
):
    """Сквозной срез ORIG-01: чужая форма не просит код восстановления на адрес человека."""
    email = "tracer-recovery@test.com"
    await _make_user(db_session, email)

    refused = await client.post(
        "/forgot-password/send-code",
        data={"email": email},
        headers={"Sec-Fetch-Site": "cross-site"},
        follow_redirects=False,
    )

    assert refused.status_code == 403, (
        "межсайтовый запрос кода восстановления отправил письмо: "
        f"код {refused.status_code} вместо 403"
    )
    assert refused.text == ""
    db_session.expire_all()
    assert await _records(db_session, email, "password_reset") == []
    mail["reset"].assert_not_called()

    own = await client.post(
        "/forgot-password/send-code",
        data={"email": email},
        headers={"Sec-Fetch-Site": "same-origin"},
        follow_redirects=False,
    )

    assert own.status_code != 403, "свой источник отказан"
    db_session.expire_all()
    assert len(await _records(db_session, email, "password_reset")) == 1
    mail["reset"].assert_called_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("transport", TRANSPORTS)
@pytest.mark.parametrize(
    "foreign", CROSS_ORIGIN_HEADER_SETS, ids=("cross-site", "evil-origin")
)
async def test_a_cross_origin_recovery_send_code_answers_a_known_and_an_unknown_address_alike(
    client: AsyncClient,
    db_session: AsyncSession,
    mail: dict,
    foreign: dict,
    transport: dict,
):
    """Отказ по источнику не различает известный и неизвестный адрес (quick 261124-ei9, T-21-18).

    Сверка стоит выше вопроса об учётке, поэтому оба ответа — один и тот же
    пустой 403, записей кода нет ни для одного, и `send_password_reset_email`
    не вызван (при непустом `smtp_host` фикстуры `mail`).
    """
    tag = f"{'cross' if 'Sec-Fetch-Site' in foreign else 'evil'}-{'htmx' if transport else 'plain'}"
    known = f"rec-alike-known-{tag}@test.com"
    unknown = f"rec-alike-unknown-{tag}@test.com"
    await _make_user(db_session, known)

    answers = []
    for email in (known, unknown):
        response = await client.post(
            "/forgot-password/send-code",
            data={"email": email},
            headers={**foreign, **transport},
            follow_redirects=False,
        )
        answers.append((response.status_code, response.text))
        db_session.expire_all()
        assert await _records(db_session, email, "password_reset") == [], (
            "чужой источник завёл запись кода восстановления"
        )

    assert answers[0] == answers[1] == (403, ""), (
        f"ответы для известного и неизвестного адреса различаются или не пусты: {answers}"
    )
    _nothing_was_sent(mail)


RECOVERY_STEPS = ("verify", "resend-code", "reset")


async def _seed_aged_recovery_code(
    db_session: AsyncSession, email: str, *, age_seconds: int = 120
) -> None:
    """Живой код восстановления, выданный `age_seconds` секунд назад (старше минуты)."""
    now = datetime.now(timezone.utc)
    db_session.add(
        EmailVerificationCode(
            email=email,
            code=SEEDED_CODE,
            purpose="password_reset",
            expires_at=now + timedelta(minutes=10),
            created_at=now - timedelta(seconds=age_seconds),
        )
    )
    await db_session.commit()


async def _arrange_recovery_step(
    step: str,
    client: AsyncClient,
    db_session: AsyncSession,
    email: str,
    secret_key: str,
) -> dict:
    """Посев шага восстановления: пользователь, запись кода, ПОЛНАЯ форма.

    Токен `reset` — только настоящим подтверждением кода (`_recovered_token`):
    кованый без отпечатка получил бы «Ссылка устарела» и сделал бы проверку
    вакуумной (план 21-01).
    """
    await _make_user(db_session, email)
    if step == "send-code":
        return {"email": email}
    if step == "verify":
        await _seed_recovery_code(db_session, email)
        return {"token": _reset_token(email, secret_key), "code": SEEDED_CODE}
    if step == "resend-code":
        await _seed_aged_recovery_code(db_session, email)
        return {"token": _reset_token(email, secret_key)}
    return {
        "token": await _recovered_token(client, db_session, email, secret_key),
        "password": NEW_PASSWORD,
    }


async def _post_recovery_step(
    client: AsyncClient, step: str, data: dict, headers: dict
):
    """Адреса записаны ЛИТЕРАЛАМИ (гейт `test_htmx_post_pairs.py`)."""
    if step == "send-code":
        return await client.post(
            "/forgot-password/send-code",
            data=data,
            headers=headers,
            follow_redirects=False,
        )
    if step == "verify":
        return await client.post(
            "/forgot-password/verify",
            data=data,
            headers=headers,
            follow_redirects=False,
        )
    if step == "resend-code":
        return await client.post(
            "/forgot-password/resend-code",
            data=data,
            headers=headers,
            follow_redirects=False,
        )
    return await client.post(
        "/forgot-password/reset", data=data, headers=headers, follow_redirects=False
    )


async def _password_hash(db_session: AsyncSession, email: str) -> str:
    db_session.expire_all()
    return (
        await db_session.execute(select(User.password_hash).where(User.email == email))
    ).scalar_one()


@pytest.mark.asyncio
@pytest.mark.parametrize("transport", TRANSPORTS)
@pytest.mark.parametrize(
    "foreign", CROSS_ORIGIN_HEADER_SETS, ids=("cross-site", "evil-origin")
)
@pytest.mark.parametrize("step", RECOVERY_STEPS)
async def test_a_cross_origin_recovery_step_is_refused_and_changes_nothing(
    client: AsyncClient,
    db_session: AsyncSession,
    test_settings,
    mail: dict,
    step: str,
    foreign: dict,
    transport: dict,
):
    """Чужой источник: пустой 403 и ни одного побочного эффекта шага (D-07, T-21-16, T-21-17)."""
    tag = f"{'cross' if 'Sec-Fetch-Site' in foreign else 'evil'}-{'htmx' if transport else 'plain'}"
    email = f"rec-refused-{step}-{tag}@test.com"
    data = await _arrange_recovery_step(
        step, client, db_session, email, test_settings.secret_key
    )
    hash_before = await _password_hash(db_session, email)
    mail["reset"].reset_mock()

    response = await _post_recovery_step(client, step, data, {**foreign, **transport})

    assert response.status_code == 403, (
        f"межсайтовый шаг восстановления изменил состояние ({step}): "
        f"код {response.status_code} вместо 403"
    )
    assert response.text == ""
    assert not TOKEN_FIELD.search(response.text)
    assert _no_session_cookie_at_all(response)
    _nothing_was_sent(mail)

    db_session.expire_all()
    records = await _records(db_session, email, "password_reset")
    if step == "verify":
        (record,) = records
        assert record.attempts == 0, "чужой источник потратил попытку кода"
        assert record.verified_at is None, "чужой источник погасил код"
    elif step == "resend-code":
        assert len(records) == 1, "чужой источник завёл вторую запись кода"
    assert await _password_hash(db_session, email) == hash_before, (
        "чужой источник сменил пароль"
    )


@pytest.mark.asyncio
async def test_a_cross_origin_refusal_does_not_spend_the_reset_token(
    client: AsyncClient,
    db_session: AsyncSession,
    test_settings,
    mail: dict,
):
    """Отказ по источнику токен не тратит: тем же токеном пароль меняется со своего источника (D-02, T-21-16)."""
    email = "rec-token-kept@test.com"
    await _make_user(db_session, email)
    token = await _recovered_token(client, db_session, email, test_settings.secret_key)
    hash_before = await _password_hash(db_session, email)
    data = {"token": token, "password": NEW_PASSWORD}

    refused = await client.post(
        "/forgot-password/reset",
        data=data,
        headers={"Sec-Fetch-Site": "cross-site"},
        follow_redirects=False,
    )
    assert refused.status_code == 403
    assert await _password_hash(db_session, email) == hash_before

    own = await client.post(
        "/forgot-password/reset",
        data=data,
        headers={"Sec-Fetch-Site": "same-origin"},
        follow_redirects=False,
    )
    assert own.headers["location"] == RESET_DONE_LANDING, (
        "отказ по источнику потратил токен: тот же токен со своего источника не прошёл"
    )
    assert await _password_hash(db_session, email) != hash_before

    client.cookies.clear()
    login = await client.post(
        "/login",
        data={"email": email, "password": NEW_PASSWORD},
        follow_redirects=False,
    )
    assert _session_cookie_set(login), "новым паролем войти не удалось"


def _recovery_own_page_cases():
    """Шаг x (свой источник x транспорт и запрос без заголовков) = 4 x 5 = 20 случаев."""
    cases = []
    for step in ("send-code", *RECOVERY_STEPS):
        for own, own_id in zip(OWN_ORIGIN_HEADER_SETS, ("same-origin", "own-origin")):
            cases.append(pytest.param(step, own, {}, id=f"{step}-{own_id}-plain"))
            cases.append(pytest.param(step, own, HTMX, id=f"{step}-{own_id}-htmx"))
        cases.append(pytest.param(step, {}, {}, id=f"{step}-headerless"))
    return cases


@pytest.mark.asyncio
@pytest.mark.parametrize("step, own, transport", _recovery_own_page_cases())
async def test_the_own_page_and_a_headerless_client_still_pass_every_recovery_step(
    client: AsyncClient,
    db_session: AsyncSession,
    test_settings,
    mail: dict,
    step: str,
    own: dict,
    transport: dict,
):
    """Граница D-01 не сдвинута: свой источник и запрос без заголовков проходят шаг."""
    tag = "".join(
        [
            "own" if "Origin" in own else "same" if own else "none",
            "-htmx" if transport else "-plain",
        ]
    )
    email = f"rec-passes-{step}-{tag}@test.com"
    data = await _arrange_recovery_step(
        step, client, db_session, email, test_settings.secret_key
    )
    hash_before = await _password_hash(db_session, email)
    mail["reset"].reset_mock()

    response = await _post_recovery_step(client, step, data, {**own, **transport})

    assert response.status_code != 403, "свой источник отказан"
    db_session.expire_all()
    records = await _records(db_session, email, "password_reset")
    if step == "send-code":
        assert len(records) == 1, "код не заведён"
        mail["reset"].assert_called_once()
    elif step == "verify":
        tokens = TOKEN_FIELD.findall(response.text)
        assert len(tokens) == 1, f"на экране {len(tokens)} токенов вместо одного"
        payload = decode_verification_token(tokens[0], test_settings.secret_key)
        assert payload and payload["verified"], "токен экрана пароля не подтверждён"
        (record,) = records
        assert record.verified_at is not None, "код не погашен"
    elif step == "resend-code":
        assert len(records) == 2, "новая запись кода не заведена"
        mail["reset"].assert_called_once()
    else:
        assert await _password_hash(db_session, email) != hash_before, (
            "пароль не сменился"
        )
        if transport:
            assert response.headers["hx-redirect"] == RESET_DONE_LANDING
        else:
            assert response.headers["location"] == RESET_DONE_LANDING


@pytest.mark.asyncio
async def test_under_another_identity_the_dependency_answers_before_the_origin_check(
    admin_client: AsyncClient, db_session: AsyncSession, test_settings
):
    """Порядок «зависимость → сверка» (D-03): под чужой личностью отвечает зависимость.

    Годная форма, чужой источник, чужая личность: без htmx отказ зависимости
    несёт тело `detail` (пустой 403 сверки его не имеет), с htmx — 204 и переход
    заголовком на домашний экран с кодом отказа (у сверки — пустой 403 без
    заголовка). Пароль цели не меняется.
    """
    from tests.test_pages.test_impersonation import TARGET_EMAIL, _enter, _seed_target

    target_id = await _seed_target(admin_client, db_session)
    await _enter(admin_client, target_id)
    hash_before = await _password_hash(db_session, TARGET_EMAIL)
    data = {
        "token": create_verification_token(
            TARGET_EMAIL,
            test_settings.secret_key,
            verified=True,
            purpose="password_reset",
        ),
        "password": NEW_PASSWORD,
    }

    bare = await admin_client.post(
        "/forgot-password/reset",
        data=data,
        headers={"Sec-Fetch-Site": "cross-site"},
        follow_redirects=False,
    )
    assert bare.status_code == 403
    assert bare.text != "", (
        "под чужой личностью ответила сверка источника (пустой 403), а не зависимость"
    )

    over_htmx = await admin_client.post(
        "/forgot-password/reset",
        data=data,
        headers={"Sec-Fetch-Site": "cross-site", **HTMX},
        follow_redirects=False,
    )
    assert over_htmx.status_code == 204, (
        "под чужой личностью ответила сверка источника, а не зависимость: "
        f"код {over_htmx.status_code} вместо 204"
    )
    assert over_htmx.headers.get("HX-Location") == IMPERSONATION_REFUSED_LOCATION
    assert over_htmx.content == b""
    assert await _password_hash(db_session, TARGET_EMAIL) == hash_before
