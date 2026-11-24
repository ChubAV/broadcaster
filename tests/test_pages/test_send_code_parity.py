"""ШАГИ ОТПРАВКИ КОДА НЕ РАЗЛИЧАЮТ АДРЕСА (quick-задача 261124-ei9).

Предмет — оракул перечисления адресов на страничной авторизации (todo
`send-code-status-reveals-account`). Шаги отправки кода, повтора и подтверждения
обоих путей — регистрации и восстановления пароля — не имеют права по ответу
сказать анониму, есть ли за адресом учётная запись. Уравнены ВСЕ ТРИ признака
(решение владельца QD-1), а не один: починка одного бесполезна, пока два других
говорят то же самое.

  * статус + текст + экран: оба исхода — 200 и один экран кода (QD-2);
  * минута между кодами: на каждый не-минутный запрос заводится запись кода,
    холостая для занятого (регистрация) и неизвестного (восстановление) адреса,
    поэтому второй запрос в течение минуты отвечает одинаково (QD-3);
  * время ответа: письмо уходит `BackgroundTasks` ПОСЛЕ ответа, ответ SMTP не
    ждёт (QD-4).

Сверх трёх признаков: письмо уходит по состоянию адреса (QD-5, QD-6), а
подтверждение кода никогда не принимает код для занятого/неизвестного адреса —
даже точный код холостой записи (QD-7).

⚠️ СРАВНИВАЮТСЯ НОРМАЛИЗОВАННЫЕ ТЕЛА. Значение токена (подпись зависит от
адреса) и сам адрес подменяются метками — иначе два тела различались бы тем, что
и должно различаться, и правило красило бы честное равенство. Всё остальное
сравнивается байт в байт.

⚠️ ТЕКСТЫ ВЫПИСАНЫ БУКВАЛЬНО, А НЕ ИМПОРТИРОВАНЫ из проверяемого модуля:
константа, импортированная из `app/pages/auth.py`, равна себе при любой правке.
"""
import asyncio
import re
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch
from urllib.parse import urlencode

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.dependencies import get_db, get_settings
from app.main import create_app
from app.models.email_verification import EmailVerificationCode
from app.models.user import User
from app.services.auth_service import create_verification_token, hash_password

HTMX_HEADERS = {"HX-Request": "true"}
TRANSPORTS = ({}, HTMX_HEADERS)

NEUTRAL_ALREADY_SENT = (
    "Если адрес подходит, письмо на него уже отправлено. "
    "Подождите минуту перед повторной отправкой."
)
NEUTRAL_RESEND_DONE = "Если адрес подходит, мы отправили на него новое письмо."
RESEND_TOO_EARLY = "Подождите минуту перед повторной отправкой."
WRONG_CODE_4_LEFT = "Неверный код. Осталось попыток: 4"

TOKEN_VALUE = re.compile(r'(name="token" value=")[^"]*(")')
CODE_VALUE = re.compile(r'value="\d{6}"')
RESPONSE_DEADLINE_SECONDS = 5


def _normalized(text: str, *emails: str) -> str:
    """Тело ответа без значения токена, набранного кода и адресов."""
    text = TOKEN_VALUE.sub(r"\1TOKEN\2", text)
    text = CODE_VALUE.sub('value="CODE"', text)
    for index, email in enumerate(emails):
        text = text.replace(email, "ADDRESS" if index == 0 else f"ADDRESS{index}")
    return text


def _hx_headers(response) -> set[str]:
    return {name.lower() for name in response.headers if name.lower().startswith("hx-")}


def _transport(headers: dict) -> str:
    return "htmx" if headers else "без htmx"


def _suffix(headers: dict) -> str:
    return "htmx" if headers else "bare"


async def _make_user(db_session: AsyncSession, email: str) -> User:
    user = User(email=email, password_hash=hash_password("old-password-1"), name="Владелец")
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


async def _records(db_session: AsyncSession, email: str, purpose: str) -> list[EmailVerificationCode]:
    result = await db_session.execute(
        select(EmailVerificationCode).where(
            EmailVerificationCode.email == email,
            EmailVerificationCode.purpose == purpose,
        )
    )
    return list(result.scalars().all())


async def _seed_record(
    db_session: AsyncSession, email: str, purpose: str, *, age_seconds: int
) -> None:
    now = datetime.now(timezone.utc)
    db_session.add(
        EmailVerificationCode(
            email=email,
            code="123456",
            purpose=purpose,
            expires_at=now + timedelta(minutes=10),
            created_at=now - timedelta(seconds=age_seconds),
        )
    )
    await db_session.commit()


def _first_token(text: str) -> str:
    match = re.search(r'name="token" value="([^"]*)"', text)
    assert match, "на экране нет скрытого поля токена"
    return match.group(1)


@pytest_asyncio.fixture
async def mail(test_settings):
    """SMTP «настроен», все отправители модуля подменены — настоящий не пойдёт.

    Ставя `smtp_host`, правило ОБЯЗАНО подменить ВСЕ отправители модуля
    `app.pages.auth`: иначе пойдёт настоящий SMTP.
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


# --- Восстановление пароля ----------------------------------------------------


@pytest.mark.asyncio
async def test_recovery_email_step_answers_known_and_unknown_addresses_alike(
    client: AsyncClient, db_session: AsyncSession
):
    """Известный и неизвестный адрес — 200, один экран кода, равные тела (QD-1, QD-2)."""
    for headers in TRANSPORTS:
        transport = _transport(headers)
        known = f"par-rec-known-{_suffix(headers)}@test.com"
        unknown = f"par-rec-unknown-{_suffix(headers)}@test.com"
        await _make_user(db_session, known)

        answers = []
        for email in (known, unknown):
            response = await client.post(
                "/forgot-password/send-code",
                data={"email": email},
                headers=headers,
                follow_redirects=False,
            )
            assert response.status_code == 200, (
                f"шаг адреса восстановления ({transport}, {email}) ответил "
                f"{response.status_code} вместо 200 — статус различает адреса"
            )
            assert 'action="/forgot-password/verify"' in response.text, (
                f"({transport}, {email}) ответ — не экран кода восстановления"
            )
            assert "зарегистрирован, мы отправили на него 6-значный код" in response.text, (
                f"({transport}, {email}) на экране нет нейтральной строки"
            )
            answers.append(response)

        known_answer, unknown_answer = answers
        assert _normalized(known_answer.text, known) == _normalized(
            unknown_answer.text, unknown
        ), f"тела ответов ({transport}) различаются — экран выдаёт состояние адреса"
        assert _hx_headers(known_answer) == _hx_headers(unknown_answer), (
            f"заголовки HX-* ({transport}) различаются"
        )
        assert not (
            _hx_headers(known_answer) & {"hx-location", "hx-redirect", "hx-push-url"}
        ), f"({transport}) смена экрана несёт заголовок перехода"


@pytest.mark.asyncio
async def test_recovery_cooldown_answers_known_and_unknown_addresses_alike(
    client: AsyncClient, db_session: AsyncSession
):
    """Минута между кодами — одинаково; запись кода одна и у известного, и у неизвестного (QD-3)."""
    for headers in TRANSPORTS:
        transport = _transport(headers)
        known = f"par-rec-cool-known-{_suffix(headers)}@test.com"
        unknown = f"par-rec-cool-unknown-{_suffix(headers)}@test.com"
        await _make_user(db_session, known)

        second = {}
        for email in (known, unknown):
            first = await client.post(
                "/forgot-password/send-code", data={"email": email}, headers=headers
            )
            assert first.status_code == 200, f"первый запрос ({email}) ответил {first.status_code}"
            second[email] = await client.post(
                "/forgot-password/send-code",
                data={"email": email},
                headers=headers,
                follow_redirects=False,
            )
            assert second[email].status_code == 200, (
                f"второй запрос в минуту ({transport}, {email}) ответил "
                f"{second[email].status_code} вместо 200"
            )
            assert NEUTRAL_ALREADY_SENT in second[email].text, (
                f"({transport}, {email}) нет нейтрального текста минуты"
            )
            assert len(await _records(db_session, email, "password_reset")) == 1, (
                f"после двух запросов ({transport}, {email}) записей кода не одна — "
                "минута считается по-разному"
            )

        assert _normalized(second[known].text, known) == _normalized(
            second[unknown].text, unknown
        ), f"тела ответов минуты ({transport}) различаются"


@pytest.mark.asyncio
async def test_recovery_mail_goes_to_a_known_address_only(
    client: AsyncClient, db_session: AsyncSession, mail
):
    """Письмо сброса — известному адресу с кодом записи; неизвестному — ни одного (QD-6)."""
    known = "par-rec-mail-known@test.com"
    unknown = "par-rec-mail-unknown@test.com"
    await _make_user(db_session, known)

    response = await client.post("/forgot-password/send-code", data={"email": unknown})
    assert response.status_code == 200
    assert mail["reset"].await_count == 0, "неизвестному адресу ушло письмо сброса"
    assert mail["verification"].await_count == 0, "неизвестному адресу ушло письмо с кодом"

    response = await client.post("/forgot-password/send-code", data={"email": known})
    assert response.status_code == 200
    assert mail["reset"].await_count == 1, "известному адресу письмо сброса не ушло"
    sent = mail["reset"].await_args.kwargs
    assert sent["to_email"] == known
    record = (await _records(db_session, known, "password_reset"))[0]
    assert sent["code"] == record.code, "в письме не тот код, что записан в БД"
    assert mail["verification"].await_count == 0


class _RawPost:
    """Сырой ASGI-вызов POST: кадры ответа собираются, пока приложение живёт.

    Приложение собирается ровно как в фикстуре `client`. `receive` отдаёт тело
    один раз, затем молчит до конца теста и только тогда сообщает
    `http.disconnect` — как настоящий сервер, не закрывающий соединение раньше
    времени. Событие `finished` встаёт на последнем кадре тела.
    """

    def __init__(self, test_settings, db_session, path: str, form: dict):
        self.app = create_app(settings=test_settings)
        self.app.dependency_overrides[get_db] = lambda: db_session
        self.app.dependency_overrides[get_settings] = lambda: test_settings
        self.path = path
        self.body = urlencode(form).encode()
        self.frames: list[dict] = []
        self.finished = asyncio.Event()
        self.disconnect = asyncio.Event()
        self.task: asyncio.Task | None = None

    async def _receive(self):
        if not getattr(self, "_body_sent", False):
            self._body_sent = True
            return {"type": "http.request", "body": self.body, "more_body": False}
        await self.disconnect.wait()
        return {"type": "http.disconnect"}

    async def _send(self, message):
        self.frames.append(message)
        if message["type"] == "http.response.body" and not message.get("more_body", False):
            self.finished.set()

    def start(self) -> None:
        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": self.path,
            "raw_path": self.path.encode(),
            "query_string": b"",
            "headers": [
                (b"host", b"test"),
                (b"content-type", b"application/x-www-form-urlencoded"),
                (b"content-length", str(len(self.body)).encode()),
            ],
            "client": ("127.0.0.1", 50000),
            "server": ("test", 80),
        }
        self.task = asyncio.create_task(self.app(scope, self._receive, self._send))

    async def stop(self) -> None:
        self.disconnect.set()
        if self.task is not None:
            await asyncio.wait_for(self.task, timeout=RESPONSE_DEADLINE_SECONDS)

    @property
    def status(self) -> int:
        start = next(f for f in self.frames if f["type"] == "http.response.start")
        return start["status"]


async def _assert_response_does_not_wait_for_the_mail(
    test_settings, db_session, *, path: str, email: str, sender: AsyncMock,
    entered: asyncio.Event, release: asyncio.Event,
):
    call = _RawPost(test_settings, db_session, path, {"email": email})
    call.start()
    try:
        try:
            await asyncio.wait_for(call.finished.wait(), timeout=RESPONSE_DEADLINE_SECONDS)
        except asyncio.TimeoutError:
            pytest.fail(
                f"ответ ждал письма: последний кадр тела не пришёл за "
                f"{RESPONSE_DEADLINE_SECONDS} с, пока отправитель заблокирован — "
                "время ответа выдаёт, есть ли письмо"
            )
        assert call.status == 200
        try:
            await asyncio.wait_for(entered.wait(), timeout=RESPONSE_DEADLINE_SECONDS)
        except asyncio.TimeoutError:
            pytest.fail("отправитель не вошёл — письмо потеряно")
    finally:
        release.set()
        await call.stop()
    assert sender.await_count == 1


@pytest.mark.asyncio
async def test_recovery_response_does_not_wait_for_the_mail(
    db_session: AsyncSession, test_settings, mail
):
    """Последний кадр ответа приходит, пока отправитель письма заблокирован (QD-4)."""
    email = "par-rec-raw@test.com"
    await _make_user(db_session, email)
    entered, release = asyncio.Event(), asyncio.Event()

    async def blocked(**kwargs):
        entered.set()
        await release.wait()

    mail["reset"].side_effect = blocked
    await _assert_response_does_not_wait_for_the_mail(
        test_settings, db_session, path="/forgot-password/send-code", email=email,
        sender=mail["reset"], entered=entered, release=release,
    )


@pytest.mark.asyncio
async def test_recovery_verify_never_accepts_a_code_for_an_unknown_address(
    client: AsyncClient, db_session: AsyncSession
):
    """Точный код холостой записи неизвестного адреса не открывает сброс пароля (QD-7)."""
    unknown = "par-rec-verify-unknown@test.com"
    known = "par-rec-verify-known@test.com"
    await _make_user(db_session, known)

    step = await client.post("/forgot-password/send-code", data={"email": unknown})
    assert step.status_code == 200
    token = _first_token(step.text)
    dummy = (await _records(db_session, unknown, "password_reset"))[0]

    response = await client.post(
        "/forgot-password/verify", data={"token": token, "code": dummy.code}
    )
    assert response.status_code == 422, (
        f"точный код холостой записи принят ({response.status_code}) — "
        "сброс пароля несуществующему пользователю достижим"
    )
    assert WRONG_CODE_4_LEFT in response.text
    assert 'action="/forgot-password/reset"' not in response.text
    await db_session.refresh(dummy)
    assert dummy.attempts == 1, "счёт попыток холостой записи не как у настоящей"
    assert dummy.verified_at is None

    step = await client.post("/forgot-password/send-code", data={"email": known})
    real = (await _records(db_session, known, "password_reset"))[0]
    wrong = "000000" if real.code != "000000" else "111111"
    reference = await client.post(
        "/forgot-password/verify",
        data={"token": _first_token(step.text), "code": wrong},
    )
    assert reference.status_code == 422
    assert _normalized(response.text, unknown) == _normalized(reference.text, known), (
        "ответ подтверждения для неизвестного адреса отличается от ответа "
        "настоящего адреса с неверным кодом"
    )


@pytest.mark.asyncio
async def test_recovery_resend_answers_known_and_unknown_addresses_alike(
    client: AsyncClient, db_session: AsyncSession, test_settings, mail
):
    """Повтор: 200, нейтральный текст, равные тела; письмо — только известному (QD-3, QD-6)."""
    known = "par-rec-resend-known@test.com"
    unknown = "par-rec-resend-unknown@test.com"
    await _make_user(db_session, known)

    answers = {}
    for email in (known, unknown):
        await _seed_record(db_session, email, "password_reset", age_seconds=120)
        token = create_verification_token(
            email, test_settings.secret_key, purpose="password_reset"
        )
        answers[email] = await client.post(
            "/forgot-password/resend-code", data={"token": token}
        )
        assert answers[email].status_code == 200, (
            f"повтор ({email}) ответил {answers[email].status_code} вместо 200"
        )
        assert NEUTRAL_RESEND_DONE in answers[email].text, f"({email}) нет нейтрального текста"

    assert _normalized(answers[known].text, known) == _normalized(
        answers[unknown].text, unknown
    ), "тела ответов повтора различаются"
    assert mail["reset"].await_count == 1, "письмо сброса ушло не ровно одному адресу"
    assert mail["reset"].await_args.kwargs["to_email"] == known


@pytest.mark.asyncio
async def test_recovery_resend_cooldown_answers_alike(
    client: AsyncClient, db_session: AsyncSession, test_settings
):
    """Повтор раньше минуты — 422 с одним текстом и равными телами (QD-3)."""
    known = "par-rec-early-known@test.com"
    unknown = "par-rec-early-unknown@test.com"
    await _make_user(db_session, known)

    answers = {}
    for email in (known, unknown):
        await _seed_record(db_session, email, "password_reset", age_seconds=5)
        token = create_verification_token(
            email, test_settings.secret_key, purpose="password_reset"
        )
        answers[email] = await client.post(
            "/forgot-password/resend-code", data={"token": token}
        )
        assert answers[email].status_code == 422, (
            f"повтор раньше минуты ({email}) ответил {answers[email].status_code}"
        )
        assert RESEND_TOO_EARLY in answers[email].text

    assert _normalized(answers[known].text, known) == _normalized(
        answers[unknown].text, unknown
    ), "тела ответов минуты повтора различаются"


# --- Регистрация ----------------------------------------------------------------


@pytest.mark.asyncio
async def test_registration_email_step_answers_taken_and_free_addresses_alike(
    client: AsyncClient, db_session: AsyncSession
):
    """Занятый и свободный адрес — 200, один экран кода, равные тела (QD-1, QD-2).

    Фикстуру `mail` правило намеренно не берёт: оно проверяет ответ, а не письма.
    """
    for headers in TRANSPORTS:
        transport = _transport(headers)
        taken = f"par-reg-taken-{_suffix(headers)}@test.com"
        free = f"par-reg-free-{_suffix(headers)}@test.com"
        await _make_user(db_session, taken)

        answers = []
        for email in (taken, free):
            response = await client.post(
                "/register/send-code",
                data={"email": email},
                headers=headers,
                follow_redirects=False,
            )
            assert response.status_code == 200, (
                f"шаг адреса регистрации ({transport}, {email}) ответил "
                f"{response.status_code} вместо 200 — статус различает адреса"
            )
            assert 'action="/register/verify"' in response.text, (
                f"({transport}, {email}) ответ — не экран кода регистрации"
            )
            assert "подходит для регистрации, мы отправили на него 6-значный код" in response.text, (
                f"({transport}, {email}) на экране нет нейтральной строки"
            )
            answers.append(response)

        taken_answer, free_answer = answers
        assert _normalized(taken_answer.text, taken) == _normalized(
            free_answer.text, free
        ), f"тела ответов ({transport}) различаются — экран выдаёт состояние адреса"
        assert _hx_headers(taken_answer) == _hx_headers(free_answer), (
            f"заголовки HX-* ({transport}) различаются"
        )


@pytest.mark.asyncio
async def test_registration_cooldown_answers_taken_and_free_addresses_alike(
    client: AsyncClient, db_session: AsyncSession
):
    """Минута между кодами — одинаково; запись кода одна и у занятого, и у свободного (QD-3)."""
    for headers in TRANSPORTS:
        transport = _transport(headers)
        taken = f"par-reg-cool-taken-{_suffix(headers)}@test.com"
        free = f"par-reg-cool-free-{_suffix(headers)}@test.com"
        await _make_user(db_session, taken)

        second = {}
        for email in (taken, free):
            first = await client.post(
                "/register/send-code", data={"email": email}, headers=headers
            )
            assert first.status_code == 200, f"первый запрос ({email}) ответил {first.status_code}"
            second[email] = await client.post(
                "/register/send-code",
                data={"email": email},
                headers=headers,
                follow_redirects=False,
            )
            assert second[email].status_code == 200, (
                f"второй запрос в минуту ({transport}, {email}) ответил "
                f"{second[email].status_code} вместо 200"
            )
            assert NEUTRAL_ALREADY_SENT in second[email].text, (
                f"({transport}, {email}) нет нейтрального текста минуты"
            )
            assert len(await _records(db_session, email, "registration")) == 1, (
                f"после двух запросов ({transport}, {email}) записей кода не одна — "
                "минута считается по-разному"
            )

        assert _normalized(second[taken].text, taken) == _normalized(
            second[free].text, free
        ), f"тела ответов минуты ({transport}) различаются"


@pytest.mark.asyncio
async def test_registration_mail_matches_the_address_state(
    client: AsyncClient, db_session: AsyncSession, mail
):
    """Занятому — письмо о попытке без кода; свободному — письмо с кодом записи (QD-5)."""
    taken = "par-reg-mail-taken@test.com"
    free = "par-reg-mail-free@test.com"
    await _make_user(db_session, taken)

    response = await client.post("/register/send-code", data={"email": taken})
    assert response.status_code == 200
    assert mail["attempt"].await_count == 1, "занятому адресу письмо о попытке не ушло"
    sent = mail["attempt"].await_args.kwargs
    assert sent["to_email"] == taken
    assert "code" not in sent, "письмо о попытке получило код — регистрацию можно завершить"
    assert mail["verification"].await_count == 0, "занятому адресу ушло письмо с кодом"

    response = await client.post("/register/send-code", data={"email": free})
    assert response.status_code == 200
    assert mail["verification"].await_count == 1, "свободному адресу письмо с кодом не ушло"
    sent = mail["verification"].await_args.kwargs
    assert sent["to_email"] == free
    record = (await _records(db_session, free, "registration"))[0]
    assert sent["code"] == record.code, "в письме не тот код, что записан в БД"
    assert mail["attempt"].await_count == 1, "свободному адресу ушло письмо о попытке"


@pytest.mark.asyncio
@pytest.mark.parametrize("state", ["taken", "free"])
async def test_registration_response_does_not_wait_for_the_mail(
    db_session: AsyncSession, test_settings, mail, state
):
    """Последний кадр ответа приходит, пока отправитель письма заблокирован (QD-4)."""
    email = f"par-reg-raw-{state}@test.com"
    if state == "taken":
        await _make_user(db_session, email)
    sender = mail["attempt"] if state == "taken" else mail["verification"]
    entered, release = asyncio.Event(), asyncio.Event()

    async def blocked(**kwargs):
        entered.set()
        await release.wait()

    sender.side_effect = blocked
    await _assert_response_does_not_wait_for_the_mail(
        test_settings, db_session, path="/register/send-code", email=email,
        sender=sender, entered=entered, release=release,
    )


@pytest.mark.asyncio
async def test_registration_verify_never_accepts_a_code_for_a_taken_address(
    client: AsyncClient, db_session: AsyncSession
):
    """Точный код холостой записи занятого адреса не открывает регистрацию (QD-7)."""
    taken = "par-reg-verify-taken@test.com"
    free = "par-reg-verify-free@test.com"
    owner = await _make_user(db_session, taken)
    password_hash, name = owner.password_hash, owner.name
    users_before = len((await db_session.execute(select(User))).scalars().all())

    step = await client.post("/register/send-code", data={"email": taken})
    assert step.status_code == 200
    token = _first_token(step.text)
    dummy = (await _records(db_session, taken, "registration"))[0]

    response = await client.post(
        "/register/verify", data={"token": token, "code": dummy.code}
    )
    assert response.status_code == 422, (
        f"точный код холостой записи принят ({response.status_code}) — "
        "регистрация на занятый адрес достижима"
    )
    assert WRONG_CODE_4_LEFT in response.text
    assert 'action="/register/complete"' not in response.text
    await db_session.refresh(dummy)
    assert dummy.attempts == 1, "счёт попыток холостой записи не как у настоящей"
    assert dummy.verified_at is None

    await db_session.refresh(owner)
    assert owner.password_hash == password_hash and owner.name == name, (
        "учётная запись владельца адреса изменилась"
    )
    users_after = len((await db_session.execute(select(User))).scalars().all())
    assert users_after == users_before, "появился новый пользователь"

    step = await client.post("/register/send-code", data={"email": free})
    real = (await _records(db_session, free, "registration"))[0]
    wrong = "000000" if real.code != "000000" else "111111"
    reference = await client.post(
        "/register/verify", data={"token": _first_token(step.text), "code": wrong}
    )
    assert reference.status_code == 422
    assert _normalized(response.text, taken) == _normalized(reference.text, free), (
        "ответ подтверждения для занятого адреса отличается от ответа "
        "свободного адреса с неверным кодом"
    )


@pytest.mark.asyncio
async def test_registration_resend_answers_taken_and_free_addresses_alike(
    client: AsyncClient, db_session: AsyncSession, test_settings, mail
):
    """Повтор: 200, нейтральный текст, равные тела; занятому — письмо о попытке (QD-3, QD-5)."""
    taken = "par-reg-resend-taken@test.com"
    free = "par-reg-resend-free@test.com"
    await _make_user(db_session, taken)

    answers = {}
    for email in (taken, free):
        await _seed_record(db_session, email, "registration", age_seconds=120)
        token = create_verification_token(email, test_settings.secret_key)
        answers[email] = await client.post("/register/resend-code", data={"token": token})
        assert answers[email].status_code == 200, (
            f"повтор ({email}) ответил {answers[email].status_code} вместо 200"
        )
        assert NEUTRAL_RESEND_DONE in answers[email].text, f"({email}) нет нейтрального текста"

    assert _normalized(answers[taken].text, taken) == _normalized(
        answers[free].text, free
    ), "тела ответов повтора различаются"
    assert mail["attempt"].await_count == 1
    assert mail["attempt"].await_args.kwargs["to_email"] == taken
    assert mail["verification"].await_count == 1
    assert mail["verification"].await_args.kwargs["to_email"] == free


@pytest.mark.asyncio
async def test_registration_resend_cooldown_answers_alike(
    client: AsyncClient, db_session: AsyncSession, test_settings
):
    """Повтор раньше минуты — 422 с одним текстом и равными телами (QD-3)."""
    taken = "par-reg-early-taken@test.com"
    free = "par-reg-early-free@test.com"
    await _make_user(db_session, taken)

    answers = {}
    for email in (taken, free):
        await _seed_record(db_session, email, "registration", age_seconds=5)
        token = create_verification_token(email, test_settings.secret_key)
        answers[email] = await client.post("/register/resend-code", data={"token": token})
        assert answers[email].status_code == 422, (
            f"повтор раньше минуты ({email}) ответил {answers[email].status_code}"
        )
        assert RESEND_TOO_EARLY in answers[email].text

    assert _normalized(answers[taken].text, taken) == _normalized(
        answers[free].text, free
    ), "тела ответов минуты повтора различаются"
