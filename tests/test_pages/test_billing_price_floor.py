"""PAY-04 (D-01, D-02, Фаза 22): неправдоподобная цена подписки не принимает денег.

Предмет — правила отказа по цене, поток БОЕВОЙ: POST `/billing/subscribe` без
полей, цена приходит из `test_settings.subscription_price`, как её читает
сервер. Опечатка `SUBSCRIPTION_PRICE=0.05` в `.env` больше не продаёт месяц за
пять копеек молча: отказ наступает первой инструкцией подписочной ветки
`create_payment`, ДО уборки намерений, ДО резерва и ДО обращения к ЮKassa.

Тексты выписаны буквально (`MSG_DISABLED` — копией строки, а не ввозом реестра):
предмет проверки — что человек читает названную причину. Код ответа с числом
302 здесь не сравнивается НИ РАЗУ: такое сравнение на адресе POST двигает
`PAIRED_302_ASSERTIONS_DECLARED` в `tests/test_pages/test_htmx_post_pairs.py` и
требует пары. Исход перехода утверждается заголовком `location`, счётчиком
вызовов SDK и строками базы. Журнал проверяется подменой журнала модуля, а не
`caplog` (`alembic/env.py::fileConfig` глушит созданные логгеры в полной суите).
"""

from decimal import Decimal
from unittest.mock import patch

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.services.payment_service import (
    KIND_SUBSCRIPTION,
    STATUS_PENDING,
    ImplausiblePriceError,
    PaymentCreationError,
    create_payment,
    subscription_price_is_plausible,
)
from tests.test_pages.test_billing_payment_errors import (
    CONFIRMATION_URL,
    SAME_ORIGIN,
    _current_user,
    _payments_count,
    _yoo_payment,
    _yoo_settings,
)
from tests.test_services.test_payment_intent_cap import _intent, _rows, _sdk, _user

IMPLAUSIBLE_EVENT = "subscription_price_implausible"
DISABLED_LOCATION = "/billing?notice=payment_disabled"
MSG_DISABLED = "Оплата сейчас недоступна — обратитесь к администратору"


async def _subscribe_at(client: AsyncClient, settings: Settings, price: str):
    """Ставит цену, шлёт POST под подменами SDK и журнала, цену возвращает.

    Отдаёт `(response, create_mock, log)`. Цена восстанавливается в `finally`:
    `test_settings` — объект фикстуры, и утёкшая цена испортила бы соседние тесты.
    """
    original = settings.subscription_price
    settings.subscription_price = price
    try:
        with patch(
            "app.services.payment_service.get_settings",
            return_value=_yoo_settings(),
        ), patch(
            "app.services.payment_service.YooPayment.create",
            return_value=_yoo_payment(),
        ) as create_mock, patch("app.services.payment_service.logger") as log:
            response = await client.post(
                "/billing/subscribe",
                data={},
                headers=SAME_ORIGIN,
                follow_redirects=False,
            )
    finally:
        settings.subscription_price = original
    return response, create_mock, log


def _implausible_entries(log) -> list:
    return [
        call
        for call in log.error.call_args_list
        if call.args and call.args[0] == IMPLAUSIBLE_EVENT
    ]


@pytest.mark.asyncio
async def test_tracer_an_implausible_price_takes_no_money(
    authed_client: AsyncClient, db_session: AsyncSession, test_settings: Settings
):
    """Цена «0.05»: отказ PAYMENT_DISABLED до ЮKassa и до резерва, журнал называет цену.

    Причинный литерал RED: на коде до фазы SDK вызван один раз.
    """
    response, create_mock, log = await _subscribe_at(
        authed_client, test_settings, "0.05"
    )

    assert create_mock.call_count == 0, "SDK вызван при неправдоподобной цене"
    assert response.headers["location"] == DISABLED_LOCATION
    db_session.expire_all()
    assert await _payments_count(db_session) == 0
    entries = _implausible_entries(log)
    assert len(entries) == 1, "журнал не несёт ровно одной записи об отказе"
    user = await _current_user(db_session)
    fields = entries[0].kwargs
    assert fields["price"] == "0.05"
    assert fields["floor"] == "100.00"
    assert fields["user_id"] == user.id


async def _assert_refused(
    client: AsyncClient,
    db_session: AsyncSession,
    settings: Settings,
    price: str,
    reason: str,
) -> None:
    """Четыре утверждения отказа: SDK не вызван, адрес отказа, строк нет, след в журнале."""
    response, create_mock, log = await _subscribe_at(client, settings, price)

    assert create_mock.call_count == 0, reason
    assert response.headers["location"] == DISABLED_LOCATION
    db_session.expire_all()
    assert await _payments_count(db_session) == 0
    entries = _implausible_entries(log)
    assert len(entries) == 1, "журнал не несёт ровно одной записи об отказе"
    assert entries[0].kwargs["price"] == price


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "price",
    [" 100 ", "１００", "١٠٠", "1e3", "100_0", "+100", "100.000", "3000,00"],
)
async def test_a_strange_spelling_of_a_price_is_refused_too(
    authed_client: AsyncClient,
    db_session: AsyncSession,
    test_settings: Settings,
    price: str,
):
    """Цена уходит в `amount.value` ЮKassa как есть: принимается одна ASCII-запись.

    `Decimal` один принял бы пробелы, полноширинные и арабо-индийские цифры,
    экспоненту, подчёркивание и знак (замер RESEARCH Q-G).
    """
    await _assert_refused(
        authed_client, db_session, test_settings, price, "странное написание цены принято"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "price",
    [
        "0.05", "1.00", "30.00", "99.99", "0", "0.00", "-5", "NaN", "Infinity",
        "abc", "", "0" * 50 + "100",
    ],
)
async def test_every_implausible_price_is_refused_before_the_sdk(
    authed_client: AsyncClient,
    db_session: AsyncSession,
    test_settings: Settings,
    price: str,
):
    """Копеечная, нулевая, отрицательная, нефинитная и нечитаемая цена — один отказ."""
    await _assert_refused(
        authed_client, db_session, test_settings, price, "SDK вызван при неправдоподобной цене"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("price", ["100.00", "100", "100.5", "3000.00"])
async def test_the_floor_and_a_real_price_still_take_money(
    authed_client: AsyncClient,
    db_session: AsyncSession,
    test_settings: Settings,
    price: str,
):
    """Порог строгий: сам порог и здоровые цены проходят к ЮKassa."""
    response, create_mock, log = await _subscribe_at(
        authed_client, test_settings, price
    )

    assert create_mock.call_count == 1
    assert response.headers["location"] == CONFIRMATION_URL
    db_session.expire_all()
    assert await _payments_count(db_session) == 1
    row = (await _rows(db_session, await _current_user(db_session)))[0]
    assert row.status == STATUS_PENDING
    assert _implausible_entries(log) == []


@pytest.mark.asyncio
async def test_the_refusal_leaves_a_stale_intent_of_the_person_untouched(db_session):
    """Проверка стоит РАНЬШЕ уборки: просроченное намерение после отказа остаётся `pending`."""
    user = await _user(db_session)
    await _intent(db_session, user, age_hours=30)

    with _sdk() as create_mock:
        with pytest.raises(ImplausiblePriceError):
            await create_payment(
                db_session,
                user_id=user.id,
                price="0.05",
                kind=KIND_SUBSCRIPTION,
                plan=None,
                package_name=None,
                messages_count=None,
                switch_authorized=None,
            )

    assert create_mock.call_count == 0
    # `_rows` сама выбрасывает объекты из сессии: чтение идёт из базы, не из карты.
    rows = await _rows(db_session, user)
    assert len(rows) == 1, f"отказ завёл или стёр строки: {len(rows)}"
    assert rows[0].status == STATUS_PENDING, "уборка прошла раньше проверки цены"


@pytest.mark.asyncio
async def test_the_refusal_is_its_own_type_and_names_the_admin(
    authed_client: AsyncClient, test_settings: Settings
):
    """Отказ — не подкласс отказа ЮKassa, а страница называет администратора."""
    assert issubclass(ImplausiblePriceError, PaymentCreationError) is False

    response, _, _ = await _subscribe_at(authed_client, test_settings, "0.05")
    page = await authed_client.get(response.headers["location"])

    assert MSG_DISABLED in page.text


@pytest.mark.asyncio
async def test_the_refusal_message_carries_neither_the_price_nor_the_floor(db_session):
    """Текст отказа ФИКСИРОВАН: один для любой цены, без цены и без порога (T-22-04).

    Цена и порог принадлежат журналу; подставь их в сообщение — и текст, упади он
    однажды на экран, раскроет настройку человеку по ту сторону формы.
    """
    user = await _user(db_session)
    messages = {}
    for price in ("0.05", "99.99", "abc"):
        with _sdk() as create_mock:
            with pytest.raises(ImplausiblePriceError) as refused:
                await create_payment(
                    db_session,
                    user_id=user.id,
                    price=price,
                    kind=KIND_SUBSCRIPTION,
                    plan=None,
                    package_name=None,
                    messages_count=None,
                    switch_authorized=None,
                )
        assert create_mock.call_count == 0
        messages[price] = str(refused.value)

    assert len(set(messages.values())) == 1, f"текст отказа зависит от цены: {messages}"
    for price, message in messages.items():
        assert price not in message, f"цена {price!r} подставлена в текст отказа"
        assert "100" not in message, "порог подставлен в текст отказа"


@pytest.mark.parametrize(
    "price", [None, 3000, 3000.0, Decimal("3000.00"), b"3000.00", ["3000.00"]]
)
def test_a_non_string_price_is_refused_before_parsing(price):
    """Нестроковое значение — `False` даже при здоровой величине, и без исключения.

    Контроль: та же величина строкой проходит — отказ даёт тип, а не число.
    """
    assert subscription_price_is_plausible("3000.00") is True
    assert subscription_price_is_plausible(price) is False
