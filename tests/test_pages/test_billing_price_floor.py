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

from unittest.mock import patch

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from tests.test_pages.test_billing_payment_errors import (
    CONFIRMATION_URL,
    SAME_ORIGIN,
    _current_user,
    _payments_count,
    _yoo_payment,
    _yoo_settings,
)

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
