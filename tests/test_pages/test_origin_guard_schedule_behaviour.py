"""ORIG-02 (WR-06 Фазы 10): межсайтовая форма не меняет расписание от имени человека.

Три изменяющих POST `app/pages/schedules.py` — создание (`/schedules/new`),
правка (`/schedules/{id}/edit`) и тумблер (`/schedules/{id}/toggle`) — несут
сверку источника так же, как уже защищённое удаление. Форма отказа — голый 403
без тела по решению владельца D-01 Фазы 21 (`21-CONTEXT.md`).

⚠️ ЗАГОЛОВКИ ИСТОЧНИКА ВЫСТАВЛЕНЫ ЯВНО, И ЭТО НЕ УКРАШЕНИЕ. Тест-клиент
`httpx` не шлёт ни `Origin`, ни `Sec-Fetch-Site`, а `is_same_origin` пропускает
запрос без обоих (объявленная граница D-01): тест без явных заголовков прошёл бы
и на дереве без единой строки сверки — это Pitfall 1 разведки Фазы 21.

⚠️ ИСХОД СВОЕГО ИСТОЧНИКА УТВЕРЖДАЕТСЯ СТРОКОЙ БАЗЫ, А НЕ КОДОМ ПЕРЕХОДА. Число
утверждений с кодом 302 в этом дереве объявлено (`PAIRED_302_ASSERTIONS_DECLARED`
в `test_htmx_post_pairs.py`), и лишнее сравнение с ним двигает число чужого
гейта. Здесь же важнее всё равно другое — что случилось с расписанием.
"""

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.schedule import Schedule
from app.models.user import User
from tests.test_pages.test_schedule_ownership import (
    FORM_HEADERS,
    _seed_account,
    _seed_ad,
    _seed_schedule,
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


@pytest_asyncio.fixture
async def owner(db_session: AsyncSession) -> User:
    """Пользователь, под которым ходит `authed_client`."""
    result = await db_session.execute(
        select(User).where(User.email == "testuser@test.com")
    )
    return result.scalar_one()


async def _row(db_session: AsyncSession, schedule_id: int) -> tuple:
    """Поля расписания, которые отказ обязан оставить на месте."""
    db_session.expire_all()
    schedule = (
        await db_session.execute(select(Schedule).where(Schedule.id == schedule_id))
    ).scalar_one()
    return (
        schedule.ad_id,
        schedule.account_id,
        schedule.days_of_week,
        schedule.times_of_day,
        schedule.timezone,
        schedule.is_active,
        schedule.next_run_at,
    )


@pytest.mark.asyncio
async def test_tracer_a_cross_site_toggle_is_refused_and_the_schedule_stays(
    authed_client: AsyncClient, db_session: AsyncSession, owner: User
):
    """Сквозной срез ORIG-02: чужой тумблер получает голый 403, строка не меняется."""
    ad_id = await _seed_ad(db_session, owner.id, "Реклама")
    account_id = await _seed_account(db_session, owner.id)
    schedule_id = await _seed_schedule(db_session, ad_id, account_id)
    before = await _row(db_session, schedule_id)
    assert before[5] is True, "посев: расписание обязано быть активным"

    refused = await authed_client.post(
        f"/schedules/{schedule_id}/toggle",
        headers={**FORM_HEADERS, "Sec-Fetch-Site": "cross-site"},
        follow_redirects=False,
    )

    assert refused.status_code == 403, (
        "межсайтовый тумблер переключил расписание: "
        f"код {refused.status_code} вместо 403"
    )
    assert refused.text == ""
    assert await _row(db_session, schedule_id) == before

    own = await authed_client.post(
        f"/schedules/{schedule_id}/toggle",
        headers={**FORM_HEADERS, "Sec-Fetch-Site": "same-origin"},
        follow_redirects=False,
    )

    assert own.status_code != 403
    assert (await _row(db_session, schedule_id))[5] is False
