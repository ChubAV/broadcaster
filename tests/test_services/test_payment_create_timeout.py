"""PAY-03, уровень сервиса: исход намерения при таймауте и отмене, пул, ответ владельца по Q1.

ПРЕДМЕТ. Вызов `YooPayment.create` уходит в выделенный пул `_YOOKASSA_EXECUTOR` и
ограничен сроком `YOOKASSA_CALL_TIMEOUT_SECONDS`. Здесь закреплено то, что страница
оплаты увидеть не может: что отмена задачи посреди вызова гасит резерв, что у таймаута
своя запись журнала, что вызов идёт именно в своём пуле, что задание из очереди пула
срок снимает, и что запоздалый успех потока ничего не пишет в базу (ответ владельца
2026-11-25 на Open Question 1 из `22-RESEARCH.md`, вариант A).

ПОЧЕМУ ЖУРНАЛ ПРОВЕРЯЕТСЯ ПОДМЕНОЙ ЖУРНАЛА, А НЕ `caplog`. `alembic/env.py` вызывает
`fileConfig()`, который в полной суите отключает уже созданные логгеры: тест на
`caplog` зелен в одиночку и красен в суите. Подмена `logger` модуля от этого не зависит.

ПОЧЕМУ ВРЕМЯ МЕРЯЕТСЯ ОТ ОБЩЕГО `t0` (в файле страницы). Блокирующий вызов в цикле
останавливает и таймеры, поэтому время, снятое после сна корутины, показало бы почти
ноль на неизменённом коде.

Подменённый SDK держится на `threading.Event`, освобождаемом в `finally`: поток,
оставшийся ждать в пуле, дожил бы до соседних тестов. Настоящая сеть ЮKassa в суите не
участвует.
"""
import asyncio
import threading
import time
from contextlib import contextmanager
from unittest.mock import MagicMock, patch

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from yookassa.domain.notification import WebhookNotificationEventType

from app.models.payment import Payment
from app.models.subscription import Subscription
from app.models.user import User
from app.services.payment_service import (
    _YOOKASSA_EXECUTOR,
    KIND_SUBSCRIPTION,
    PaymentCreationError,
    PaymentCreationTimeout,
    create_payment,
    handle_webhook,
)

ACCESS_PRICE = "3000.00"
EVENT_SUCCEEDED = WebhookNotificationEventType.PAYMENT_SUCCEEDED

# Сколько подменённый SDK держит вызов, если его не освободили раньше.
HANG_SECONDS = 5.0


def _yoo_settings():
    mock_settings = MagicMock()
    mock_settings.yookassa_shop_id = "shop123"
    mock_settings.yookassa_secret_key = "secret"
    mock_settings.yookassa_return_url = "https://app.com/billing"
    mock_settings.app_name = "Broadcaster"
    return mock_settings


def _yoo_payment(payment_id: str):
    payment = MagicMock()
    payment.id = payment_id
    payment.confirmation = MagicMock()
    payment.confirmation.confirmation_url = f"https://yookassa.ru/pay/{payment_id}"
    return payment


@contextmanager
def _sdk(side_effect, timeout: float):
    """Подменённые настройки ЮKassa, срок ожидания и SDK; отдаёт мок вызова наружу."""
    with patch(
        "app.services.payment_service.get_settings", return_value=_yoo_settings()
    ), patch(
        "app.services.payment_service.YOOKASSA_CALL_TIMEOUT_SECONDS",
        timeout,
        create=True,
    ), patch(
        "app.services.payment_service.YooPayment.create", side_effect=side_effect
    ) as create_mock:
        yield create_mock


def _hanging(
    release: threading.Event, payment_id: str = "yoo_late", *,
    finished: threading.Event | None = None,
):
    """Вызов SDK, который ждёт `release` настоящей блокировкой потока."""

    def _create(body, idempotency_key):
        try:
            release.wait(HANG_SECONDS)
            return _yoo_payment(payment_id)
        finally:
            if finished is not None:
                finished.set()

    return _create


async def _user(db, email: str = "timeout@t.com") -> User:
    user = User(email=email, password_hash="h", name="T")
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


async def _subscribe(db, user: User):
    return await create_payment(
        db,
        user_id=user.id,
        price=ACCESS_PRICE,
        kind=KIND_SUBSCRIPTION,
        plan=None,
        package_name=None,
        messages_count=None,
        switch_authorized=None,
    )


async def _rows(db, user: User) -> list[tuple[str, str | None]]:
    db.expunge_all()
    result = await db.execute(
        select(Payment.status, Payment.yookassa_payment_id)
        .where(Payment.user_id == user.id)
        .order_by(Payment.id)
    )
    return [(status, yoo_id) for status, yoo_id in result.all()]


async def _drain_pool() -> None:
    """Дождаться, пока пул возьмёт контрольное задание из очереди."""
    loop = asyncio.get_running_loop()
    await asyncio.wait_for(
        loop.run_in_executor(_YOOKASSA_EXECUTOR, lambda: None), timeout=HANG_SECONDS
    )


@pytest.mark.asyncio
async def test_a_cancelled_call_does_not_leave_a_pending_reserve(db_session):
    """Отмена задачи посреди вызова гасит резерв, а не оставляет его `pending`.

    До фазы вызов SDK был синхронным, и отменить задачу посреди него было нельзя.
    С `await` отмена (обрыв клиента, остановка сервера) пролетает мимо
    `except Exception` — это `BaseException` — и без своей ветки резерв оставался
    `pending`, запирая человека потолком на сутки (замер RESEARCH Q-D).
    """
    user = await _user(db_session)
    release = threading.Event()

    with _sdk(_hanging(release), timeout=HANG_SECONDS):
        task = asyncio.create_task(_subscribe(db_session, user))
        try:
            await asyncio.sleep(0.3)
            task.cancel()
            with pytest.raises(asyncio.CancelledError):
                await task
        finally:
            release.set()
        await _drain_pool()

    assert await _rows(db_session, user) == [("expired", None)], (
        "отмена оставила резерв pending — человек заперт потолком на сутки"
    )


@pytest.mark.asyncio
async def test_cancellation_during_timeout_cleanup_still_expires_the_reserve(db_session):
    user = await _user(db_session)
    user_id = user.id
    cleanup_started = asyncio.Event()
    release_commit = asyncio.Event()
    release_sdk = threading.Event()
    original_commit = db_session.commit
    commits = 0

    async def commit():
        nonlocal commits
        commits += 1
        if commits == 2:  # The first commit reserves the intent.
            cleanup_started.set()
            await release_commit.wait()
        await original_commit()

    with patch.object(db_session, "commit", side_effect=commit):
        with _sdk(_hanging(release_sdk), timeout=0.1):
            task = asyncio.create_task(_subscribe(db_session, user))
            try:
                await asyncio.wait_for(cleanup_started.wait(), timeout=3)
                task.cancel()
                await asyncio.sleep(0)
                release_commit.set()
                with pytest.raises(asyncio.CancelledError):
                    await task
            finally:
                release_commit.set()
                release_sdk.set()

    await db_session.rollback()
    async with AsyncSession(bind=db_session.bind) as reader:
        status = await reader.scalar(select(Payment.status).where(Payment.user_id == user_id))
    assert status == "expired"


@pytest.mark.asyncio
async def test_the_timeout_has_its_own_journal_event(db_session):
    """Таймаут пишет свою запись `payment_create_timeout`, а не `payment_create_failed`.

    Журнал проверяется подменой логгера модуля (см. шапку файла).
    """
    user = await _user(db_session)
    release = threading.Event()

    with patch("app.services.payment_service.logger") as log:
        with _sdk(_hanging(release), timeout=0.3) as create_mock:
            try:
                with pytest.raises(PaymentCreationTimeout) as raised:
                    await _subscribe(db_session, user)
            finally:
                release.set()
            await _drain_pool()

    assert isinstance(raised.value, PaymentCreationError)
    errors = [call for call in log.error.call_args_list]
    names = [call.args[0] for call in errors]
    assert names.count("payment_create_timeout") == 1, names
    assert "payment_create_failed" not in names, names
    fields = next(c for c in errors if c.args[0] == "payment_create_timeout").kwargs
    assert fields["user_id"] == user.id
    assert fields["kind"] == "subscription"
    assert fields["amount"] == ACCESS_PRICE
    assert fields["timeout_seconds"] == 0.3
    assert fields["idempotency_key"] == create_mock.call_args.args[1]


@pytest.mark.asyncio
async def test_the_sdk_call_runs_in_the_dedicated_pool(db_session):
    """Вызов SDK идёт в потоке пула `yookassa`, а не в `MainThread` и не в `asyncio_`."""
    user = await _user(db_session)
    seen: list[str] = []

    def _create(body, idempotency_key):
        seen.append(threading.current_thread().name)
        return _yoo_payment("yoo_pool")

    with _sdk(_create, timeout=HANG_SECONDS):
        await _subscribe(db_session, user)

    assert len(seen) == 1
    assert seen[0].startswith("yookassa"), f"вызов SDK прошёл в потоке {seen[0]!r}"
    assert not seen[0].startswith(("MainThread", "asyncio_"))


@pytest.mark.asyncio
async def test_a_queued_call_is_dropped_by_the_timeout(db_session):
    """Задание, стоявшее в очереди пула за восемью занятыми потоками, срок снимает.

    Запущенный поток таймаут не прерывает, а вот ещё не начатое задание
    `asyncio.wait_for` отменяет вместе с будущим пула: SDK для него не вызывается
    ни разу, и запоздалого платежа от него возникнуть не может.
    """
    user = await _user(db_session)
    release = threading.Event()
    started = [threading.Event() for _ in range(8)]

    def _occupy(index: int):
        started[index].set()
        release.wait(HANG_SECONDS)

    recorded = MagicMock(return_value=_yoo_payment("yoo_never"))
    try:
        for index in range(8):
            _YOOKASSA_EXECUTOR.submit(_occupy, index)
        deadline = time.monotonic() + HANG_SECONDS
        while not all(event.is_set() for event in started):
            assert time.monotonic() < deadline, "пул не занят восемью заданиями"
            await asyncio.sleep(0.01)

        with _sdk(recorded, timeout=0.3) as create_mock:
            with pytest.raises(PaymentCreationTimeout):
                await _subscribe(db_session, user)
            release.set()
            await _drain_pool()
    finally:
        release.set()

    assert create_mock.call_count == 0, "задание из очереди пула всё же позвонило в SDK"


@pytest.mark.asyncio
async def test_a_late_success_writes_nothing_and_an_unknown_webhook_credits_nothing(
    db_session,
):
    """Запоздалый успех потока ничего не пишет; вебхук по неизвестному id не зачисляет.

    ОТВЕТ ВЛАДЕЛЬЦА 2026-11-25 (Open Question 1, вариант A; `22-RESEARCH.md`,
    §Open Questions (RESOLVED)). Для таймаута запоздалое `payment.succeeded`
    НЕ зачисляется: у резерва нет идентификатора платежа, вебхук ищет строку по
    идентификатору и не находит (`webhook_payment_not_found`). Это не потеря денег,
    пока `confirmation_url` не доставлен человеку: оплатить такой платёж некому.
    Варианты «детерминированный ключ и повтор» и «GET/отмена у ЮKassa после
    таймаута» отвергнуты владельцем.
    """
    user = await _user(db_session)
    release = threading.Event()
    finished = threading.Event()
    user_id = user.id

    with _sdk(_hanging(release, "yoo_late", finished=finished), timeout=0.3):
        try:
            with pytest.raises(PaymentCreationTimeout):
                await _subscribe(db_session, user)
        finally:
            release.set()
        assert await asyncio.to_thread(finished.wait, HANG_SECONDS)

    assert await _rows(db_session, user) == [("expired", None)]
    processed = await handle_webhook(
        db_session,
        EVENT_SUCCEEDED,
        {"object": {"id": "yoo_late", "status": "succeeded"}},
    )
    assert processed is False, "уведомление по неизвестному платежу зачислено"
    granted = await db_session.scalar(
        select(func.count())
        .select_from(Subscription)
        .where(Subscription.user_id == user_id)
    )
    assert granted == 0
