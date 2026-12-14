"""ПАРЫ ТРАНСПОРТОВ ПЕРЕВЕДЁННЫХ POST-ОБРАБОТЧИКОВ СТРАНИЧНОГО СЛОЯ (GATE-02, D-14).

ПОЧЕМУ ОДИН МОДУЛЬ. Критерий 4 роадмапа Фазы 11 требует пар «без htmx / с htmx»
на каждом переведённом обработчике — и прямо запрещает размножать их в «320
функций» (D-14). Функция-двойник на каждое утверждение 302 молчала бы о
следующем переведённом обработчике: своей функции у него ещё нет, и уронить
нечего. Параметризованный реестр плюс ЗАМЫКАНИЕ над множеством переведённых
превращают это молчание в красное: обработчик, пошедший через `respond()`, но не
получивший ни одного случая, называется поимённо.

ПРОЧТЕНИЕ КРИТЕРИЯ 4 (D-14). Вторая половина пары утверждает «путь htmx не
получает ни полного документа, ни перенаправления»:

| Ветка | Ответ на транспорте htmx |
|---|---|
| `FRAGMENT` — действие оставляет экран | 200, фрагмент несёт свою метку, `<!DOCTYPE` нет |
| `LOCATION` — действие уводит с экрана | 204, `HX-Location` посимвольно равен адресу 302, тела нет |
| `EXTERNAL` — переход на чужой сайт | 204, `HX-Redirect`, тела нет (первый случай — план 11-15) |
| `FULL_LOAD` — полная перезагрузка на свой адрес | 204, `HX-Redirect` посимвольно равен адресу 302, тела нет (первый случай — вход, план 14-01) |
| `SCREEN` — смена экрана шага | 200, `<!DOCTYPE` нет, метка есть, первый узел — `<title>`; без htmx — 200 и страница с меткой вместо 302 (первые случаи — регистрация, план 14-02) |

Буквальное «с заголовком → 200 для всех» отвергнуто: оно противоречит
отгруженной ветке перехода Фазы 8.

⚠️ СУЩЕСТВУЮЩИЕ УТВЕРЖДЕНИЯ 302 СУИТЫ НЕ ТРОГАЮТСЯ. Они остаются в своих файлах
и продолжают стеречь путь деградации; этот модуль добавляет к ним ВТОРУЮ
половину, а не переписывает первую. Обход, сличающий каждое такое утверждение с
парой, стоит в конце модуля (план 11-20): утверждение 302 о переведённом
обработчике без пары краснит правило с файлом и строкой, а число таких
утверждений объявлено `PAIRED_302_ASSERTIONS_DECLARED` и поставлено прогоном.

ВСЕЛЕННАЯ ОБХОДА (D-14). Утверждения `status_code == 302` на POST-запросах к
POST-обработчикам `app/pages/`, идущим через `respond()`. Редиректы GET-страниц
(вход, гейт доступа) вне её; обработчики, ещё стоящие в `NOT_YET_CONVERTED`, вне
её и ВОЙДУТ В СЧЁТ АВТОМАТИЧЕСКИ, когда Фазы 13–14 снимут их из перечня: правило
числа покраснеет — это движение, а не регрессия.

⚠️ ОБЕ ПОЛОВИНЫ НА СВЕЖЕМ СОСТОЯНИИ. Правка меняет строку; вторая половина,
пришедшая на уже изменённое состояние, проверяла бы не тот исход, который
названа проверять. Поэтому `arrange` зовётся дважды.

⚠️ ФИКСТУРА `htmx_client` ЗДЕСЬ НЕ ЗАПРАШИВАЕТСЯ — по основанию, записанному в
шапке `test_confirm_delete_transport.py`: она метит ОБЩИЙ объект клиента, и
половина деградации молча стала бы второй половиной htmx. Признак ставится на
один запрос из двух, а `follow_redirects=True` на половине htmx — часть
предмета: 302 пришёл бы ей кодом 200 и телом чужого документа.

⚠️ ЗАМЫКАНИЕ ПОКРЫВАЕТ ДВА РЕЕСТРА. Маршруты за панелью подтверждения уже имеют
пары в `CONFIRMED_DELETE_ROUTES` (Фаза 10) — дублировать их здесь значило бы
завести второй источник одного утверждения. Покрытыми считаются ключи ЭТОГО
реестра и ключи того.
"""
import ast
import contextlib
import io
import re
import tokenize
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Awaitable, Callable
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.routing import APIRoute
from httpx import AsyncClient
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.main import create_app
from app.models.ad import Ad
from app.models.email_verification import EmailVerificationCode
from app.models.messenger_account import MessengerAccount
from app.models.payment import Payment
from app.models.schedule import Schedule
from app.models.subscription import Subscription
from app.models.user import User
from app.services.auth_service import create_verification_token, hash_password
from app.pages import notices
from app.pages.identifiers import ID_MAX
from tests.test_pages.test_account_groups import (
    _seed_account as _seed_groups_account,
    _seed_group as _seed_account_group,
)
from tests.test_pages.test_confirm_delete_transport import (
    CONFIRMED_DELETE_ROUTES,
    DOCUMENT_MARK,
    HTMX_HEADERS,
    USER_EMAIL,
    _Arranged,
    _current_user,
    _foreign_user,
    _identify,
    _seed_victim,
    _user_of,
)
from tests.test_pages.test_editor_schedules import (
    _seed_account as _seed_editor_account,
    _seed_ad as _seed_editor_ad,
    _seed_group as _seed_editor_group,
    _seed_schedule,
)
from tests.test_pages.test_history_retry import _retry_env
from tests.test_pages.test_htmx_gates import (
    NOT_YET_CONVERTED,
    PROJECT_ROOT,
    _converted,
    _pages_sources,
    _post_handlers,
)

# Ожидаемая форма ответа на транспорте htmx.
FRAGMENT = "ожидается 200 и фрагмент"
LOCATION = "ожидается 204 и заголовок перехода"
EXTERNAL = "ожидается 204 и заголовок внешнего перехода"
# Фаза 14, план 14-01 (D-10): успех, меняющий личность или шелл, уходит полной
# загрузкой на СВОЙ адрес — 204 и заголовок полной перезагрузки, а не частичного
# перехода.
FULL_LOAD = "ожидается 204 и заголовок полной перезагрузки"
# Фаза 14, план 14-02 (D-03, RESEARCH Находка 1): смена ЭКРАНА шага, у которой
# адреса нет — подписанный токен шага едет скрытым полем. Путь деградации здесь
# не 302, а 200 и страница следующего экрана; путь htmx — 200 и фрагмент с
# `<title>` верхним узлом.
SCREEN = "ожидается 200 и экран шага на обоих транспортах"

# Личность случая, который приходит БЕЗ сессии (Фаза 14, план 14-01): форма входа
# открыта анониму, и вход под чужой учёткой до запроса проверял бы не тот путь.
ANONYMOUS = "anonymous"


@dataclass(frozen=True)
class _PairCase:
    """ОДИН случай пары: обработчик × исход × ожидаемая форма ответа htmx.

    `landing` и `fragment_mark` — строки формата над `_Arranged.landing_args`:
    идентификаторы появляются только после посева, а посев у каждой половины
    свой.

    ⚠️ `resolve_after` СУЩЕСТВУЕТ ДЛЯ СОЗДАЮЩИХ ДЕЙСТВИЙ, И ЭТО НЕ УДОБСТВО
    (Фаза 11, план 11-05). У правки и тумблера идентификатор строки известен
    ПОСЕВОМ, то есть до запроса. У СОЗДАНИЯ его не существует до запроса вовсе:
    строку заводит сам запрос, и адрес приземления называет её идентификатор.
    Предсказывать его сложением единицы к посеянному значило бы утверждать
    поведение автоинкремента драйвера вместо поведения обработчика — правило
    краснело бы на смене драйвера и зеленело бы на неверном адресе, совпавшем с
    предсказанием. Поэтому подстановки адреса ДОБИРАЮТСЯ ИЗ БАЗЫ ПОСЛЕ запроса,
    и обе половины добирают их независимо, каждая на своём состоянии.
    """

    key: str
    name: str
    identity: str
    arrange: Callable[..., Awaitable[_Arranged]]
    landing: str
    transport: str
    fragment_mark: str | None = None
    resolve_after: Callable[[AsyncSession, _Arranged], Awaitable[dict]] | None = None
    # ⚠️ Фаза 14, план 14-01 (D-10, Landmine CONTEXT): случай, чей успех ставит
    # cookie сессии, утверждает её на ОБЕИХ половинах — заголовок перехода без
    # cookie означал бы, что вход молча не состоялся.
    sets_session_cookie: bool = False

    @property
    def handler(self) -> str:
        return self.key.split("::", 1)[1]


# =============================================================================
# Посев: правка расписания в редакторе объявления
# =============================================================================

SCHEDULES_UPDATE = "app/pages/schedules.py::schedules_update"
MISSING_SCHEDULE_ID = 987654
# Первая величина вне колонки идентификатора — 2147483648 (Фаза 11, план 11-02).
OUT_OF_COLUMN_SCHEDULE_ID = ID_MAX + 1


async def _seed_editor_schedule(db: AsyncSession, user_id: int):
    ad = await _seed_editor_ad(db, user_id)
    account = await _seed_editor_account(db, user_id)
    schedule = await _seed_schedule(db, ad.id, account.id)
    return ad, account, schedule


def _edit_body(ad_id: int, account_id: int, *, to_editor: bool = True) -> dict:
    body = {
        "ad_id": str(ad_id),
        "account_id": str(account_id),
        "days_of_week": "1",
        "times_of_day": "18:30",
        "timezone": "UTC",
    }
    if to_editor:
        body["return_to"] = "editor"
    return body


async def _arrange_edit_success(client, db, settings, identity) -> _Arranged:
    user = await _current_user(db, identity, settings)
    ad, account, schedule = await _seed_editor_schedule(db, user.id)
    return _Arranged(
        url=f"/schedules/{schedule.id}/edit",
        data=_edit_body(ad.id, account.id),
        landing_args={"ad_id": ad.id, "schedule_id": schedule.id},
    )


async def _arrange_edit_missing_schedule(client, db, settings, identity) -> _Arranged:
    user = await _current_user(db, identity, settings)
    # Объявление СВОЁ, расписания с таким идентификатором нет вовсе.
    ad = await _seed_editor_ad(db, user.id)
    account = await _seed_editor_account(db, user.id)
    return _Arranged(
        url=f"/schedules/{MISSING_SCHEDULE_ID}/edit",
        data=_edit_body(ad.id, account.id),
        landing_args={"ad_id": ad.id},
    )


async def _arrange_edit_out_of_column_schedule(
    client, db, settings, identity
) -> _Arranged:
    user = await _current_user(db, identity, settings)
    # Объявление СВОЁ, идентификатор расписания лежит ВНЕ колонки (Фаза 11,
    # план 11-02, D-07): величина идёт той же веткой, что и отсутствующее
    # расписание, — посимвольно тем же адресом приземления.
    ad = await _seed_editor_ad(db, user.id)
    account = await _seed_editor_account(db, user.id)
    return _Arranged(
        url=f"/schedules/{OUT_OF_COLUMN_SCHEDULE_ID}/edit",
        data=_edit_body(ad.id, account.id),
        landing_args={"ad_id": ad.id},
    )


async def _arrange_edit_foreign_ad(client, db, settings, identity) -> _Arranged:
    user = await _current_user(db, identity, settings)
    _, account, schedule = await _seed_editor_schedule(db, user.id)
    # Расписание своё, а объявление в теле формы — чужое: вердикт владения
    # отказывает по объявлению.
    stranger = await _foreign_user(db)
    foreign_ad = await _seed_editor_ad(db, stranger.id, title="Чужое объявление")
    return _Arranged(
        url=f"/schedules/{schedule.id}/edit",
        data=_edit_body(foreign_ad.id, account.id),
    )


async def _arrange_edit_account_gone(client, db, settings, identity) -> _Arranged:
    user = await _current_user(db, identity, settings)
    ad, _, schedule = await _seed_editor_schedule(db, user.id)
    # Объявление своё, аккаунт в теле формы — чужой: вердикт владения отказывает
    # по аккаунту, и человека можно вернуть в его редактор с объяснением.
    stranger = await _foreign_user(db)
    foreign_account = await _seed_editor_account(db, stranger.id)
    return _Arranged(
        url=f"/schedules/{schedule.id}/edit",
        data=_edit_body(ad.id, foreign_account.id),
        landing_args={"ad_id": ad.id},
    )


async def _arrange_edit_without_marker(client, db, settings, identity) -> _Arranged:
    user = await _current_user(db, identity, settings)
    ad, account, schedule = await _seed_editor_schedule(db, user.id)
    return _Arranged(
        url=f"/schedules/{schedule.id}/edit",
        data=_edit_body(ad.id, account.id, to_editor=False),
    )


# =============================================================================
# Посев: тумблер расписания (Фаза 11, план 11-03)
# =============================================================================

SCHEDULES_TOGGLE = "app/pages/schedules.py::schedules_toggle"


async def _arrange_toggle_editor_success(client, db, settings, identity) -> _Arranged:
    user = await _current_user(db, identity, settings)
    ad, _, schedule = await _seed_editor_schedule(db, user.id)
    return _Arranged(
        url=f"/schedules/{schedule.id}/toggle",
        data={"return_to": "editor"},
        landing_args={"ad_id": ad.id, "schedule_id": schedule.id},
    )


async def _arrange_toggle_out_of_domain(client, db, settings, identity) -> _Arranged:
    user = await _current_user(db, identity, settings)
    ad = await _seed_editor_ad(db, user.id)
    account = await _seed_editor_account(db, user.id)
    group = await _seed_editor_group(db, user.id, account.id)
    # По составу полное, по значениям неисполнимое: день `9` не день недели
    # (CR-01). Возобновление отказывает кодом реестра.
    schedule = await _seed_schedule(
        db,
        ad.id,
        account.id,
        group_ids=[group.id],
        days=[9],
        times=["10:00"],
        is_active=False,
    )
    return _Arranged(
        url=f"/schedules/{schedule.id}/toggle",
        data={"return_to": "editor"},
        landing_args={"ad_id": ad.id},
    )


async def _arrange_toggle_missing(client, db, settings, identity) -> _Arranged:
    return _Arranged(
        url=f"/schedules/{MISSING_SCHEDULE_ID}/toggle",
        data={"return_to": "editor"},
    )


async def _arrange_toggle_from_list(client, db, settings, identity) -> _Arranged:
    user = await _current_user(db, identity, settings)
    _, _, schedule = await _seed_editor_schedule(db, user.id)
    # Строка сводного списка признака возврата не шлёт. Идентификатор уезжает в
    # `landing_args` затем, что метку фрагмента (строку своего экрана) можно
    # назвать только после посева.
    return _Arranged(
        url=f"/schedules/{schedule.id}/toggle",
        data={},
        landing_args={"schedule_id": schedule.id},
    )


# =============================================================================
# Посев: создание расписания в редакторе объявления (Фаза 11, план 11-05)
# =============================================================================

SCHEDULES_CREATE = "app/pages/schedules.py::schedules_create"


def _create_body(ad_id: int, account_id: int, *, to_editor: bool = True) -> dict:
    body = {"ad_id": str(ad_id), "account_id": str(account_id)}
    if to_editor:
        body["return_to"] = "editor"
    return body


async def _created_schedule_of_the_ad(db: AsyncSession, arranged: _Arranged) -> dict:
    """Идентификатор строки, заведённой ЭТОЙ половиной пары.

    Выборка скоуплена объявлением ИЗ ТЕЛА ФОРМЫ и берёт последнюю строку по
    возрастанию идентификатора — то есть ровно ту, которую создал запрос этой
    половины. Соседняя половина сеет СВОЁ объявление, поэтому две половины друг
    друга не видят и порядок их исполнения на результат не влияет.
    """
    ad_id = int(arranged.data["ad_id"])
    row = (
        await db.execute(
            select(Schedule)
            .where(Schedule.ad_id == ad_id)
            .order_by(Schedule.id.desc())
            .limit(1)
        )
    ).scalars().first()
    return {"schedule_id": row.id} if row is not None else {}


async def _arrange_create_into_a_list(client, db, settings, identity) -> _Arranged:
    user = await _current_user(db, identity, settings)
    # Список НЕ пуст: контейнер на экране есть, и новой карточке есть куда
    # приземлиться (D-05).
    ad, account, _ = await _seed_editor_schedule(db, user.id)
    return _Arranged(
        url="/schedules/new",
        data=_create_body(ad.id, account.id),
        landing_args={"ad_id": ad.id},
    )


async def _arrange_create_the_first_one(client, db, settings, identity) -> _Arranged:
    user = await _current_user(db, identity, settings)
    # Расписаний нет: контейнера в документе нет вовсе, и ответ уходит переходом.
    ad = await _seed_editor_ad(db, user.id)
    account = await _seed_editor_account(db, user.id)
    return _Arranged(
        url="/schedules/new",
        data=_create_body(ad.id, account.id),
        landing_args={"ad_id": ad.id},
    )


async def _arrange_create_on_a_foreign_ad(client, db, settings, identity) -> _Arranged:
    await _current_user(db, identity, settings)
    stranger = await _foreign_user(db)
    foreign_ad = await _seed_editor_ad(db, stranger.id, title="Чужое объявление")
    foreign_account = await _seed_editor_account(db, stranger.id)
    return _Arranged(
        url="/schedules/new",
        data=_create_body(foreign_ad.id, foreign_account.id),
    )


async def _arrange_create_with_account_gone(client, db, settings, identity) -> _Arranged:
    user = await _current_user(db, identity, settings)
    ad = await _seed_editor_ad(db, user.id)
    # Объявление своё, аккаунт в теле формы — чужой: вердикт владения отказывает
    # по аккаунту, и человека возвращают в ЕГО редактор с объяснением.
    stranger = await _foreign_user(db)
    foreign_account = await _seed_editor_account(db, stranger.id)
    return _Arranged(
        url="/schedules/new",
        data=_create_body(ad.id, foreign_account.id),
        landing_args={"ad_id": ad.id},
    )


# =============================================================================
# Посев: черновик объявления и его правка (Фаза 11, план 11-06)
# =============================================================================

ADS_CREATE = "app/pages/ads.py::ads_create"
ADS_UPDATE = "app/pages/ads.py::ads_update"

# Идентификатор, которого в базе нет. Величина ГОДНАЯ — она лежит в диапазоне
# колонки, и ветка, которой она уходит, есть «записи нет / запись чужая», а не
# отказ по величине: различать эти два случая ответом запрещено (T-02-21).
MISSING_AD_ID = 876543


def _editor_body(title: str = "Заголовок из пары") -> dict:
    """Тело формы редактора: только поля содержания.

    Кнопки «Сохранить» здесь нет намеренно — именованная кнопка отправки
    ПУБЛИКУЕТ объявление и уводит человека в список, то есть меняет и адрес
    приземления, и класс действия. Предмет этих случаев — автосохранение,
    оставляющее человека в редакторе.
    """
    return {"title": title, "text": "Текст объявления из пары транспортов"}


async def _newest_ad_of_the_owner(db: AsyncSession, arranged: _Arranged) -> dict:
    """Идентификатор объявления, заведённого ЭТОЙ половиной пары.

    Основание то же, что у `_created_schedule_of_the_ad` выше: строки,
    создаваемой запросом, до запроса не существует, и предсказывать её
    идентификатор сложением единицы значило бы утверждать поведение
    автоинкремента драйвера. Выборка скоуплена ВЛАДЕЛЬЦЕМ (личность пары —
    `user`) и берёт последнюю строку по возрастанию идентификатора: половины
    исполняются последовательно, и каждая добирает подстановки сразу после
    своего запроса.
    """
    owner = await _user_of(db, USER_EMAIL)
    row = (
        await db.execute(
            select(Ad)
            .where(Ad.user_id == owner.id)
            .order_by(Ad.id.desc())
            .limit(1)
        )
    ).scalars().first()
    return {"ad_id": row.id} if row is not None else {}


async def _arrange_ad_create(client, db, settings, identity) -> _Arranged:
    # Записи нет: черновик заводит САМ запрос (D-03), поэтому подстановки адреса
    # добираются после него.
    await _current_user(db, identity, settings)
    return _Arranged(url="/ads/new", data=_editor_body())


async def _arrange_ad_update_own(client, db, settings, identity) -> _Arranged:
    user = await _current_user(db, identity, settings)
    ad = await _seed_editor_ad(db, user.id)
    return _Arranged(
        url=f"/ads/{ad.id}/edit",
        data=_editor_body("Правка своего объявления"),
        landing_args={"ad_id": ad.id},
    )


async def _arrange_ad_update_missing(client, db, settings, identity) -> _Arranged:
    await _current_user(db, identity, settings)
    return _Arranged(url=f"/ads/{MISSING_AD_ID}/edit", data=_editor_body())


async def _arrange_ad_update_out_of_column(client, db, settings, identity) -> _Arranged:
    await _current_user(db, identity, settings)
    # Идентификатор объявления ВНЕ колонки (Фаза 11, план 11-06, D-07): величина
    # идёт той же веткой, что и отсутствующее объявление, — посимвольно тем же
    # адресом приземления. Неразличимость и есть предмет случая.
    return _Arranged(url=f"/ads/{ID_MAX + 1}/edit", data=_editor_body())


# =============================================================================
# Посев: тумблер группы аккаунта (Фаза 9)
# =============================================================================


async def _arrange_group_toggle(client, db, settings, identity) -> _Arranged:
    user = await _current_user(db, identity, settings)
    account = await _seed_groups_account(db, "wa", user_id=user.id)
    group = await _seed_account_group(db, account, "Группа пары", user_id=user.id)
    return _Arranged(
        url=f"/accounts/{account.id}/groups/{group.id}/toggle",
        data={"is_active": "on"},
        landing_args={"account_id": account.id, "group_id": group.id},
    )


# Фаза 11, план 11-19 (D-07). Величина вне колонки на входах групп аккаунта и
# повтора отправки идёт веткой «нет» своего обработчика: у тумблера и удаления
# это ветка «тройной `WHERE` не нашёл строки» с адресом из `account_id` пути,
# у повтора — «записи нет». Неотличимость от отсутствующей и чужой строки
# утверждена целиком (статус, заголовок, тело) в
# `tests/test_pages/test_account_groups.py` и `tests/test_pages/test_history_retry.py`.
OUT_OF_COLUMN_ID = ID_MAX + 1
ACCOUNT_GROUPS_DELETE = "app/pages/account_groups.py::account_groups_delete"
HISTORY_RETRY = "app/pages/history.py::history_retry"


async def _arrange_group_toggle_group_out_of_column(
    client, db, settings, identity
) -> _Arranged:
    user = await _current_user(db, identity, settings)
    account = await _seed_groups_account(db, "wa", user_id=user.id)
    return _Arranged(
        url=f"/accounts/{account.id}/groups/{OUT_OF_COLUMN_ID}/toggle",
        data={"is_active": "on"},
        landing_args={"account_id": account.id},
    )


async def _arrange_group_toggle_account_out_of_column(
    client, db, settings, identity
) -> _Arranged:
    user = await _current_user(db, identity, settings)
    account = await _seed_groups_account(db, "wa", user_id=user.id)
    group = await _seed_account_group(db, account, "Группа пары", user_id=user.id)
    return _Arranged(
        url=f"/accounts/{OUT_OF_COLUMN_ID}/groups/{group.id}/toggle",
        data={"is_active": "on"},
    )


async def _arrange_group_delete_group_out_of_column(
    client, db, settings, identity
) -> _Arranged:
    """Живая группа остаётся в выдаче — ветка фрагмента, как у несуществующей."""
    user = await _current_user(db, identity, settings)
    account = await _seed_groups_account(db, "wa", user_id=user.id)
    await _seed_account_group(db, account, "Живая", user_id=user.id)
    return _Arranged(
        url=f"/accounts/{account.id}/groups/{OUT_OF_COLUMN_ID}/delete",
        data={"search": ""},
        landing_args={"account_id": account.id},
    )


async def _arrange_group_delete_account_out_of_column(
    client, db, settings, identity
) -> _Arranged:
    user = await _current_user(db, identity, settings)
    account = await _seed_groups_account(db, "wa", user_id=user.id)
    group = await _seed_account_group(db, account, "Живая", user_id=user.id)
    return _Arranged(
        url=f"/accounts/{OUT_OF_COLUMN_ID}/groups/{group.id}/delete",
        data={"search": ""},
    )


async def _arrange_retry_out_of_column(client, db, settings, identity) -> _Arranged:
    return _Arranged(
        url=f"/history/{OUT_OF_COLUMN_ID}/retry",
        context=lambda: _retry_env(allowed=True),
    )


# =============================================================================
# Посев: ручная правка номера аккаунта (Фаза 18, план 18-02)
# =============================================================================

PHONE_SAVE = "app/pages/account_groups.py::account_phone_save"
MISSING_PHONE_ACCOUNT_ID = 987654


async def _arrange_phone_save(client, db, settings, identity) -> _Arranged:
    """Годный ввод для СВОЕГО аккаунта — форма самодостаточна, посев один аккаунт."""
    user = await _current_user(db, identity, settings)
    account = await _seed_groups_account(db, "wa", user_id=user.id)
    return _Arranged(
        url=f"/accounts/{account.id}/phone",
        data={"phone": "8 999 123 45 67"},
        landing_args={"account_id": account.id},
    )


async def _arrange_phone_missing_account(client, db, settings, identity) -> _Arranged:
    """Аккаунта с таким идентификатором нет — ответ неотличим от чужого и от вне колонки."""
    await _current_user(db, identity, settings)
    return _Arranged(
        url=f"/accounts/{MISSING_PHONE_ACCOUNT_ID}/phone",
        data={"phone": "8 999 123 45 67"},
    )


# =============================================================================
# Посев: сохранение часового пояса в профиле (Фаза 11, план 11-09)
# =============================================================================

PROFILE_POST = "app/pages/profile.py::profile_post"


async def _arrange_profile_save(client, db, settings, identity) -> _Arranged:
    """Годный пояс СВОЕГО пользователя — сеять нечего, форма самодостаточна.

    Пользователь уже заведён входом (`_identify`); обращение к нему здесь стоит
    затем, чтобы расстановка падала вслух, если вход не состоялся, а не
    превращалась молча в запрос без сессии — то есть во ВТОРОЙ случай ниже.
    """
    await _current_user(db, identity, settings)
    return _Arranged(url="/profile", data={"timezone": "Europe/Moscow"})


async def _arrange_profile_without_session(client, db, settings, identity) -> _Arranged:
    """ТОТ ЖЕ запрос БЕЗ сессии — cookie снимается РАССТАНОВКОЙ, а не личностью.

    ⚠️ АНОНИМНОЙ ЛИЧНОСТИ СРЕДИ ЛИЧНОСТЕЙ ОБХОДА НЕТ: обе ветви `_identify`
    подписывают клиента. Ветка «нет сессии» получается снятием cookie ЗДЕСЬ, а
    не третьей личностью в общем помощнике: помощник ввозится из
    `test_confirm_delete_transport.py` и обслуживает восемь маршрутов
    подтверждения, и новая ветвь в нём меняла бы условия ЧУЖОГО обхода ради
    одного случая этого реестра.

    ⚠️ СНЯТИЕ ДЕЙСТВУЕТ НА ОБЕ ПОЛОВИНЫ ПАРЫ, И ЭТО СВОЙСТВО ОБХОДА, А НЕ
    ВЕЗЕНИЕ: расстановка зовётся ПЕРЕД КАЖДОЙ половиной (см. обход ниже),
    поэтому cookie снимается и перед запросом деградации, и перед запросом слоя
    письма.
    """
    client.cookies.clear()
    return _Arranged(url="/profile", data={"timezone": "Europe/Moscow"})


# =============================================================================
# Посев: блокировка пользователя из его карточки (Фаза 11, план 11-12)
# =============================================================================

ADMIN_TOGGLE_BLOCK = "app/pages/admin.py::admin_toggle_block"
MISSING_USER_ID = 987654
# Первая величина вне колонки идентификатора — 2147483648 (D-07).
OUT_OF_COLUMN_USER_ID = ID_MAX + 1


async def _arrange_block_toggle(client, db, settings, identity) -> _Arranged:
    """СВОЯ строка у каждой половины: вторая половина не должна снимать блокировку,
    поставленную первой, — иначе обе половины проверяли бы разные исходы."""
    target = await _seed_victim(db)
    return _Arranged(
        url=f"/admin/users/{target.id}/block", landing_args={"user_id": target.id}
    )


async def _arrange_block_missing(client, db, settings, identity) -> _Arranged:
    return _Arranged(url=f"/admin/users/{MISSING_USER_ID}/block")


async def _arrange_block_out_of_column(client, db, settings, identity) -> _Arranged:
    return _Arranged(url=f"/admin/users/{OUT_OF_COLUMN_USER_ID}/block")


async def _arrange_block_self(client, db, settings, identity) -> _Arranged:
    admin = await _current_user(db, identity, settings)
    return _Arranged(
        url=f"/admin/users/{admin.id}/block", landing_args={"user_id": admin.id}
    )


# =============================================================================
# Посев: бесплатный доступ из карточки пользователя (Фаза 11, план 11-13)
# =============================================================================

ADMIN_TOGGLE_FREE_ACCESS = "app/pages/admin.py::admin_toggle_free_access"


async def _arrange_free_access_toggle(client, db, settings, identity) -> _Arranged:
    """СВОЙ пользователь со СВОЕЙ активной строкой подписки у каждой половины.

    ⚠️ СТРОКА ПОДПИСКИ ЗАВОДИТСЯ ЗДЕСЬ ЯВНО: `_seed_victim` её не заводит, а
    без строки тумблер уходит веткой «строки подписки нет» — переходом, и успех
    фрагментом не проверялся бы вовсе.
    """
    target = await _seed_victim(db)
    db.add(
        Subscription(
            user_id=target.id,
            expires_at=datetime.now(timezone.utc) + timedelta(days=30),
            is_active=True,
            has_free_access=False,
        )
    )
    await db.commit()
    return _Arranged(
        url=f"/admin/users/{target.id}/unlimited", landing_args={"user_id": target.id}
    )


async def _arrange_free_access_without_subscription(
    client, db, settings, identity
) -> _Arranged:
    target = await _seed_victim(db)
    return _Arranged(
        url=f"/admin/users/{target.id}/unlimited", landing_args={"user_id": target.id}
    )


async def _arrange_free_access_missing(client, db, settings, identity) -> _Arranged:
    return _Arranged(url=f"/admin/users/{MISSING_USER_ID}/unlimited")


# =============================================================================
# Посев: оформление доступа с уходом на страницу ЮKassa (Фаза 11, план 11-15)
# =============================================================================

SUBSCRIBE_TO_PLAN = "app/pages/billing.py::subscribe_to_plan"

# Адрес подтверждения на ДОКУМЕНТИРОВАННОМ хосте (Находка C RESEARCH Фазы 11):
# все официальные примеры `confirmation_url` — на `yoomoney.ru`. Прежние фикстуры
# суиты на `yookassa.ru` путь htmx отвергнет, а путь 302 — нет; пары стоят на
# документированном хосте, чтобы обе половины утверждали ОДИН адрес.
YOOMONEY_CONFIRMATION_URL = "https://yoomoney.ru/checkout/payments/v2/contract?orderId=2c85a"


def _yookassa_network(*, failing: bool = False):
    """Фабрика подмены СЕТИ ЮKassa — единственной подменённой части пути.

    ⚠️ СЕРВИС СОЗДАНИЯ ПЛАТЕЖА НЕ ПОДМЕНЯЕТСЯ, И ЭТО ПРЕДМЕТ, А НЕ ВКУС. Потолок
    незакрытых намерений (PAY-01) живёт ВНУТРИ создания платежа; пара, подменившая
    сервис, проверяла бы транспорт мимо денежного ограничения, которое перевод
    обязан не ослабить.
    """

    @contextlib.contextmanager
    def _context():
        settings = MagicMock()
        settings.yookassa_shop_id = "shop123"
        settings.yookassa_secret_key = "secret"
        settings.yookassa_return_url = "http://test/billing"
        settings.app_name = "Broadcaster"
        payment = MagicMock()
        payment.id = "yoo_pair"
        payment.confirmation = MagicMock()
        payment.confirmation.confirmation_url = YOOMONEY_CONFIRMATION_URL
        sdk = (
            patch(
                "app.services.payment_service.YooPayment.create",
                side_effect=RuntimeError("сеть ЮKassa недоступна"),
            )
            if failing
            else patch(
                "app.services.payment_service.YooPayment.create", return_value=payment
            )
        )
        with patch(
            "app.services.payment_service.get_settings", return_value=settings
        ), sdk:
            yield

    return _context


async def _without_payments(db: AsyncSession, identity: str, settings) -> None:
    """Снять платежи СВОЕГО пользователя перед половиной пары.

    Первая половина успешного случая заводит незакрытое намерение, и вторая,
    пришедшая на это состояние, упёрлась бы в потолок — то есть проверяла бы не
    тот исход, который названа проверять (шапка модуля: обе половины на свежем
    состоянии).
    """
    user = await _current_user(db, identity, settings)
    await db.execute(delete(Payment).where(Payment.user_id == user.id))
    await db.commit()


async def _arrange_subscribe_success(client, db, settings, identity) -> _Arranged:
    await _without_payments(db, identity, settings)
    return _Arranged(url="/billing/subscribe", context=_yookassa_network())


async def _arrange_subscribe_disabled(client, db, settings, identity) -> _Arranged:
    await _without_payments(db, identity, settings)

    @contextlib.contextmanager
    def _payments_off():
        settings.yookassa_enabled = False
        try:
            yield
        finally:
            settings.yookassa_enabled = True

    return _Arranged(url="/billing/subscribe", context=_payments_off)


async def _arrange_subscribe_pending(client, db, settings, identity) -> _Arranged:
    """Незакрытое намерение заводится НАСТОЯЩИМ нажатием, а не вставкой строки.

    Вставка строки мимо сервиса утверждала бы форму схемы, а не то, что второе
    нажатие через форму упирается в потолок.
    """
    await _without_payments(db, identity, settings)
    with _yookassa_network()():
        first = await client.post("/billing/subscribe", follow_redirects=False)
    assert first.status_code == 302, "первое нажатие не завело намерения оплаты"
    return _Arranged(url="/billing/subscribe", context=_yookassa_network())


async def _arrange_subscribe_failing(client, db, settings, identity) -> _Arranged:
    await _without_payments(db, identity, settings)
    return _Arranged(url="/billing/subscribe", context=_yookassa_network(failing=True))


async def _arrange_subscribe_without_session(
    client, db, settings, identity
) -> _Arranged:
    client.cookies.clear()
    return _Arranged(url="/billing/subscribe", context=_yookassa_network())


# =============================================================================
# Посев: повторная синхронизация групп аккаунта (Фаза 11, план 11-16)
# =============================================================================

ACCOUNTS_RETRY_SYNC = "app/pages/accounts.py::accounts_retry_sync"
MISSING_ACCOUNT_ID = 987654


@contextlib.contextmanager
def _retry_sync_bridge():
    """Подмена МОСТА и очереди — внешних границ повторной синхронизации.

    Обработчик зовёт мост мессенджера и ставит фоновую задачу; ни того, ни
    другого в прогоне нет. Подмена стоит и на исходах «не найден» и «нет
    сессии»: ответ, дошедший до моста там, где не должен, прошёл бы молча без
    неё только в том случае, если бы мост был настоящим — а он в прогоне
    недоступен и уронил бы случай не по его предмету.
    """
    from tests.test_pages.test_connect_workers_via_celery import worker_up

    with patch("app.pages.accounts.WhatsAppMessenger") as messenger, worker_up(
        "http://wa-worker.test:3000"
    ), patch.dict(
        "sys.modules", {"app.worker.celery_app": MagicMock()}
    ):
        messenger.return_value.retry_sync = AsyncMock(return_value={"status": "ok"})
        yield


async def _arrange_retry_sync(client, db, settings, identity) -> _Arranged:
    user = await _current_user(db, identity, settings)
    account = await _seed_groups_account(db, "wa", user_id=user.id)
    account.status = "sync_failed"
    await db.commit()
    return _Arranged(
        url=f"/accounts/{account.id}/retry-sync",
        context=_retry_sync_bridge,
        landing_args={"account_id": account.id},
    )


async def _arrange_retry_sync_missing(client, db, settings, identity) -> _Arranged:
    return _Arranged(
        url=f"/accounts/{MISSING_ACCOUNT_ID}/retry-sync", context=_retry_sync_bridge
    )


async def _arrange_retry_sync_foreign(client, db, settings, identity) -> _Arranged:
    """Чужой аккаунт идёт ТОЙ ЖЕ веткой, что несуществующий (T-11-29)."""
    stranger = await _foreign_user(db)
    account = await _seed_groups_account(db, "wa", user_id=stranger.id)
    return _Arranged(
        url=f"/accounts/{account.id}/retry-sync", context=_retry_sync_bridge
    )


async def _arrange_retry_sync_out_of_column(
    client, db, settings, identity
) -> _Arranged:
    """Величина вне колонки идёт ТОЙ ЖЕ веткой, что несуществующий аккаунт (D-07)."""
    return _Arranged(
        url=f"/accounts/{ID_MAX + 1}/retry-sync", context=_retry_sync_bridge
    )


async def _arrange_retry_sync_without_session(
    client, db, settings, identity
) -> _Arranged:
    user = await _current_user(db, identity, settings)
    account = await _seed_groups_account(db, "wa", user_id=user.id)
    client.cookies.clear()
    return _Arranged(
        url=f"/accounts/{account.id}/retry-sync", context=_retry_sync_bridge
    )


# =============================================================================
# Посев: синхронизация групп аккаунта (Фаза 11, план 11-17)
# =============================================================================

ACCOUNTS_SYNC_GROUPS = "app/pages/accounts.py::accounts_sync_groups"


@contextlib.contextmanager
def _sync_groups_bridge():
    """Подмена МОСТА — внешней границы синхронизации групп.

    Обработчик получает состав групп синхронно, прямо в запросе; мост в прогоне
    недоступен. Подмена стоит и на исходах, до моста не доходящих: ответ,
    дошедший до него там, где не должен, уронил бы случай не по его предмету.
    """
    # Фаза 22, D-07: адрес воркера приходит от шва `worker_control` — подмена шва
    # стоит вместе с подменой моста; утверждения и числа гейта пар не тронуты.
    from tests.test_pages.test_connect_workers_via_celery import worker_up

    with patch("app.pages.accounts.WhatsAppMessenger") as messenger, worker_up(
        "http://wa-worker.test:3000"
    ):
        messenger.return_value.get_groups = AsyncMock(
            return_value=[{"id": "pair@g.us", "name": "Группа пары"}]
        )
        yield


async def _arrange_sync_groups(client, db, settings, identity) -> _Arranged:
    user = await _current_user(db, identity, settings)
    account = await _seed_groups_account(db, "wa", user_id=user.id)
    return _Arranged(
        url=f"/accounts/{account.id}/sync-groups",
        context=_sync_groups_bridge,
        landing_args={"account_id": account.id},
    )


async def _arrange_sync_groups_already_syncing(
    client, db, settings, identity
) -> _Arranged:
    """Первая ступень guard: фоновая синхронизация уже идёт — тот же экран."""
    user = await _current_user(db, identity, settings)
    account = await _seed_groups_account(db, "wa", user_id=user.id)
    account.status = "syncing"
    await db.commit()
    return _Arranged(
        url=f"/accounts/{account.id}/sync-groups",
        context=_sync_groups_bridge,
        landing_args={"account_id": account.id},
    )


async def _arrange_sync_groups_missing(client, db, settings, identity) -> _Arranged:
    return _Arranged(
        url=f"/accounts/{MISSING_ACCOUNT_ID}/sync-groups", context=_sync_groups_bridge
    )


# =============================================================================
# Посев: старт подключения MAX (Фаза 11, план 11-18)
# =============================================================================

ACCOUNTS_CONNECT_MAX_START = "app/pages/accounts.py::accounts_connect_max_start"
ACCOUNTS_CONNECT_MAX_PASSWORD = "app/pages/accounts.py::accounts_connect_max_password"


def _max_start_bridge():
    """Фабрика подмены моста MAX и пятисекундного ожидания.

    Помощник взят из модуля транспорта MAX, а не набран здесь вторым
    экземпляром: две подмены одной границы разошлись бы молча. Фабрика, а не
    готовый менеджер, — по основанию `_Arranged.context`.
    """
    from tests.test_pages.test_max_connect_transport import max_bridge

    return max_bridge()


async def _arrange_max_start(client, db, settings, identity) -> _Arranged:
    """Непустой телефон СВОЕГО пользователя — сеять нечего, форма самодостаточна."""
    await _current_user(db, identity, settings)
    return _Arranged(
        url="/accounts/connect/max/start",
        data={"phone": "+79990001122"},
        context=_max_start_bridge,
    )


async def _arrange_max_start_without_session(
    client, db, settings, identity
) -> _Arranged:
    client.cookies.clear()
    return _Arranged(
        url="/accounts/connect/max/start",
        data={"phone": "+79990001122"},
        context=_max_start_bridge,
    )


async def _arrange_max_password(client, db, settings, identity) -> _Arranged:
    user = await _current_user(db, identity, settings)
    db.add(MessengerAccount(
        user_id=user.id, type="max", credentials="+79990001122", status="connecting",
    ))
    await db.commit()
    return _Arranged(
        url="/accounts/connect/max/password",
        data={"challenge": "pair-challenge", "password": "synthetic-password"},
        context=_max_start_bridge,
    )


# =============================================================================
# Посев: загрузка вложения объявления (Фаза 12, план 12-01)
# =============================================================================

ADS_IMAGES_UPLOAD = "app/pages/ads.py::ads_images_upload"


async def _arrange_image_upload_without_parts(
    client, db, settings, identity
) -> _Arranged:
    """Загрузка БЕЗ файловых частей — сеять нечего, форма самодостаточна.

    Маршрут привязан к ПОЛЬЗОВАТЕЛЮ, а не к черновику (D-02 Фазы 12), поэтому ни
    объявления, ни аккаунта посев не заводит: отвечает обработчик полосой
    итоговых ключей, а их при пустом запросе ноль.
    """
    await _current_user(db, identity, settings)
    return _Arranged(url="/ads/images")


async def _arrange_image_upload_without_session(
    client, db, settings, identity
) -> _Arranged:
    client.cookies.clear()
    return _Arranged(url="/ads/images")


# =============================================================================
# Посев: старт подключения Telegram по QR (Фаза 13, план 13-01)
# =============================================================================

ACCOUNTS_CONNECT_TG_USER_START_QR = "app/pages/accounts.py::accounts_connect_tg_user_start_qr"
ACCOUNTS_CONNECT_TG_USER_QR_STATUS = "app/pages/accounts.py::accounts_connect_tg_user_qr_status"
TG_WIZARD_UNKNOWN_SESSION = "no-such-session"


def _tg_start_qr_auth():
    """Фабрика подмены старта QR-входа Telethon в страничном слое.

    Подменяется `start_qr_auth`, импортированный модулем страниц: клиента
    Telethon, живущего до чистки по сроку, половины пары не заводят. Фабрика, а
    не готовый менеджер, — по основанию `_Arranged.context`.
    """
    return patch(
        "app.pages.accounts.start_qr_auth",
        new=AsyncMock(return_value=("sid-pair", "tg://login?token=pair")),
    )


async def _arrange_tg_start_qr(client, db, settings, identity) -> _Arranged:
    """Старт СВОЕГО пользователя — форма без полей, старт подменён."""
    await _current_user(db, identity, settings)
    return _Arranged(url="/accounts/connect/tg_user/start-qr", context=_tg_start_qr_auth)


async def _arrange_tg_start_qr_without_session(
    client, db, settings, identity
) -> _Arranged:
    client.cookies.clear()
    return _Arranged(url="/accounts/connect/tg_user/start-qr", context=_tg_start_qr_auth)


async def _arrange_tg_poll_unknown_session(client, db, settings, identity) -> _Arranged:
    """Опрос НЕИЗВЕСТНОЙ сессии — ветка, отвечающая фрагментом.

    ⚠️ ВЕТКА ОЖИДАНИЯ В РЕЕСТР НЕ ГОДИТСЯ (RESEARCH §Pitfall 7): она отвечает 204
    без тела, а половина `FRAGMENT` ждёт 200 и фрагмент. Неизвестная сессия
    отвечает шагом ошибки с формой старта заново — это и есть метка случая.
    """
    await _current_user(db, identity, settings)
    return _Arranged(
        url="/accounts/connect/tg_user/qr-status",
        data={"session_id": TG_WIZARD_UNKNOWN_SESSION},
    )


async def _arrange_tg_poll_without_session(client, db, settings, identity) -> _Arranged:
    client.cookies.clear()
    return _Arranged(
        url="/accounts/connect/tg_user/qr-status",
        data={"session_id": TG_WIZARD_UNKNOWN_SESSION},
    )


# =============================================================================
# Посев: подтверждение пароля 2FA мастера Telegram (Фаза 13, план 13-02)
# =============================================================================

ACCOUNTS_CONNECT_TG_USER_VERIFY_2FA = "app/pages/accounts.py::accounts_connect_tg_user_verify_2fa"
# Пароль непустой: пустой отвечает 422 на обоих транспортах и в реестр не входит.
TG_WIZARD_PAIR_PASSWORD = "pair-password"


async def _arrange_tg_verify_2fa_unknown_session(
    client, db, settings, identity
) -> _Arranged:
    """Подтверждение пароля НЕИЗВЕСТНОЙ сессии — ветка, отвечающая фрагментом.

    Сессии нет, поэтому до Telethon запрос не доходит: ответ — шаг ошибки с
    формой старта заново, это и есть метка случая.
    """
    await _current_user(db, identity, settings)
    return _Arranged(
        url="/accounts/connect/tg_user/verify-2fa",
        data={"session_id": TG_WIZARD_UNKNOWN_SESSION, "password": TG_WIZARD_PAIR_PASSWORD},
    )


async def _arrange_tg_verify_2fa_without_session(
    client, db, settings, identity
) -> _Arranged:
    client.cookies.clear()
    return _Arranged(
        url="/accounts/connect/tg_user/verify-2fa",
        data={"session_id": TG_WIZARD_UNKNOWN_SESSION, "password": TG_WIZARD_PAIR_PASSWORD},
    )


# =============================================================================
# Посев: обновление QR-кода мастера Telegram (Фаза 13, план 13-03)
# =============================================================================

ACCOUNTS_CONNECT_TG_USER_REFRESH_QR = "app/pages/accounts.py::accounts_connect_tg_user_refresh_qr"


async def _arrange_tg_refresh_qr_unknown_session(
    client, db, settings, identity
) -> _Arranged:
    """Обновление кода НЕИЗВЕСТНОЙ сессии — ветка, отвечающая фрагментом.

    Сессии нет, поэтому до Telethon запрос не доходит: ответ — шаг ошибки с
    формой старта заново, это и есть метка случая. Успех (шаг ожидания с новым
    QR) требует живой сессии в памяти процесса с объектом кода Telethon и
    утверждён поимённо в `tests/test_routes/test_tg_user_auth.py`.
    """
    await _current_user(db, identity, settings)
    return _Arranged(
        url="/accounts/connect/tg_user/refresh-qr",
        data={"session_id": TG_WIZARD_UNKNOWN_SESSION},
    )


async def _arrange_tg_refresh_qr_without_session(
    client, db, settings, identity
) -> _Arranged:
    client.cookies.clear()
    return _Arranged(
        url="/accounts/connect/tg_user/refresh-qr",
        data={"session_id": TG_WIZARD_UNKNOWN_SESSION},
    )


# =============================================================================
# Вход страничной формой (Фаза 14, план 14-01)
# =============================================================================

AUTH_LOGIN_SUBMIT = "app/pages/auth.py::login_submit"
PAIR_LOGIN_EMAIL = "pair-login@test.com"
PAIR_LOGIN_PASSWORD = "pair-login-pass-123"


async def _arrange_login_success(client, db, settings, identity) -> _Arranged:
    """Верный пароль: пользователь заводится ORM один раз на обе половины.

    Кабинет после входа здесь не открывается — предмет пары только форма
    ответа и cookie, — поэтому пробный срок, который дала бы прикладная
    регистрация, не нужен.
    """
    existing = (
        await db.execute(select(User).where(User.email == PAIR_LOGIN_EMAIL))
    ).scalar_one_or_none()
    if existing is None:
        db.add(
            User(
                email=PAIR_LOGIN_EMAIL,
                password_hash=hash_password(PAIR_LOGIN_PASSWORD),
                name="Пара входа",
            )
        )
        await db.commit()
    return _Arranged(
        url="/login",
        data={"email": PAIR_LOGIN_EMAIL, "password": PAIR_LOGIN_PASSWORD},
    )


# =============================================================================
# Регистрация: шаг адреса и повтор кода (Фаза 14, план 14-02)
# =============================================================================

AUTH_REGISTER_SEND_CODE = "app/pages/auth.py::register_send_code"
AUTH_REGISTER_RESEND_CODE = "app/pages/auth.py::register_resend_code"

# ⚠️ АДРЕС УНИКАЛЕН НА КАЖДЫЙ ВЫЗОВ ПОСЕВА. Половин у пары две, и вторая на том
# же адресе попала бы в минуту между кодами — то есть утверждала бы другой исход,
# чем назван случай.
_REGISTER_PAIR_SEQUENCE = iter(range(1, 1_000_000))


def _register_pair_email() -> str:
    return f"pair-register-{next(_REGISTER_PAIR_SEQUENCE)}@test.com"


async def _seed_registration_code(db: AsyncSession, email: str, *, age_seconds: int) -> None:
    """Код регистрации, выданный `age_seconds` секунд назад."""
    now = datetime.now(timezone.utc)
    db.add(
        EmailVerificationCode(
            email=email,
            code="123456",
            purpose="registration",
            expires_at=now + timedelta(minutes=10),
            created_at=now - timedelta(seconds=age_seconds),
        )
    )
    await db.commit()


async def _arrange_register_send_code(client, db, settings, identity) -> _Arranged:
    return _Arranged(url="/register/send-code", data={"email": _register_pair_email()})


async def _arrange_register_send_code_taken(client, db, settings, identity) -> _Arranged:
    """Шаг адреса регистрации для ЗАНЯТОГО адреса (quick 261124-ei9).

    Свежий адрес на каждую половину и пользователь с хешем пароля: занятый адрес
    обязан приехать на тот же экран кода, что и свободный.
    """
    email = _register_pair_email()
    db.add(User(email=email, password_hash=hash_password("pair-taken-pass-1"), name="Занятый"))
    await db.commit()
    return _Arranged(url="/register/send-code", data={"email": email})


async def _arrange_register_code_already_sent(client, db, settings, identity) -> _Arranged:
    email = _register_pair_email()
    await _seed_registration_code(db, email, age_seconds=5)
    return _Arranged(url="/register/send-code", data={"email": email})


async def _arrange_register_resend_code(client, db, settings, identity) -> _Arranged:
    email = _register_pair_email()
    await _seed_registration_code(db, email, age_seconds=120)
    token = create_verification_token(email, settings.secret_key)
    return _Arranged(url="/register/resend-code", data={"token": token})


async def _arrange_register_resend_stale_link(client, db, settings, identity) -> _Arranged:
    return _Arranged(url="/register/resend-code", data={"token": "x"})


# =============================================================================
# Восстановление пароля: шаг адреса и повтор кода (Фаза 14, план 14-04)
# =============================================================================

AUTH_FORGOT_SEND_CODE = "app/pages/auth.py::forgot_password_send_code"
AUTH_FORGOT_RESEND_CODE = "app/pages/auth.py::forgot_password_resend_code"
PAIR_FORGOT_PASSWORD = "pair-forgot-pass-123"

# ⚠️ ПОЛЬЗОВАТЕЛЬ ЗАВОДИТСЯ НА УНИКАЛЬНЫЙ АДРЕС КАЖДОГО ВЫЗОВА ПОСЕВА. Половин у
# пары две, и вторая на том же адресе попала бы в минуту между кодами — то есть
# утверждала бы «код уже отправлен», а не названный случаем исход.
_FORGOT_PAIR_SEQUENCE = iter(range(1, 1_000_000))


def _forgot_pair_email() -> str:
    return f"pair-forgot-{next(_FORGOT_PAIR_SEQUENCE)}@test.com"


async def _arrange_forgot_send_code(client, db, settings, identity) -> _Arranged:
    email = _forgot_pair_email()
    db.add(
        User(
            email=email,
            password_hash=hash_password(PAIR_FORGOT_PASSWORD),
            name="Пара восстановления",
        )
    )
    await db.commit()
    return _Arranged(url="/forgot-password/send-code", data={"email": email})


async def _arrange_forgot_send_code_unknown(client, db, settings, identity) -> _Arranged:
    """Шаг адреса восстановления для НЕИЗВЕСТНОГО адреса (quick 261124-ei9).

    Пользователя НЕ заводит: неизвестный адрес обязан приехать на тот же экран
    кода, что и известный, — свежий адрес на каждую половину пары.
    """
    return _Arranged(
        url="/forgot-password/send-code", data={"email": _forgot_pair_email()}
    )


async def _arrange_forgot_resend_code(client, db, settings, identity) -> _Arranged:
    email = _forgot_pair_email()
    now = datetime.now(timezone.utc)
    db.add(
        EmailVerificationCode(
            email=email,
            code="123456",
            purpose="password_reset",
            expires_at=now + timedelta(minutes=10),
            created_at=now - timedelta(seconds=120),
        )
    )
    await db.commit()
    token = create_verification_token(email, settings.secret_key, purpose="password_reset")
    return _Arranged(url="/forgot-password/resend-code", data={"token": token})


async def _arrange_forgot_resend_stale_link(client, db, settings, identity) -> _Arranged:
    return _Arranged(url="/forgot-password/resend-code", data={"token": "x"})


# =============================================================================
# Восстановление пароля: подтверждение кода и новый пароль (Фаза 14, план 14-05)
# =============================================================================

AUTH_FORGOT_VERIFY = "app/pages/auth.py::forgot_password_verify"
AUTH_FORGOT_RESET = "app/pages/auth.py::forgot_password_reset"
PAIR_FORGOT_NEW_PASSWORD = "pair-forgot-new-456"


# =============================================================================
# Возврат из-под чужой личности (Фаза 14, план 14-06)
# =============================================================================

AUTH_STOP_IMPERSONATION = "app/pages/auth.py::stop_impersonation"


async def _arrange_stop_impersonation_without_an_actor(
    client, db, settings, identity
) -> _Arranged:
    """Возврат без действующего лица — ПОСЕВА НЕ ТРЕБУЕТ ВОВСЕ.

    ⚠️ ЭТО ЕДИНСТВЕННАЯ ИЗ ТРЁХ ВЕТОК ВОЗВРАТА, КОТОРУЮ ОБХОД МОЖЕТ ПРОЙТИ, И
    ГРАНИЦА НАЗВАНА ЗДЕСЬ, А НЕ ОСТАВЛЕНА ЧИТАТЕЛЮ. Обе остальные ветки требуют
    cookie ИМПЕРСОНАЦИИ — то есть подписанного токена с признаком действующего
    лица, — а обход ходит под обычной личностью случая; подсунуть ему такой
    токен значило бы завести в реестре подмену, которой у прочих случаев нет.
    Обе утверждены ТРОЙНЫМИ парами поимённо в
    `tests/test_pages/test_impersonation.py`: успех — заголовком, cookie без
    признака действующего лица и фактически открывшейся админкой; закрытое
    действующее лицо — заголовком полной перезагрузки, снятием cookie тем же
    набором атрибутов и закрытой админкой.

    ⚠️ ОТКАЗ ПО ИСТОЧНИКУ В РЕЕСТР НЕ ВХОДИТ И ПО ДРУГОЙ ПРИЧИНЕ: он отвечает
    ГОЛЫМ 403 на ОБОИХ транспортах (D-01 Фазы 14) — третьей формы ответа у
    обхода нет, и подогнать её под имеющиеся значило бы утверждать не тот код.
    Обе его стороны утверждены в том же файле.
    """
    return _Arranged(url="/impersonation/stop", data={})


async def _arrange_forgot_verify_right_code(client, db, settings, identity) -> _Arranged:
    """Верный код: живой код и токен восстановления на СВОЙ адрес каждой половины.

    Верный код помечается подтверждённым, и вторая половина на том же адресе
    не нашла бы живого кода — то есть утверждала бы исход «код истёк».

    Пользователь заводится тоже: страж учётки (quick 261124-ei9, QD-7) не
    принимает код для адреса без учётной записи — даже точный.
    """
    email = _forgot_pair_email()
    now = datetime.now(timezone.utc)
    db.add(
        User(
            email=email,
            password_hash=hash_password(PAIR_FORGOT_PASSWORD),
            name="Пара восстановления",
        )
    )
    db.add(
        EmailVerificationCode(
            email=email,
            code="123456",
            purpose="password_reset",
            expires_at=now + timedelta(minutes=10),
        )
    )
    await db.commit()
    token = create_verification_token(email, settings.secret_key, purpose="password_reset")
    return _Arranged(url="/forgot-password/verify", data={"token": token, "code": "123456"})


async def _arrange_forgot_verify_stale_link(client, db, settings, identity) -> _Arranged:
    return _Arranged(url="/forgot-password/verify", data={"token": "x", "code": "123456"})


async def _arrange_forgot_reset_success(client, db, settings, identity) -> _Arranged:
    """Успех нового пароля: пользователь и подтверждённый токен на СВОЙ адрес каждой половины.

    Токен выдаёт НАСТОЯЩЕЕ подтверждение кода, а не ковка (Фаза 21, D-02):
    подтверждённый токен несёт отпечаток пароля, и кованый без него отклонён.
    """
    email = _forgot_pair_email()
    now = datetime.now(timezone.utc)
    db.add(
        User(
            email=email,
            password_hash=hash_password(PAIR_FORGOT_PASSWORD),
            name="Пара восстановления",
        )
    )
    db.add(
        EmailVerificationCode(
            email=email,
            code="123456",
            purpose="password_reset",
            expires_at=now + timedelta(minutes=10),
        )
    )
    await db.commit()
    response = await client.post(
        "/forgot-password/verify",
        data={
            "token": create_verification_token(
                email, settings.secret_key, purpose="password_reset"
            ),
            "code": "123456",
        },
        follow_redirects=False,
    )
    token = re.search(r'name="token" value="([^"]*)"', response.text).group(1)
    return _Arranged(
        url="/forgot-password/reset",
        data={"token": token, "password": PAIR_FORGOT_NEW_PASSWORD},
    )


async def _arrange_forgot_reset_stale_link(client, db, settings, identity) -> _Arranged:
    return _Arranged(
        url="/forgot-password/reset",
        data={"token": "x", "password": PAIR_FORGOT_NEW_PASSWORD},
    )


async def _arrange_forgot_reset_vanished_user(client, db, settings, identity) -> _Arranged:
    """Подтверждённый токен на адрес, пользователя у которого нет."""
    token = create_verification_token(
        _forgot_pair_email(), settings.secret_key, verified=True, purpose="password_reset"
    )
    return _Arranged(
        url="/forgot-password/reset",
        data={"token": token, "password": PAIR_FORGOT_NEW_PASSWORD},
    )


# =============================================================================
# Регистрация: подтверждение кода и завершение (Фаза 14, план 14-03)
# =============================================================================

AUTH_REGISTER_VERIFY = "app/pages/auth.py::register_verify"
AUTH_REGISTER_COMPLETE = "app/pages/auth.py::register_complete"
PAIR_REGISTER_PASSWORD = "pair-register-pass-123"


async def _arrange_register_verify_right_code(client, db, settings, identity) -> _Arranged:
    """Верный код: живой код и токен шага на СВОЙ адрес каждой половины.

    Верный код помечается подтверждённым, и вторая половина на том же адресе
    не нашла бы живого кода — то есть утверждала бы исход «код истёк».
    """
    email = _register_pair_email()
    await _seed_registration_code(db, email, age_seconds=5)
    token = create_verification_token(email, settings.secret_key)
    return _Arranged(url="/register/verify", data={"token": token, "code": "123456"})


async def _arrange_register_verify_stale_link(client, db, settings, identity) -> _Arranged:
    return _Arranged(url="/register/verify", data={"token": "x", "code": "123456"})


async def _arrange_register_complete_success(client, db, settings, identity) -> _Arranged:
    """Успех завершения: подтверждённый токен на СВОЙ адрес каждой половины.

    Первая половина заводит пользователя, и вторая на том же адресе попала бы на
    занятый адрес — то есть утверждала бы другой исход, чем назван случай.
    """
    token = create_verification_token(
        _register_pair_email(), settings.secret_key, verified=True
    )
    return _Arranged(
        url="/register/complete",
        data={"token": token, "name": "Пара регистрации", "password": PAIR_REGISTER_PASSWORD},
    )


async def _arrange_register_complete_stale_link(client, db, settings, identity) -> _Arranged:
    return _Arranged(
        url="/register/complete",
        data={"token": "x", "name": "Пара регистрации", "password": PAIR_REGISTER_PASSWORD},
    )


async def _arrange_register_complete_taken(client, db, settings, identity) -> _Arranged:
    """Адрес занят к завершению: пользователь заведён ORM между шагами."""
    email = _register_pair_email()
    db.add(
        User(
            email=email,
            password_hash=hash_password(PAIR_REGISTER_PASSWORD),
            name="Успевший раньше",
        )
    )
    await db.commit()
    token = create_verification_token(email, settings.secret_key, verified=True)
    return _Arranged(
        url="/register/complete",
        data={"token": token, "name": "Пара регистрации", "password": PAIR_REGISTER_PASSWORD},
    )


# =============================================================================
# РЕЕСТР
# =============================================================================

POST_PAIR_CASES: tuple[_PairCase, ...] = (
    # Фаза 11, план 11-01. Правка расписания в редакторе: карточка остаётся на
    # экране и подменяет саму себя (D-02).
    _PairCase(
        key=SCHEDULES_UPDATE,
        name="правка расписания — успех",
        identity="user",
        arrange=_arrange_edit_success,
        landing="/ads/{ad_id}/edit?sched={schedule_id}#sched-{schedule_id}",
        transport=FRAGMENT,
        fragment_mark='id="sched-{schedule_id}"',
    ),
    # Исходы, НЕ оставляющие карточку на экране (D-06): код реестра едет ровно
    # там, где он выдаётся сегодня.
    _PairCase(
        key=SCHEDULES_UPDATE,
        name="правка расписания — расписания нет при своём объявлении",
        identity="user",
        arrange=_arrange_edit_missing_schedule,
        landing="/ads/{ad_id}/edit?notice=" + notices.SCHEDULE_AD_MISSING,
        transport=LOCATION,
    ),
    # Фаза 11, план 11-02 (D-07). Идентификатор вне колонки — та же ветка, что у
    # отсутствующего расписания: неразличимость «вне диапазона» и «нет строки»
    # (T-11-05) утверждается посимвольным равенством адреса приземления.
    _PairCase(
        key=SCHEDULES_UPDATE,
        name="правка расписания — идентификатор вне колонки при своём объявлении",
        identity="user",
        arrange=_arrange_edit_out_of_column_schedule,
        landing="/ads/{ad_id}/edit?notice=" + notices.SCHEDULE_AD_MISSING,
        transport=LOCATION,
    ),
    _PairCase(
        key=SCHEDULES_UPDATE,
        name="правка расписания — объявление чужое",
        identity="user",
        arrange=_arrange_edit_foreign_ad,
        landing="/schedules",
        transport=LOCATION,
    ),
    _PairCase(
        key=SCHEDULES_UPDATE,
        name="правка расписания — аккаунт недоступен",
        identity="user",
        arrange=_arrange_edit_account_gone,
        landing="/ads/{ad_id}/edit?notice=" + notices.SCHEDULE_ACCOUNT_GONE,
        transport=LOCATION,
    ),
    # На сводном списке карточки нет — то же основание, что у ветки `WR-01`
    # удаления: фрагменту редактора там некуда приземлиться.
    _PairCase(
        key=SCHEDULES_UPDATE,
        name="правка расписания — без признака возврата",
        identity="user",
        arrange=_arrange_edit_without_marker,
        landing="/schedules",
        transport=LOCATION,
    ),
    # Фаза 11, план 11-03. Тумблер расписания: в редакторе карточка подменяет
    # саму себя с серверным состоянием (D-02, D-11).
    _PairCase(
        key=SCHEDULES_TOGGLE,
        name="тумблер расписания — успех в редакторе",
        identity="user",
        arrange=_arrange_toggle_editor_success,
        landing="/ads/{ad_id}/edit",
        transport=FRAGMENT,
        fragment_mark='id="sched-{schedule_id}"',
    ),
    # Исход уводит с экрана тем же кодом реестра, что и без htmx (D-06).
    _PairCase(
        key=SCHEDULES_TOGGLE,
        name="тумблер расписания — значения вне области",
        identity="user",
        arrange=_arrange_toggle_out_of_domain,
        landing="/ads/{ad_id}/edit?notice=" + notices.SCHEDULE_VALUES_OUT_OF_DOMAIN,
        transport=LOCATION,
    ),
    _PairCase(
        key=SCHEDULES_TOGGLE,
        name="тумблер расписания — расписания нет",
        identity="user",
        arrange=_arrange_toggle_missing,
        landing="/schedules",
        transport=LOCATION,
    ),
    # Фаза 11, план 11-04 (D-02, D-11). Строка сводного списка подменяет САМУ
    # СЕБЯ: экран остаётся, и цель у фрагмента на нём есть — сама строка.
    # ⚠️ ВЕТКА СМЕНИЛА КЛАСС, А НЕ ЗАВЕЛАСЬ ЗАНОВО: планом 11-03 этот же случай
    # стоял переходом (`LOCATION`), потому что разметки строки под фрагмент ещё
    # не было и приземляться ответу было некуда. Адрес деградации при этом не
    # сдвинулся ни на символ — половина без признака по-прежнему 302 на
    # `/schedules`, и именно её неподвижность доказывает, что сменилась ФОРМА
    # ОТВЕТА, а не поведение действия.
    _PairCase(
        key=SCHEDULES_TOGGLE,
        name="тумблер расписания — со сводного списка",
        identity="user",
        arrange=_arrange_toggle_from_list,
        landing="/schedules",
        transport=FRAGMENT,
        fragment_mark='id="schedule-row-{schedule_id}"',
    ),
    # Фаза 11, план 11-05. Создание расписания: карточка ВСТАВЛЯЕТСЯ в список
    # редактора, контейнер не перерисовывается (D-05, FORM-07).
    _PairCase(
        key=SCHEDULES_CREATE,
        name="создание расписания — в непустой список",
        identity="user",
        arrange=_arrange_create_into_a_list,
        landing="/ads/{ad_id}/edit?sched={schedule_id}#sched-{schedule_id}",
        transport=FRAGMENT,
        fragment_mark='id="sched-{schedule_id}"',
        resolve_after=_created_schedule_of_the_ad,
    ),
    # ⚠️ «БЫЛО НОЛЬ» — ПЕРЕХОД, И ЭТО НЕ ОТСТУПЛЕНИЕ ОТ ФРАГМЕНТНОГО КЛАССА, А
    # ЕГО ГРАНИЦА: при пустом списке контейнера в документе нет вовсе, и
    # приземляться фрагменту некуда (D-05). Адрес — тот же, посимвольно.
    _PairCase(
        key=SCHEDULES_CREATE,
        name="создание расписания — было ноль",
        identity="user",
        arrange=_arrange_create_the_first_one,
        landing="/ads/{ad_id}/edit?sched={schedule_id}#sched-{schedule_id}",
        transport=LOCATION,
        resolve_after=_created_schedule_of_the_ad,
    ),
    _PairCase(
        key=SCHEDULES_CREATE,
        name="создание расписания — объявление чужое",
        identity="user",
        arrange=_arrange_create_on_a_foreign_ad,
        landing="/schedules",
        transport=LOCATION,
    ),
    _PairCase(
        key=SCHEDULES_CREATE,
        name="создание расписания — аккаунт недоступен",
        identity="user",
        arrange=_arrange_create_with_account_gone,
        landing="/ads/{ad_id}/edit?notice=" + notices.SCHEDULE_ACCOUNT_GONE,
        transport=LOCATION,
    ),
    # Фаза 11, план 11-06. Черновик объявления и его правка: ответ автосохранения
    # приезжает внеполосными узлами, форма не перерисовывается (D-02, D-13).
    # ⚠️ МЕТКА ФРАГМЕНТА — РАМКА ПРЕДПРОСМОТРА, А НЕ КАРТОЧКА СПИСКА: у этого
    # ответа основного места подмены нет вовсе (`hx-swap="none"` формы), и всё
    # приезжает внеполосно. Метка выбрана из трёх внеполосных узлов ответа как
    # тот, что несёт СОДЕРЖАНИЕ записи, а не состояние индикатора.
    _PairCase(
        key=ADS_CREATE,
        name="создание черновика объявления — автосохранением",
        identity="user",
        arrange=_arrange_ad_create,
        landing="/ads/{ad_id}/edit",
        transport=FRAGMENT,
        fragment_mark='id="ad-preview"',
        resolve_after=_newest_ad_of_the_owner,
    ),
    _PairCase(
        key=ADS_UPDATE,
        name="правка объявления по адресу — своё",
        identity="user",
        arrange=_arrange_ad_update_own,
        landing="/ads/{ad_id}/edit",
        transport=FRAGMENT,
        fragment_mark='id="ad-preview"',
    ),
    # Исход уводит с экрана: редактора несуществующего объявления не бывает, и
    # приземляться фрагменту некуда. Адрес тот же, что уезжает 302 сегодня.
    _PairCase(
        key=ADS_UPDATE,
        name="правка объявления по адресу — объявления нет",
        identity="user",
        arrange=_arrange_ad_update_missing,
        landing="/ads",
        transport=LOCATION,
    ),
    # Фаза 11, план 11-06, задача 2 (D-07). Величина вне колонки — та же ветка,
    # что у несуществующего объявления: неразличимость «вне диапазона» и «нет
    # строки» утверждается посимвольным равенством адреса приземления на обоих
    # транспортах, ровно как у правки расписания (T-11-05).
    _PairCase(
        key=ADS_UPDATE,
        name="правка объявления по адресу — идентификатор вне колонки",
        identity="user",
        arrange=_arrange_ad_update_out_of_column,
        landing="/ads",
        transport=LOCATION,
    ),
    # Фаза 9, план 09-01, заведено планом 11-01. Первый фрагментный обработчик
    # вехи; в `CONFIRMED_DELETE_ROUTES` его нет (за панелью подтверждения он не
    # стоит), и без этой записи замыкание называет его непокрытым.
    _PairCase(
        key="app/pages/account_groups.py::account_groups_toggle",
        name="тумблер группы аккаунта — успех",
        identity="user",
        arrange=_arrange_group_toggle,
        landing="/accounts/{account_id}/groups",
        transport=FRAGMENT,
        fragment_mark='id="group-row-{group_id}"',
    ),
    # Фаза 11, план 11-19 (D-07): четыре входа групп аккаунта вне колонки —
    # ветка «нет» обработчика, а не отказ валидации фреймворка.
    _PairCase(
        key="app/pages/account_groups.py::account_groups_toggle",
        name="тумблер группы аккаунта — группа вне колонки",
        identity="user",
        arrange=_arrange_group_toggle_group_out_of_column,
        landing="/accounts/{account_id}/groups",
        transport=LOCATION,
    ),
    _PairCase(
        key="app/pages/account_groups.py::account_groups_toggle",
        name="тумблер группы аккаунта — аккаунт вне колонки",
        identity="user",
        arrange=_arrange_group_toggle_account_out_of_column,
        landing=f"/accounts/{OUT_OF_COLUMN_ID}/groups",
        transport=LOCATION,
    ),
    _PairCase(
        key=ACCOUNT_GROUPS_DELETE,
        name="удаление группы аккаунта — группа вне колонки",
        identity="user",
        arrange=_arrange_group_delete_group_out_of_column,
        landing="/accounts/{account_id}/groups",
        transport=FRAGMENT,
        fragment_mark=f'id="group-row-{OUT_OF_COLUMN_ID}"',
    ),
    _PairCase(
        key=ACCOUNT_GROUPS_DELETE,
        name="удаление группы аккаунта — аккаунт вне колонки",
        identity="user",
        arrange=_arrange_group_delete_account_out_of_column,
        landing=f"/accounts/{OUT_OF_COLUMN_ID}/groups",
        transport=LOCATION,
    ),
    _PairCase(
        key=HISTORY_RETRY,
        name="повтор отправки — запись вне колонки",
        identity="user",
        arrange=_arrange_retry_out_of_column,
        landing="/history",
        transport=LOCATION,
    ),
    # Фаза 11, план 11-09. Сохранение часового пояса: экран ОСТАЁТСЯ, подмена
    # приезжает в форму настроек, а код исхода — внеполосным блоком ТЕМ ЖЕ
    # ответом. Первый в вехе фрагмент, несущий код исхода: до него приклейка
    # блока была заведена и не использовалась ни одним обработчиком.
    _PairCase(
        key=PROFILE_POST,
        name="сохранение часового пояса — успех",
        identity="user",
        arrange=_arrange_profile_save,
        landing="/profile?notice=" + notices.PROFILE_SAVED,
        transport=FRAGMENT,
        fragment_mark='id="timezone"',
    ),
    # Исход уводит с экрана: без сессии подменять нечего и показывать нечего.
    _PairCase(
        key=PROFILE_POST,
        name="сохранение часового пояса — нет сессии",
        identity="user",
        arrange=_arrange_profile_without_session,
        landing="/login",
        transport=LOCATION,
    ),
    # Фаза 18, план 18-02. Ручная правка номера: экран ОСТАЁТСЯ, подменяется
    # контейнер формы, а два заголовка и заголовок вкладки приезжают тем же ответом;
    # код исхода уезжает внеполосным блоком. Метка — контейнер формы, стоящий в
    # ОСНОВНОМ теле. Путь без JS — переход обратно на экран с кодом исхода и якорем
    # поля (номер в адрес не попадает).
    _PairCase(
        key=PHONE_SAVE,
        name="сохранение номера — успех",
        identity="user",
        arrange=_arrange_phone_save,
        landing="/accounts/{account_id}/groups?notice=" + notices.PHONE_SAVED + "#phone",
        transport=FRAGMENT,
        fragment_mark='id="acct-phone"',
    ),
    # Исход уводит с экрана: аккаунта нет (чужой, вне колонки и строка, исчезнувшая
    # между проверкой и записью, идут той же веткой), подменять нечего.
    _PairCase(
        key=PHONE_SAVE,
        name="сохранение номера — аккаунта нет",
        identity="user",
        arrange=_arrange_phone_missing_account,
        landing="/accounts",
        transport=LOCATION,
    ),
    # Фаза 11, план 11-12. Блокировка пользователя из его карточки: экран
    # ОСТАЁТСЯ, подменяется содержимое блока действий, а бейдж и плитка доступа
    # приезжают внеполосно (D-02). Метка — адрес формы блокировки: она стоит в
    # ОСНОВНОМ теле, то есть доказывает, что приехал блок действий.
    _PairCase(
        key=ADMIN_TOGGLE_BLOCK,
        name="блокировка пользователя — успех",
        identity="admin",
        arrange=_arrange_block_toggle,
        landing="/admin/users/{user_id}",
        transport=FRAGMENT,
        fragment_mark='action="/admin/users/{user_id}/block"',
    ),
    # Исходы вне экрана (D-02): карточки несуществующего пользователя нет, и
    # приземляться фрагменту некуда. Адрес — тот же, что уезжает 302.
    _PairCase(
        key=ADMIN_TOGGLE_BLOCK,
        name="блокировка пользователя — пользователя нет",
        identity="admin",
        arrange=_arrange_block_missing,
        landing="/admin/users",
        transport=LOCATION,
    ),
    # D-07: величина вне колонки — та же ветка, что у несуществующей строки.
    _PairCase(
        key=ADMIN_TOGGLE_BLOCK,
        name="блокировка пользователя — идентификатор вне колонки",
        identity="admin",
        arrange=_arrange_block_out_of_column,
        landing="/admin/users",
        transport=LOCATION,
    ),
    _PairCase(
        key=ADMIN_TOGGLE_BLOCK,
        name="блокировка пользователя — нельзя заблокировать себя",
        identity="admin",
        arrange=_arrange_block_self,
        landing="/admin/users/{user_id}",
        transport=LOCATION,
    ),
    # Фаза 11, план 11-13. Бесплатный доступ из карточки пользователя: тот же
    # шаблон ответа, что у блокировки (D-02). Метка — адрес формы бесплатного
    # доступа: она стоит в ОСНОВНОМ теле, то есть доказывает, что приехал блок
    # действий.
    _PairCase(
        key=ADMIN_TOGGLE_FREE_ACCESS,
        name="бесплатный доступ — успех",
        identity="admin",
        arrange=_arrange_free_access_toggle,
        landing="/admin/users/{user_id}",
        transport=FRAGMENT,
        fragment_mark='action="/admin/users/{user_id}/unlimited"',
    ),
    # «Строки подписки нет» (FORM-04): карточка существует, но действие не
    # состоялось, и тумблер уводит на неё же — переходом, тем же адресом, что 302.
    _PairCase(
        key=ADMIN_TOGGLE_FREE_ACCESS,
        name="бесплатный доступ — строки подписки нет",
        identity="admin",
        arrange=_arrange_free_access_without_subscription,
        landing="/admin/users/{user_id}",
        transport=LOCATION,
    ),
    _PairCase(
        key=ADMIN_TOGGLE_FREE_ACCESS,
        name="бесплатный доступ — пользователя нет",
        identity="admin",
        arrange=_arrange_free_access_missing,
        landing="/admin/users",
        transport=LOCATION,
    ),
    # Фаза 11, план 11-15. Оформление доступа: ПЕРВЫЙ случай ветки EXTERNAL.
    # Успех уводит С САЙТА на страницу подтверждения ЮKassa заголовком
    # `HX-Redirect` — не `HX-Location`, который `selfRequestsOnly` заблокировал
    # бы на чужом хосте (D-09, Находка A).
    _PairCase(
        key=SUBSCRIBE_TO_PLAN,
        name="оформление доступа — успех",
        identity="user",
        arrange=_arrange_subscribe_success,
        landing=YOOMONEY_CONFIRMATION_URL,
        transport=EXTERNAL,
    ),
    # Отказы оплаты уходят переходом на /billing с прежним кодом реестра.
    _PairCase(
        key=SUBSCRIBE_TO_PLAN,
        name="оформление доступа — платежи выключены",
        identity="user",
        arrange=_arrange_subscribe_disabled,
        landing="/billing?notice=" + notices.PAYMENT_DISABLED,
        transport=LOCATION,
    ),
    _PairCase(
        key=SUBSCRIBE_TO_PLAN,
        name="оформление доступа — незакрытое намерение",
        identity="user",
        arrange=_arrange_subscribe_pending,
        landing="/billing?notice=" + notices.PAYMENT_PENDING,
        transport=LOCATION,
    ),
    _PairCase(
        key=SUBSCRIBE_TO_PLAN,
        name="оформление доступа — сбой создания",
        identity="user",
        arrange=_arrange_subscribe_failing,
        landing="/billing?notice=" + notices.PAYMENT_FAILED,
        transport=LOCATION,
    ),
    _PairCase(
        key=SUBSCRIBE_TO_PLAN,
        name="оформление доступа — нет сессии",
        identity="user",
        arrange=_arrange_subscribe_without_session,
        landing="/login",
        transport=LOCATION,
    ),
    # Фаза 11, план 11-16. Повторная синхронизация групп аккаунта: действие
    # НАВИГАЦИОННОЕ (D-02) — нажатие уводит на экран групп, и все исходы идут
    # переходом, посимвольно на адреса 302.
    _PairCase(
        key=ACCOUNTS_RETRY_SYNC,
        name="повторная синхронизация — успех",
        identity="user",
        arrange=_arrange_retry_sync,
        landing="/accounts/{account_id}/groups",
        transport=LOCATION,
    ),
    _PairCase(
        key=ACCOUNTS_RETRY_SYNC,
        name="повторная синхронизация — аккаунта нет",
        identity="user",
        arrange=_arrange_retry_sync_missing,
        landing="/accounts",
        transport=LOCATION,
    ),
    _PairCase(
        key=ACCOUNTS_RETRY_SYNC,
        name="повторная синхронизация — аккаунт чужой",
        identity="user",
        arrange=_arrange_retry_sync_foreign,
        landing="/accounts",
        transport=LOCATION,
    ),
    # Фаза 11, план 11-17 (D-07): идентификатор вне колонки — ветка «аккаунта
    # нет», а не отказ валидации фреймворка.
    _PairCase(
        key=ACCOUNTS_RETRY_SYNC,
        name="повторная синхронизация — идентификатор вне колонки",
        identity="user",
        arrange=_arrange_retry_sync_out_of_column,
        landing="/accounts",
        transport=LOCATION,
    ),
    _PairCase(
        key=ACCOUNTS_RETRY_SYNC,
        name="повторная синхронизация — нет сессии",
        identity="user",
        arrange=_arrange_retry_sync_without_session,
        landing="/login",
        transport=LOCATION,
    ),
    # Фаза 11, план 11-17. Синхронизация групп аккаунта: действие НАВИГАЦИОННОЕ
    # (D-02) — состав групп заменяется целиком, и все исходы идут переходом,
    # посимвольно на адреса 302.
    _PairCase(
        key=ACCOUNTS_SYNC_GROUPS,
        name="синхронизация групп — успех",
        identity="user",
        arrange=_arrange_sync_groups,
        landing="/accounts/{account_id}/groups",
        transport=LOCATION,
    ),
    _PairCase(
        key=ACCOUNTS_SYNC_GROUPS,
        name="синхронизация групп — уже идёт",
        identity="user",
        arrange=_arrange_sync_groups_already_syncing,
        landing="/accounts/{account_id}/groups",
        transport=LOCATION,
    ),
    _PairCase(
        key=ACCOUNTS_SYNC_GROUPS,
        name="синхронизация групп — аккаунта нет",
        identity="user",
        arrange=_arrange_sync_groups_missing,
        landing="/accounts",
        transport=LOCATION,
    ),
    # Фаза 11, план 11-18. Старт подключения MAX: экран мастера ОСТАЁТСЯ, и
    # подменяется содержимое контейнера шага (D-02). Метка — узел опроса статуса:
    # без него QR виден, но подключение не завершается. Путь без htmx
    # приземляется на `/accounts` — адрес выбран измерением (докстринг
    # обработчика). Ветка пустого телефона отвечает 422 на обоих транспортах и в
    # этот реестр не входит — по границе обхода, записанной у случаев профиля.
    _PairCase(
        key=ACCOUNTS_CONNECT_MAX_START,
        name="старт подключения MAX — успех",
        identity="user",
        arrange=_arrange_max_start,
        landing="/accounts",
        transport=FRAGMENT,
        fragment_mark='id="max-status"',
    ),
    _PairCase(
        key=ACCOUNTS_CONNECT_MAX_START,
        name="старт подключения MAX — нет сессии",
        identity="user",
        arrange=_arrange_max_start_without_session,
        landing="/login",
        transport=LOCATION,
    ),
    _PairCase(
        key=ACCOUNTS_CONNECT_MAX_PASSWORD,
        name="пароль 2FA MAX — возобновление опроса",
        identity="user",
        arrange=_arrange_max_password,
        landing="/accounts",
        transport=FRAGMENT,
        fragment_mark='id="max-status"',
    ),
    # Фаза 12, план 12-01. Загрузка вложения объявления: экран редактора
    # ОСТАЁТСЯ, подменяется содержимое полосы, и ответ фрагментом приезжает на
    # ВСЕ исходы работы (D-04). Метка — узел содержимого полосы: без него
    # подменять цель нечем, и рантайм промолчал бы об этом.
    #
    # ⚠️ У СЛУЧАЯ НЕТ ФАЙЛОВОЙ ЧАСТИ, И ЭТО ГРАНИЦА ОБХОДА, А НЕ ВЫРОЖДЕННЫЙ
    # ПОСЕВ. Обе половины обхода шлют тело формы (`data=`) и составного запроса
    # послать не умеют — предмет ЭТОГО реестра транспорт, а не приём файла.
    # Половина «файл доехал» утверждена поимённо в
    # `tests/test_pages/test_ads_image_upload.py`, где обе половины пары сделаны
    # с настоящим PNG: с признаком htmx — 200 и плитка со скрытым полем ключа,
    # без признака — 302 на `/ads/new`. Запись здесь замыкает правило «у
    # переведённого обработчика есть пара», а не подменяет тот модуль.
    _PairCase(
        key=ADS_IMAGES_UPLOAD,
        name="загрузка вложения — запрос без файловых частей",
        identity="user",
        arrange=_arrange_image_upload_without_parts,
        landing="/ads/new",
        transport=FRAGMENT,
        fragment_mark='id="media-tray"',
    ),
    _PairCase(
        key=ADS_IMAGES_UPLOAD,
        name="загрузка вложения — нет сессии",
        identity="user",
        arrange=_arrange_image_upload_without_session,
        landing="/login",
        transport=LOCATION,
    ),
    # Фаза 13, план 13-01. Старт QR-входа и опрос статуса мастера Telegram:
    # экран мастера ОСТАЁТСЯ, подменяется содержимое постоянного якоря шага.
    # Путь без htmx на каждом исходе приземляется на страницу мастера (D-11).
    # ⚠️ МЕТКИ СТРУКТУРНЫЕ, А НЕ ТЕКСТОВЫЕ: текст отказа неизвестной сессии
    # сменит план 13-04 («не найдена» против «истекла»), а форма старта заново
    # останется. Метка старта — расписание опроса: без него QR виден, но экран
    # никогда не узнает о сканировании.
    _PairCase(
        key=ACCOUNTS_CONNECT_TG_USER_START_QR,
        name="старт QR-входа Telegram — успех",
        identity="user",
        arrange=_arrange_tg_start_qr,
        landing="/accounts/connect/tg_user",
        transport=FRAGMENT,
        fragment_mark='hx-trigger="every 3s"',
    ),
    _PairCase(
        key=ACCOUNTS_CONNECT_TG_USER_START_QR,
        name="старт QR-входа Telegram — нет сессии",
        identity="user",
        arrange=_arrange_tg_start_qr_without_session,
        landing="/login",
        transport=LOCATION,
    ),
    _PairCase(
        key=ACCOUNTS_CONNECT_TG_USER_QR_STATUS,
        name="опрос QR-входа Telegram — неизвестная сессия",
        identity="user",
        arrange=_arrange_tg_poll_unknown_session,
        landing="/accounts/connect/tg_user",
        transport=FRAGMENT,
        fragment_mark='hx-post="/accounts/connect/tg_user/start-qr"',
    ),
    _PairCase(
        key=ACCOUNTS_CONNECT_TG_USER_QR_STATUS,
        name="опрос QR-входа Telegram — нет сессии",
        identity="user",
        arrange=_arrange_tg_poll_without_session,
        landing="/login",
        transport=LOCATION,
    ),
    # Фаза 13, план 13-02. Подтверждение пароля 2FA мастера Telegram: подменяется
    # содержимое того же постоянного якоря шага; путь без htmx приземляется на
    # страницу мастера (D-11). Метка структурная — форма старта заново, по тому
    # же основанию, что у опроса неизвестной сессии (текст сменит план 13-04).
    # Ветка неверного и пустого пароля отвечает 422 на обоих транспортах и в
    # этот реестр не входит — по границе обхода, записанной у случаев профиля и
    # мастера MAX; обе её стороны утверждены поимённо в
    # `tests/test_routes/test_tg_user_auth.py`.
    _PairCase(
        key=ACCOUNTS_CONNECT_TG_USER_VERIFY_2FA,
        name="пароль 2FA Telegram — неизвестная сессия",
        identity="user",
        arrange=_arrange_tg_verify_2fa_unknown_session,
        landing="/accounts/connect/tg_user",
        transport=FRAGMENT,
        fragment_mark='hx-post="/accounts/connect/tg_user/start-qr"',
    ),
    _PairCase(
        key=ACCOUNTS_CONNECT_TG_USER_VERIFY_2FA,
        name="пароль 2FA Telegram — нет сессии",
        identity="user",
        arrange=_arrange_tg_verify_2fa_without_session,
        landing="/login",
        transport=LOCATION,
    ),
    # Фаза 13, план 13-03. Обновление QR-кода мастера Telegram: подменяется
    # содержимое того же постоянного якоря шага; путь без htmx приземляется на
    # страницу мастера (D-11). Метка структурная — форма старта заново, по тому
    # же основанию, что у опроса и пароля неизвестной сессии (текст сменит план
    # 13-04).
    _PairCase(
        key=ACCOUNTS_CONNECT_TG_USER_REFRESH_QR,
        name="обновление QR-кода Telegram — неизвестная сессия",
        identity="user",
        arrange=_arrange_tg_refresh_qr_unknown_session,
        landing="/accounts/connect/tg_user",
        transport=FRAGMENT,
        fragment_mark='hx-post="/accounts/connect/tg_user/start-qr"',
    ),
    _PairCase(
        key=ACCOUNTS_CONNECT_TG_USER_REFRESH_QR,
        name="обновление QR-кода Telegram — нет сессии",
        identity="user",
        arrange=_arrange_tg_refresh_qr_without_session,
        landing="/login",
        transport=LOCATION,
    ),
    # Фаза 14, план 14-01. Вход страничной формой: ПЕРВЫЙ случай ветки FULL_LOAD.
    # Успех меняет личность и уходит полной загрузкой кабинета с cookie на том же
    # ответе (D-10).
    # ⚠️ ВЕТКА 422 (неверная пара, заблокированный) В РЕЕСТР НЕ ВХОДИТ, И ЭТО
    # ГРАНИЦА ОБХОДА, А НЕ ПРОПУСК: она отвечает 422 на обоих транспортах, а
    # половины пары ждут 302 и 204. Обе её стороны утверждены поимённо в
    # `tests/test_pages/test_auth_transport.py` — по той же границе, что записана
    # у случаев профиля и мастера MAX.
    _PairCase(
        key=AUTH_LOGIN_SUBMIT,
        name="вход — верный пароль",
        identity=ANONYMOUS,
        arrange=_arrange_login_success,
        landing="/dashboard",
        transport=FULL_LOAD,
        sets_session_cookie=True,
    ),
    # Фаза 14, план 14-02. Шаг адреса регистрации и повтор кода: ПЕРВЫЕ случаи
    # ветки SCREEN. Экран сменился — 200 на обоих транспортах (D-03), адреса у
    # экрана нет, поэтому `landing` пуст: сличать заголовок перехода не с чем.
    # ⚠️ ВЕТКА 422 (повтор раньше минуты) В РЕЕСТР НЕ ВХОДИТ, И ЭТО ГРАНИЦА
    # ОБХОДА, А НЕ ПРОПУСК: обе её стороны утверждены поимённо в
    # `tests/test_pages/test_auth_transport.py`. Занятый адрес 422 больше не даёт
    # (quick 261124-ei9): он приходит экраном кода — это случай ниже.
    _PairCase(
        key=AUTH_REGISTER_SEND_CODE,
        name="шаг адреса регистрации — код отправлен",
        identity=ANONYMOUS,
        arrange=_arrange_register_send_code,
        landing="",
        transport=SCREEN,
        fragment_mark='action="/register/verify"',
    ),
    _PairCase(
        key=AUTH_REGISTER_SEND_CODE,
        name="шаг адреса регистрации — адрес занят",
        identity=ANONYMOUS,
        arrange=_arrange_register_send_code_taken,
        landing="",
        transport=SCREEN,
        fragment_mark='action="/register/verify"',
    ),
    _PairCase(
        key=AUTH_REGISTER_SEND_CODE,
        name="шаг адреса регистрации — код уже отправлен",
        identity=ANONYMOUS,
        arrange=_arrange_register_code_already_sent,
        landing="",
        transport=SCREEN,
        fragment_mark="Если адрес подходит, письмо на него уже отправлено.",
    ),
    _PairCase(
        key=AUTH_REGISTER_RESEND_CODE,
        name="повтор кода регистрации — новый код",
        identity=ANONYMOUS,
        arrange=_arrange_register_resend_code,
        landing="",
        transport=SCREEN,
        fragment_mark="Если адрес подходит, мы отправили на него новое письмо.",
    ),
    _PairCase(
        key=AUTH_REGISTER_RESEND_CODE,
        name="повтор кода регистрации — устаревшая ссылка",
        identity=ANONYMOUS,
        arrange=_arrange_register_resend_stale_link,
        landing="",
        transport=SCREEN,
        fragment_mark='action="/register/send-code"',
    ),
    # Фаза 14, план 14-03. Подтверждение кода и завершение регистрации. Смена
    # экрана — ветка SCREEN (экран имени и пароля; возврат на начало при
    # устаревшей ссылке и при адресе, занятом к завершению, — 200 по критерию
    # D-03, RESEARCH Open Question 3). Успех завершения — ВТОРОЙ случай ветки
    # FULL_LOAD: полная загрузка кабинета с cookie на том же ответе (D-10).
    # ⚠️ ВЕТКА 422 (кода нет, истёк, исчерпан, неверный; короткий пароль) В
    # РЕЕСТР НЕ ВХОДИТ, И ЭТО ГРАНИЦА ОБХОДА, А НЕ ПРОПУСК: обе её стороны
    # утверждены поимённо в `tests/test_pages/test_auth_transport.py`.
    _PairCase(
        key=AUTH_REGISTER_VERIFY,
        name="подтверждение кода регистрации — верный код",
        identity=ANONYMOUS,
        arrange=_arrange_register_verify_right_code,
        landing="",
        transport=SCREEN,
        fragment_mark='action="/register/complete"',
    ),
    _PairCase(
        key=AUTH_REGISTER_VERIFY,
        name="подтверждение кода регистрации — устаревшая ссылка",
        identity=ANONYMOUS,
        arrange=_arrange_register_verify_stale_link,
        landing="",
        transport=SCREEN,
        fragment_mark='action="/register/send-code"',
    ),
    _PairCase(
        key=AUTH_REGISTER_COMPLETE,
        name="завершение регистрации — успех",
        identity=ANONYMOUS,
        arrange=_arrange_register_complete_success,
        landing="/dashboard",
        transport=FULL_LOAD,
        sets_session_cookie=True,
    ),
    _PairCase(
        key=AUTH_REGISTER_COMPLETE,
        name="завершение регистрации — устаревшая ссылка",
        identity=ANONYMOUS,
        arrange=_arrange_register_complete_stale_link,
        landing="",
        transport=SCREEN,
        fragment_mark='action="/register/send-code"',
    ),
    _PairCase(
        key=AUTH_REGISTER_COMPLETE,
        name="завершение регистрации — адрес занят",
        identity=ANONYMOUS,
        arrange=_arrange_register_complete_taken,
        landing="",
        transport=SCREEN,
        fragment_mark="Этот email уже зарегистрирован",
    ),
    # Фаза 14, план 14-04. Шаг адреса восстановления пароля и повтор кода
    # восстановления — ветка SCREEN: экран сменился, 200 на обоих транспортах
    # (D-03), адреса у экрана нет, `landing` пуст.
    # ⚠️ ВЕТКА 422 (повтор раньше минуты) В РЕЕСТР НЕ ВХОДИТ, И ЭТО ГРАНИЦА
    # ОБХОДА, А НЕ ПРОПУСК: обе её стороны утверждены поимённо в
    # `tests/test_pages/test_auth_transport.py`. Неизвестный адрес 422 больше не
    # даёт (quick 261124-ei9): он приходит экраном кода — это случай ниже.
    # ⚠️ ОТКАЗ ПОД ЧУЖОЙ ЛИЧНОСТЬЮ В РЕЕСТР ТОЖЕ НЕ ВХОДИТ: его половины (403 без
    # htmx; 204 и `HX-Location` на домашний экран с кодом отказа с ним)
    # утверждены правилом
    # `test_the_first_recovery_steps_are_refused_under_another_identity_on_both_transports`
    # там же — вместе с тем, что кода восстановления не заводится.
    _PairCase(
        key=AUTH_FORGOT_SEND_CODE,
        name="шаг адреса восстановления — код отправлен",
        identity=ANONYMOUS,
        arrange=_arrange_forgot_send_code,
        landing="",
        transport=SCREEN,
        fragment_mark='action="/forgot-password/verify"',
    ),
    _PairCase(
        key=AUTH_FORGOT_SEND_CODE,
        name="шаг адреса восстановления — адрес неизвестен",
        identity=ANONYMOUS,
        arrange=_arrange_forgot_send_code_unknown,
        landing="",
        transport=SCREEN,
        fragment_mark='action="/forgot-password/verify"',
    ),
    _PairCase(
        key=AUTH_FORGOT_RESEND_CODE,
        name="повтор кода восстановления — новый код",
        identity=ANONYMOUS,
        arrange=_arrange_forgot_resend_code,
        landing="",
        transport=SCREEN,
        fragment_mark="Если адрес подходит, мы отправили на него новое письмо.",
    ),
    _PairCase(
        key=AUTH_FORGOT_RESEND_CODE,
        name="повтор кода восстановления — устаревшая ссылка",
        identity=ANONYMOUS,
        arrange=_arrange_forgot_resend_stale_link,
        landing="",
        transport=SCREEN,
        fragment_mark='action="/forgot-password/send-code"',
    ),
    # Фаза 14, план 14-05. Подтверждение кода восстановления и новый пароль.
    # Смена экрана — ветка SCREEN (экран нового пароля; возврат на начало
    # восстановления при устаревшей ссылке и при исчезнувшем пользователе).
    # Успех нового пароля — ТРЕТИЙ случай ветки FULL_LOAD: полная загрузка
    # экрана входа с кодом исхода; cookie сессии он НЕ выдаёт (D-10).
    # ⚠️ ВЕТКА 422 (кода нет, истёк, исчерпан, неверный; короткий пароль) И
    # ОТКАЗ ПОД ЧУЖОЙ ЛИЧНОСТЬЮ В РЕЕСТР НЕ ВХОДЯТ, И ЭТО ГРАНИЦА ОБХОДА, А НЕ
    # ПРОПУСК: их стороны утверждены поимённо в
    # `tests/test_pages/test_auth_transport.py`.
    _PairCase(
        key=AUTH_FORGOT_VERIFY,
        name="подтверждение кода восстановления — верный код",
        identity=ANONYMOUS,
        arrange=_arrange_forgot_verify_right_code,
        landing="",
        transport=SCREEN,
        fragment_mark='action="/forgot-password/reset"',
    ),
    _PairCase(
        key=AUTH_FORGOT_VERIFY,
        name="подтверждение кода восстановления — устаревшая ссылка",
        identity=ANONYMOUS,
        arrange=_arrange_forgot_verify_stale_link,
        landing="",
        transport=SCREEN,
        fragment_mark='action="/forgot-password/send-code"',
    ),
    _PairCase(
        key=AUTH_FORGOT_RESET,
        name="новый пароль — успех",
        identity=ANONYMOUS,
        arrange=_arrange_forgot_reset_success,
        landing="/login?notice=" + notices.PASSWORD_RESET_DONE,
        transport=FULL_LOAD,
    ),
    _PairCase(
        key=AUTH_FORGOT_RESET,
        name="новый пароль — устаревшая ссылка",
        identity=ANONYMOUS,
        arrange=_arrange_forgot_reset_stale_link,
        landing="",
        transport=SCREEN,
        fragment_mark='action="/forgot-password/send-code"',
    ),
    _PairCase(
        key=AUTH_FORGOT_RESET,
        name="новый пароль — пользователь не найден",
        identity=ANONYMOUS,
        arrange=_arrange_forgot_reset_vanished_user,
        landing="",
        transport=SCREEN,
        fragment_mark="Пользователь не найден.",
    ),
    # Фаза 14, план 14-06. Возврат из-под чужой личности — ветка «действующего
    # лица нет»: человек уходит туда же, откуда пришёл, и НИ ОДНОГО токена ему
    # не выдаётся. Приземление лежит в ТОМ ЖЕ шелле, поэтому ветка `LOCATION`, а
    # не `FULL_LOAD`. Две остальные ветки и отказ по источнику в реестр не
    # входят — границы названы у посева.
    _PairCase(
        key=AUTH_STOP_IMPERSONATION,
        name="возврат из-под чужой личности — действующего лица нет",
        identity="user",
        arrange=_arrange_stop_impersonation_without_an_actor,
        landing="/dashboard",
        transport=LOCATION,
    ),
)

# ЛЕТОПИСЬ ЧИСЛА (каждое движение — запись, число ставится ПРОГОНОМ):
#   0 → 6, Фаза 11, план 11-01: реестр заведён — пять исходов правки расписания
#   в редакторе объявления и успех тумблера группы аккаунта.
#   6 → 7, Фаза 11, план 11-02: правка с идентификатором расписания вне колонки
#   (D-07) — та же ветка, что у отсутствующего расписания.
#   7 → 11, Фаза 11, план 11-03: четыре исхода переключения расписания — успех
#   в редакторе (фрагмент), значения вне области, расписания нет и строка
#   сводного списка (переход).
#   11 → 15, Фаза 11, план 11-05: четыре исхода СОЗДАНИЯ расписания — вставка в
#   непустой список (фрагмент), «было ноль», чужое объявление и недоступный
#   аккаунт (переход).
#   15 → 18, Фаза 11, план 11-06, задача 1: три исхода модуля ОБЪЯВЛЕНИЙ —
#   создание черновика автосохранением и правка своего (фрагмент), правка
#   несуществующего (переход).
#   18 → 19, Фаза 11, план 11-06, задача 2: правка с идентификатором объявления
#   вне колонки (D-07) — та же ветка, что у несуществующего объявления.
#   19 → 21, Фаза 11, план 11-09: два исхода СОХРАНЕНИЯ ЧАСОВОГО ПОЯСА —
#   успех (фрагмент формы настроек, несущий ВДОБАВОК внеполосный код исхода:
#   первый такой фрагмент вехи) и «нет сессии» (переход на экран входа).
#   ⚠️ ВЕТКА ОШИБКИ ПОЛЯ В ЭТОТ РЕЕСТР НЕ ВХОДИТ, И ЭТО ГРАНИЦА ОБХОДА, А НЕ
#   ПРОПУСК. Обход утверждает ЛИБО 200 с фрагментом, ЛИБО 204 с заголовком
#   перехода; ошибка заполнения отвечает 422 на ОБОИХ транспортах — третьей
#   формы ответа у обхода нет, и подогнать её под имеющиеся значило бы
#   утверждать не тот код. Обе её половины утверждены поимённо в
#   `tests/test_pages/test_profile.py`.
#   ПОСТАВЛЕНО ПРОГОНОМ: `случаев пар в реестре 21, объявлено 19`.
#   21 → 25, Фаза 11, план 11-12: четыре исхода БЛОКИРОВКИ ПОЛЬЗОВАТЕЛЯ ИЗ ЕГО
#   КАРТОЧКИ — успех (фрагмент блока действий с внеполосными бейджем и плиткой
#   доступа), пользователя нет, идентификатор вне колонки (D-07) и «нельзя
#   заблокировать себя» (переход).
#   ПОСТАВЛЕНО ПРОГОНОМ: `случаев пар в реестре 25, объявлено 21`.
#   25 → 28, Фаза 11, план 11-13: три исхода ВЫДАЧИ И СНЯТИЯ БЕСПЛАТНОГО
#   ДОСТУПА из карточки пользователя — успех (фрагмент блока действий с
#   внеполосными бейджем и плиткой доступа), «строки подписки нет» и
#   «пользователя нет» (переход).
#   ПОСТАВЛЕНО ПРОГОНОМ: `случаев пар в реестре 28, объявлено 25`.
#   28 → 33, Фаза 11, план 11-15: пять исходов ОФОРМЛЕНИЯ ДОСТУПА — успех
#   (ПЕРВЫЙ случай ветки EXTERNAL: 204 и заголовок увода на страницу ЮKassa) и
#   четыре перехода: платежи выключены, незакрытое намерение (настоящим вторым
#   нажатием через потолок PAY-01), сбой создания, нет сессии.
#   ПОСТАВЛЕНО ПРОГОНОМ: `случаев пар в реестре 33, объявлено 28`.
#   33 → 37, Фаза 11, план 11-16: четыре исхода ПОВТОРНОЙ СИНХРОНИЗАЦИИ ГРУПП
#   АККАУНТА — все переходом (действие навигационное, D-02): успех на экран
#   групп, аккаунта нет и аккаунт чужой (одна ветка, T-11-29) на `/accounts`,
#   нет сессии на `/login`.
#   ПОСТАВЛЕНО ПРОГОНОМ: `случаев пар в реестре 37, объявлено 33`.
#   37 → 40, Фаза 11, план 11-17: три исхода СИНХРОНИЗАЦИИ ГРУПП АККАУНТА — все
#   переходом (действие навигационное, D-02): успех и «синхронизация уже идёт»
#   на экран групп, аккаунта нет на `/accounts`. Освобождение внутрипроцессной
#   заявки на каждом выходе утверждено поведением в
#   `tests/test_routes/test_sync_groups.py`, а не здесь.
#   ПОСТАВЛЕНО ПРОГОНОМ: `случаев пар в реестре 40, объявлено 37`.
#   40 → 41, Фаза 11, план 11-17, задача 3: ПОВТОРНАЯ СИНХРОНИЗАЦИЯ с
#   идентификатором вне колонки (D-07) — ветка «аккаунта нет», переход на
#   `/accounts` на обоих транспортах, а не отказ валидации фреймворка.
#   ПОСТАВЛЕНО ПРОГОНОМ: `случаев пар в реестре 41, объявлено 40`.
#   41 → 43, Фаза 11, план 11-18: два исхода СТАРТА ПОДКЛЮЧЕНИЯ MAX — успех
#   (фрагмент контейнера шага мастера, метка — узел опроса статуса) и «нет
#   сессии» (переход на экран входа). Ветка пустого телефона отвечает 422 на
#   обоих транспортах и утверждена поимённо в
#   `tests/test_pages/test_max_connect_transport.py` — по границе обхода,
#   записанной у случаев профиля.
#   ПОСТАВЛЕНО ПРОГОНОМ: `случаев пар в реестре 43, объявлено 41`.
#   43 → 48, Фаза 11, план 11-19 (D-07): ПЯТЬ входов вне колонки — тумблер
#   группы (группа и аккаунт, переход на экран групп по `account_id` пути),
#   удаление группы (группа — фрагмент снятия, как у несуществующей при
#   непустой выдаче; аккаунт — переход) и повтор отправки (переход на
#   `/history`). Все пять до плана отвечали `422` фреймворка на обоих
#   транспортах.
#   ПОСТАВЛЕНО ПРОГОНОМ: `случаев пар в реестре 48, объявлено 43`.
#   48 → 50, Фаза 12, план 12-01: два исхода ЗАГРУЗКИ ВЛОЖЕНИЯ объявления —
#   запрос без файловых частей (фрагмент полосы: ответ фрагментом приезжает на
#   ВСЕ исходы работы, D-04) и «нет сессии» (переход на экран входа).
#   ⚠️ ПОЛОВИНА «ФАЙЛ ДОЕХАЛ» В ЭТОТ РЕЕСТР НЕ ВХОДИТ, И ЭТО ГРАНИЦА ОБХОДА, А
#   НЕ ПРОПУСК: обе половины шлют тело формы и составного запроса послать не
#   умеют. Обе её стороны утверждены поимённо в
#   `tests/test_pages/test_ads_image_upload.py` — по той же границе, что записана
#   у случаев профиля и мастера MAX.
#   ПОСТАВЛЕНО ПРОГОНОМ: `случаев пар в реестре 50, объявлено 48`.
#   50 → 54, Фаза 13, план 13-01: четыре исхода МАСТЕРА TELEGRAM ПО QR — старт
#   (фрагмент шага ожидания, метка — расписание опроса) и старт без сессии
#   (переход на экран входа); опрос НЕИЗВЕСТНОЙ сессии (фрагмент шага ошибки,
#   метка — форма старта заново) и опрос без сессии (переход на экран входа).
#   ⚠️ ВЕТКА ОЖИДАНИЯ ОПРОСА В РЕЕСТР НЕ ВХОДИТ, И ЭТО ГРАНИЦА ФОРМЫ, А НЕ
#   ПРОПУСК (RESEARCH §Pitfall 7): она отвечает 204 без тела, а половина
#   фрагмента ждёт 200. Её ответ утверждён поимённо трасером в
#   `tests/test_routes/test_tg_user_auth.py`.
#   ПОСТАВЛЕНО ПРОГОНОМ (Фаза 13, план 13-01): `случаев пар в реестре 54,
#   объявлено 50`.
#   54 → 56, Фаза 13, план 13-02: два исхода ПОДТВЕРЖДЕНИЯ ПАРОЛЯ 2FA мастера
#   Telegram — неизвестная сессия (фрагмент шага ошибки, метка — форма старта
#   заново) и «нет сессии» (переход на экран входа).
#   ⚠️ ВЕТКА НЕВЕРНОГО И ПУСТОГО ПАРОЛЯ В РЕЕСТР НЕ ВХОДИТ, И ЭТО ГРАНИЦА
#   ОБХОДА, А НЕ ПРОПУСК: она отвечает 422 на обоих транспортах, а половины пары
#   ждут 200 и 302. Обе её стороны утверждены поимённо в
#   `tests/test_routes/test_tg_user_auth.py` — по той же границе, что записана у
#   случаев профиля и мастера MAX.
#   ПОСТАВЛЕНО ПРОГОНОМ (Фаза 13, план 13-02): `случаев пар в реестре 56,
#   объявлено 54`.
#   56 → 58, Фаза 13, план 13-03: два исхода ОБНОВЛЕНИЯ QR-КОДА мастера
#   Telegram — неизвестная сессия (фрагмент шага ошибки, метка — форма старта
#   заново) и «нет сессии» (переход на экран входа).
#   ⚠️ ВЕТКА УСПЕХА В РЕЕСТР НЕ ВХОДИТ, И ЭТО ГРАНИЦА ПОСЕВА, А НЕ ПРОПУСК: ей
#   нужна живая сессия в памяти процесса с объектом кода Telethon. Её ответ
#   (новый QR и ровно один опросчик) утверждён поимённо сквозным правилом
#   `test_refreshing_an_expired_code_resumes_polling` в
#   `tests/test_routes/test_tg_user_auth.py`.
#   ПОСТАВЛЕНО ПРОГОНОМ (Фаза 13, план 13-03): `случаев пар в реестре 58,
#   объявлено 56`.
#   58 → 59, Фаза 14, план 14-01: успех ВХОДА страничной формой — первый случай
#   ветки FULL_LOAD (204 и заголовок полной перезагрузки на кабинет) и первый
#   случай, утверждающий cookie сессии на обеих половинах (D-10); личность —
#   аноним.
#   ⚠️ ВЕТКА 422 ВХОДА В РЕЕСТР НЕ ВХОДИТ, И ЭТО ГРАНИЦА ОБХОДА, А НЕ ПРОПУСК:
#   обе её стороны утверждены поимённо в `tests/test_pages/test_auth_transport.py`.
#   ПОСТАВЛЕНО ПРОГОНОМ (Фаза 14, план 14-01): `случаев пар в реестре 59,
#   объявлено 58` / `assert 59 == 58`.
#   59 → 63, Фаза 14, план 14-02: четыре исхода РЕГИСТРАЦИИ — ПЕРВЫЕ случаи
#   ветки SCREEN (200 и экран шага на обоих транспортах): шаг адреса — код
#   отправлен и «код уже отправлен»; повтор кода — новый код и устаревшая
#   ссылка (экран начала регистрации). Личность — аноним.
#   ⚠️ ВЕТКА 422 (занятый адрес; повтор раньше минуты) В РЕЕСТР НЕ ВХОДИТ, И ЭТО
#   ГРАНИЦА ОБХОДА, А НЕ ПРОПУСК: обе её стороны утверждены поимённо в
#   `tests/test_pages/test_auth_transport.py`.
#   ПОСТАВЛЕНО ПРОГОНОМ (Фаза 14, план 14-02): `случаев пар в реестре 63,
#   объявлено 59` / `assert 63 == 59`.
#   63 → 68, Фаза 14, план 14-03: пять исходов РЕГИСТРАЦИИ. Подтверждение кода —
#   верный код (экран имени и пароля) и устаревшая ссылка (экран начала);
#   завершение — успех (ВТОРОЙ случай ветки FULL_LOAD: 204 и заголовок полной
#   перезагрузки на кабинет, cookie на обеих половинах), устаревшая ссылка и
#   адрес, занятый к завершению (оба — экран начала, 200 по критерию D-03).
#   Личность — аноним. Посевы верного кода и успеха завершения берут СВОЙ адрес
#   на каждую половину: вторая на том же адресе нашла бы код подтверждённым или
#   адрес занятым.
#   ⚠️ ВЕТКА 422 (код; короткий пароль) В РЕЕСТР НЕ ВХОДИТ, И ЭТО ГРАНИЦА
#   ОБХОДА, А НЕ ПРОПУСК: обе её стороны утверждены поимённо в
#   `tests/test_pages/test_auth_transport.py`.
#   ПОСТАВЛЕНО ПРОГОНОМ (Фаза 14, план 14-03): `случаев пар в реестре 68,
#   объявлено 63` / `assert 68 == 63`.
#   68 → 71, Фаза 14, план 14-04: три исхода ВОССТАНОВЛЕНИЯ ПАРОЛЯ, ветка
#   SCREEN (200 и экран шага на обоих транспортах): шаг адреса — код отправлен;
#   повтор кода — новый код и устаревшая ссылка (экран начала восстановления).
#   Личность — аноним. Посев шага адреса заводит пользователя на СВОЙ адрес
#   каждой половины: вторая на том же адресе попала бы в минуту между кодами.
#   ⚠️ ВЕТКА 422 (неизвестный адрес; повтор раньше минуты) И ОТКАЗ ПОД ЧУЖОЙ
#   ЛИЧНОСТЬЮ В РЕЕСТР НЕ ВХОДЯТ, И ЭТО ГРАНИЦА ОБХОДА, А НЕ ПРОПУСК: их стороны
#   утверждены поимённо в `tests/test_pages/test_auth_transport.py`.
#   ПОСТАВЛЕНО ПРОГОНОМ (Фаза 14, план 14-04): `случаев пар в реестре 71,
#   объявлено 68. Поставьте число ПРОГОНОМ этого отказа`.
#   71 → 76, Фаза 14, план 14-05: пять исходов ВОССТАНОВЛЕНИЯ ПАРОЛЯ.
#   Подтверждение кода — верный код (экран нового пароля) и устаревшая ссылка
#   (экран начала восстановления); новый пароль — успех (ТРЕТИЙ случай ветки
#   FULL_LOAD: 204 и заголовок полной перезагрузки на экран входа с кодом исхода,
#   cookie сессии НЕ выдаётся), устаревшая ссылка и исчезнувший пользователь (оба
#   — экран начала, 200 по критерию D-03). Личность — аноним. Посевы верного кода
#   и успеха берут СВОЙ адрес на каждую половину: вторая на том же адресе нашла
#   бы код подтверждённым.
#   ⚠️ ВЕТКА 422 (код; короткий пароль) И ОТКАЗ ПОД ЧУЖОЙ ЛИЧНОСТЬЮ В РЕЕСТР НЕ
#   ВХОДЯТ, И ЭТО ГРАНИЦА ОБХОДА, А НЕ ПРОПУСК: их стороны утверждены поимённо в
#   `tests/test_pages/test_auth_transport.py`.
#   ПОСТАВЛЕНО ПРОГОНОМ (Фаза 14, план 14-05): `случаев пар в реестре 76,
#   объявлено 71. Поставьте число ПРОГОНОМ этого отказа`.
#
#   76 → 77, Фаза 14, план 14-06: ОДИН случай ВОЗВРАТА ИЗ-ПОД ЧУЖОЙ ЛИЧНОСТИ —
#   ветка «действующего лица нет» (`LOCATION`, приземление в кабинете, токена не
#   выдаётся). Личность — обычный пользователь, посев пуст: ветка тем и
#   определяется, что действующего лица у предъявителя НЕТ.
#   ⚠️ ОДИН СЛУЧАЙ НА ТРИ ВЕТКИ И ОТКАЗ — ЭТО ГРАНИЦА ОБХОДА, А НЕ ПРОПУСК, и
#   названа она у посева поимённо: успех и закрытое действующее лицо требуют
#   cookie ИМПЕРСОНАЦИИ, которой у обхода нет, и утверждены ТРОЙНЫМИ парами в
#   `tests/test_pages/test_impersonation.py`; отказ по источнику отвечает голым
#   403 на ОБОИХ транспортах (D-01), а третьей формы ответа у обхода нет.
#   ⚠️ ЭТИМ СЛУЧАЕМ ЗАКРЫТ ВЕСЬ ДЕСЯТОК ФАЗЫ: у каждого из десяти переведённых
#   обработчиков авторизации есть пара, и `test_every_converted_handler_has_a_pair`
#   это утверждает замером, а не перечнем.
#   ПОСТАВЛЕНО ПРОГОНОМ: `случаев пар в реестре 77, объявлено 76. Поставьте
#   число ПРОГОНОМ этого отказа`.
#
#   77 → 79, Фаза 18, план 18-02: ДВА случая ручной правки номера аккаунта
#   (`account_phone_save`) — «успех» (`FRAGMENT`, приземление с кодом исхода и
#   якорем поля) и «аккаунта нет» (`LOCATION`, приземление на список аккаунтов).
#   ⚠️ Остальные ветки обработчика — чужой источник (403), 422 с эхом, очистка,
#   поле без значения — в реестр пар НЕ ВХОДЯТ, и это граница обхода, а не пропуск:
#   их утверждает `tests/test_pages/test_account_phone_form.py` поимённо.
#   ПОСТАВЛЕНО ПРОГОНОМ: `случаев пар в реестре 79, объявлено 77`.
#
#   79 → 80, quick 261124-ei9: ОДИН случай шага адреса восстановления — «адрес
#   неизвестен» (`SCREEN`, экран кода, 200 на обоих транспортах). Прежде такой
#   адрес давал 422 и в реестр не входил; шаги отправки кода больше не различают
#   адреса, и неизвестный приезжает тем же экраном кода, что и известный.
#   Посев НЕ заводит пользователя и берёт СВОЙ адрес на каждую половину.
#   ПОСТАВЛЕНО ПРОГОНОМ: `случаев пар в реестре 80, объявлено 79`.
#
#   80 → 81, quick 261124-ei9: ОДИН случай шага адреса регистрации — «адрес
#   занят» (`SCREEN`, экран кода, 200 на обоих транспортах). Прежде такой адрес
#   давал 422 и в реестр не входил; шаги отправки кода больше не различают
#   адреса. Посев заводит пользователя на СВОЙ адрес каждой половины.
#   ПОСТАВЛЕНО ПРОГОНОМ: `случаев пар в реестре 81, объявлено 80`.
POST_PAIR_CASES_DECLARED = 82


def _case_id(case: _PairCase) -> str:
    return f"{case.handler}-{case.name}"


def _sets_session_cookie(response) -> bool:
    """Выставил ли ответ cookie сессии с НЕПУСТЫМ значением (Фаза 14, план 14-01)."""
    for raw in response.headers.get_list("set-cookie"):
        name, _, rest = raw.partition("=")
        if name.strip() == "access_token" and rest.partition(";")[0].strip():
            return True
    return False


async def _landing_args(
    case: _PairCase, db: AsyncSession, arranged: _Arranged
) -> dict:
    """Подстановки адреса приземления, добранные ПОСЛЕ запроса, если случай просит.

    Случай без `resolve_after` отдаёт подстановки посева неизменными — то есть
    одиннадцать прежних записей проходят этот помощник байт-в-байт тем же
    словарём, каким пользовались до него.
    """
    if case.resolve_after is None:
        return arranged.landing_args
    return {**arranged.landing_args, **await case.resolve_after(db, arranged)}


# =============================================================================
# ОБХОД: обе половины пары
# =============================================================================


@pytest.mark.parametrize("case", POST_PAIR_CASES, ids=_case_id)
@pytest.mark.asyncio
async def test_every_pair_case_answers_both_transports(
    case: _PairCase, client: AsyncClient, db_session: AsyncSession, test_settings
):
    """Без признака — 302 на адрес посимвольно; с признаком — форма по ветке."""
    if case.identity == ANONYMOUS:
        client.cookies.clear()
    else:
        await _identify(client, case.identity, test_settings)

    degraded = await case.arrange(client, db_session, test_settings, case.identity)
    with degraded.context():
        without = await client.post(
            degraded.url, data=degraded.data, follow_redirects=False
        )
    # Подстановки добираются ПОСЛЕ запроса: у создающего действия строки, чей
    # идентификатор называет адрес, до запроса не существует (см. `_PairCase`).
    expected = case.landing.format(**await _landing_args(case, db_session, degraded))
    # ⚠️ Фаза 14, план 14-02: утверждение 302 перенесено ВНУТРЬ ветвей, ждущих
    # перенаправления, — прежние случаи проходят его байт-в-байт тем же путём.
    # Смена экрана перенаправления не ждёт: без признака htmx она отвечает 200 и
    # страницей следующего экрана (D-03, RESEARCH Находка 1).
    if case.transport is SCREEN:
        assert without.status_code == 200, (
            f"{case.name}: путь деградации смены экрана ответил "
            f"{without.status_code} вместо 200 — токен шага потерялся бы на "
            "перенаправлении"
        )
        assert DOCUMENT_MARK in without.text, (
            f"{case.name}: путь деградации получил не страницу"
        )
        assert case.fragment_mark in without.text, (
            f"{case.name}: на странице следующего экрана нет метки {case.fragment_mark!r}"
        )
    else:
        assert without.status_code == 302, (
            f"{case.name}: путь деградации ответил {without.status_code} вместо 302"
        )
        assert without.headers["location"] == expected, (
            f"{case.name}: адрес деградации {without.headers['location']!r} не совпал "
            f"с ожидаемым {expected!r} ПОСИМВОЛЬНО"
        )
    if case.sets_session_cookie:
        assert _sets_session_cookie(without), (
            f"{case.name}: путь деградации не выдал cookie сессии"
        )

    if case.identity == ANONYMOUS:
        client.cookies.clear()
    arranged = await case.arrange(client, db_session, test_settings, case.identity)
    with arranged.context():
        with_layer = await client.post(
            arranged.url,
            data=arranged.data,
            headers=HTMX_HEADERS,
            follow_redirects=True,
        )
    landing_args = await _landing_args(case, db_session, arranged)
    expected = case.landing.format(**landing_args)

    assert DOCUMENT_MARK not in with_layer.text, (
        f"{case.name}: слою письма приехал ЦЕЛЫЙ ДОКУМЕНТ — обработчик ответил "
        "перенаправлением, и клиент прошёл по нему прозрачно"
    )

    if case.transport is FRAGMENT:
        assert with_layer.status_code == 200, (
            f"{case.name}: фрагментный путь ответил {with_layer.status_code} вместо 200"
        )
        mark = case.fragment_mark.format(**landing_args)
        assert mark in with_layer.text, (
            f"{case.name}: во фрагменте нет метки {mark!r}"
        )
        return

    if case.transport is SCREEN:
        assert with_layer.status_code == 200, (
            f"{case.name}: смена экрана на htmx ответила {with_layer.status_code} "
            "вместо 200"
        )
        assert case.fragment_mark in with_layer.text, (
            f"{case.name}: во фрагменте экрана нет метки {case.fragment_mark!r}"
        )
        assert with_layer.text.lstrip().startswith("<title>"), (
            f"{case.name}: первый узел фрагмента экрана — не `<title>`: вкладка не "
            "сменит заголовок"
        )
        return

    if case.transport is LOCATION:
        assert with_layer.status_code == 204, (
            f"{case.name}: слою письма ответили {with_layer.status_code} вместо 204"
        )
        assert with_layer.headers.get("HX-Location") == expected, (
            f"{case.name}: заголовок перехода {with_layer.headers.get('HX-Location')!r} "
            f"не совпал с адресом деградации {expected!r}"
        )
        assert with_layer.content == b"", f"{case.name}: у ответа 204 появилось тело"
        return

    if case.transport is FULL_LOAD:
        # Фаза 14, план 14-01 (D-10). Утверждается САМ заголовок и cookie на ЭТОМ
        # ответе: заголовок без cookie — вход, молча не состоявшийся (Landmine
        # CONTEXT), а 204 без заголовка — экран, который никуда не ушёл.
        assert with_layer.status_code == 204, (
            f"{case.name}: слою письма ответили {with_layer.status_code} вместо 204"
        )
        assert with_layer.headers.get("HX-Redirect") == expected, (
            f"{case.name}: заголовок полной перезагрузки "
            f"{with_layer.headers.get('HX-Redirect')!r} не совпал с адресом "
            f"деградации {expected!r} ПОСИМВОЛЬНО"
        )
        assert "HX-Location" not in with_layer.headers, (
            f"{case.name}: ответ несёт заголовок частичного перехода — смена "
            "личности уехала бы XHR-подменой"
        )
        assert with_layer.content == b"", f"{case.name}: у ответа 204 появилось тело"
        if case.sets_session_cookie:
            assert _sets_session_cookie(with_layer), (
                f"{case.name}: cookie сессии не стоит на ответе 204 — браузер уйдёт "
                "по заголовку, а вход не состоится"
            )
        return

    assert case.transport is EXTERNAL, f"{case.name}: неизвестная ветка {case.transport!r}"
    # ⚠️ ВЕТКА ПОЛУЧИЛА ПРЕДМЕТ ПЛАНОМ 11-15 И ВМЕСТЕ С НИМ — УТВЕРЖДЕНИЕ ОБ
    # ОТСУТСТВИИ `HX-Location`. Слой письма читает его ПЕРВЫМ (Находка A): ответ с
    # обоими заголовками ушёл бы межсайтовым XHR, и `selfRequestsOnly` молча
    # оставил бы человека на месте при заведённом платеже.
    assert with_layer.status_code == 204, (
        f"{case.name}: слою письма ответили {with_layer.status_code} вместо 204"
    )
    assert with_layer.headers.get("HX-Redirect") == expected, (
        f"{case.name}: заголовок внешнего перехода "
        f"{with_layer.headers.get('HX-Redirect')!r} не совпал с адресом "
        f"деградации {expected!r} ПОСИМВОЛЬНО"
    )
    assert "HX-Location" not in with_layer.headers, (
        f"{case.name}: ответ несёт ОБА заголовка перехода — слой письма уйдёт по "
        "HX-Location, и межсайтовый XHR будет заблокирован"
    )
    assert with_layer.content == b"", f"{case.name}: у ответа 204 появилось тело"


# =============================================================================
# ЧИСЛО И ЗАМЫКАНИЕ
# =============================================================================


def test_the_number_of_pair_cases_is_the_declared_one():
    """Длина реестра равна объявленному числу; пустой реестр краснит."""
    assert POST_PAIR_CASES, "реестр пар пуст — обход вакуумно зелен"
    assert len(POST_PAIR_CASES) == POST_PAIR_CASES_DECLARED, (
        f"случаев пар в реестре {len(POST_PAIR_CASES)}, объявлено "
        f"{POST_PAIR_CASES_DECLARED}. Поставьте число ПРОГОНОМ этого отказа"
    )
    ids = [_case_id(case) for case in POST_PAIR_CASES]
    assert len(set(ids)) == len(ids), "два случая названы одинаково"


def _closure_complaints(
    cases: tuple[_PairCase, ...], sources: dict[str, str] | None = None
) -> list[str]:
    """Переведённые POST-обработчики, у которых нет НИ ОДНОГО случая пары.

    Реестр приходит параметром, чтобы контроль ниже проверял ТУ ЖЕ проверку, а не
    её вторую копию.
    """
    handlers = _post_handlers(_pages_sources() if sources is None else sources)
    converted = {key for key, handler in handlers.items() if handler.calls_respond}
    return sorted(converted - _covered(cases))


def _covered(cases: tuple[_PairCase, ...]) -> set[str]:
    """Обработчики, у которых пара ЕСТЬ: ключи этого реестра и реестра Фазы 10.

    Одно определение на замыкание и на обход утверждений 302 (план 11-20): две
    копии множества «покрытых» разошлись бы молча, и обход признавал бы пару,
    которой замыкание не видит.
    """
    return {case.key for case in cases} | {
        route.key for route in CONFIRMED_DELETE_ROUTES
    }


def test_every_converted_handler_has_a_pair():
    """ЗАМЫКАНИЕ: каждый обработчик на слое ответа имеет хотя бы одну пару."""
    complaints = _closure_complaints(POST_PAIR_CASES)
    assert not complaints, (
        "обработчики идут через слой ответа, но пары транспортов у них нет ни в "
        "реестре `POST_PAIR_CASES`, ни в `CONFIRMED_DELETE_ROUTES`:\n  "
        + "\n  ".join(complaints)
    )


def test_control_a_handler_without_a_case_reddens_the_closure():
    """Отрицательный контроль: реестр без правки расписания — замыкание называет её."""
    stripped = tuple(case for case in POST_PAIR_CASES if case.key != SCHEDULES_UPDATE)
    assert len(stripped) < len(POST_PAIR_CASES), "контроль ничего не снял"
    assert SCHEDULES_UPDATE in _closure_complaints(stripped), (
        "замыкание не заметило обработчика без единого случая — правило вакуумно"
    )


# =============================================================================
# ОБХОД УТВЕРЖДЕНИЙ 302 (Фаза 11, план 11-20, D-14)
# =============================================================================
#
# ЗАЧЕМ ОБХОД ПОВЕРХ ЗАМЫКАНИЯ. Замыкание выше говорит «у обработчика есть хотя бы
# одна пара». Оно молчит о том, что в суите стоят утверждения 302 о том же
# обработчике, и о том, у какого обработчика такие утверждения есть, а пары нет:
# обработчик мог бы попасть в множество переведённых мимо обхода `respond`
# (псевдоним импорта — названная граница гейтов), а утверждения 302 о нём остались
# бы стеречь путь деградации без второй половины. Обход читает дерево `tests/`
# РАЗБОРОМ, приписывает каждое утверждение `status_code == 302` о POST-запросе
# обработчику по ТАБЛИЦЕ МАРШРУТОВ ПРИЛОЖЕНИЯ и требует пары у каждого
# переведённого.
#
# ВСЕЛЕННАЯ (D-14). Утверждения `status_code == 302` на POST-запросах к
# POST-обработчикам `app/pages/`, идущим через `respond()`. Вне её: редиректы
# GET-страниц (вход, гейт доступа) и обработчики, ещё стоящие в
# `NOT_YET_CONVERTED`. ⚠️ ОБРАБОТЧИКИ ФАЗ 13–14 ВОЙДУТ В СЧЁТ САМИ, покидая
# перечень: правило числа покраснеет — это ДВИЖЕНИЕ, а не регрессия, и число
# ставится прогоном его отказа.
#
# ⚠️ НЕРАЗОБРАННОЕ НЕ ВЫПАДАЕТ МОЛЧА. Утверждение, чей запрос обход не приписал
# маршруту (адрес собран выражением, статус снят кортежем, ответ лежит в словаре),
# не исчезает из охвата: оно либо названо в `UNATTRIBUTED_302_ASSERTIONS` с
# обработчиками, которые называет читатель, либо краснит правило пар поимённо.


_PLACEHOLDER = "{}"
_FORMAT_FIELD = re.compile(r"\{[^{}]*\}")
_OTHER_METHODS = frozenset({"get", "put", "patch", "delete", "head", "options"})
_RESOLUTION_DEPTH = 6
_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


@dataclass(frozen=True)
class _Scope:
    """Функция и её окружение: объемлющая функция и имена модуля."""

    function: ast.AST
    parent: "_Scope | None"
    module: dict[str, ast.AST]
    # Параметры помощника, связанные аргументами вызова, — с областью вызывающего.
    arguments: tuple[tuple[str, ast.AST, "_Scope"], ...] = ()


@dataclass(frozen=True)
class _Request:
    """Что выражение отправляет: POST (с формой адреса), иной метод или неизвестно."""

    kind: str  # "post" | "other" | "unresolved"
    shape: str | None = None
    reason: str | None = None


def _own_nodes(function: ast.AST):
    """Узлы тела функции БЕЗ тел вложенных функций (сами объявления отдаются)."""
    stack = list(ast.iter_child_nodes(function))
    while stack:
        node = stack.pop()
        yield node
        if isinstance(node, (*_FUNCTIONS, ast.Lambda, ast.ClassDef)):
            continue
        stack.extend(ast.iter_child_nodes(node))


def _module_names(tree: ast.Module) -> dict[str, ast.AST]:
    """Имена верхнего уровня модуля: объявления функций и значения присваиваний."""
    names: dict[str, ast.AST] = {}
    for node in tree.body:
        if isinstance(node, _FUNCTIONS):
            names[node.name] = node
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    names[target.id] = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            if node.value is not None:
                names[node.target.id] = node.value
    return names


def _function_scopes(tree: ast.Module) -> list[_Scope]:
    module = _module_names(tree)
    scopes: list[_Scope] = []

    def visit(node: ast.AST, parent: _Scope | None) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, _FUNCTIONS):
                scope = _Scope(child, parent, module)
                scopes.append(scope)
                visit(child, scope)
            else:
                visit(child, parent)

    visit(tree, None)
    return scopes


def _lookup(
    name: str, scope: _Scope, line: int | None, *, module_level: bool = True
) -> tuple[ast.AST, _Scope] | None:
    """Последняя привязка имени до строки: своя функция → объемлющие → модуль.

    Отдаётся значение присваивания или объявление функции вместе с областью, в
    которой его выражение читается дальше.
    """
    current: _Scope | None = scope
    bound_line = line
    while current is not None:
        found: tuple[int, ast.AST, _Scope] | None = None
        for node in _own_nodes(current.function):
            if isinstance(node, _FUNCTIONS) and node.name == name:
                candidate = (node.lineno, node, _Scope(node, current, current.module))
            elif isinstance(node, ast.Assign) and any(
                isinstance(target, ast.Name) and target.id == name
                for target in node.targets
            ):
                candidate = (node.lineno, node.value, current)
            else:
                continue
            if bound_line is not None and candidate[0] >= bound_line:
                continue
            if found is None or candidate[0] >= found[0]:
                found = candidate
        if found is not None:
            return found[1], found[2]
        for parameter, argument, caller in current.arguments:
            if parameter == name:
                return argument, caller
        current, bound_line = current.parent, None

    if not module_level or name not in scope.module:
        return None
    value = scope.module[name]
    if isinstance(value, _FUNCTIONS):
        return value, _Scope(value, None, scope.module)
    # Значение верхнего уровня читается в области БЕЗ локальных имён.
    return value, _Scope(ast.Module(body=[], type_ignores=[]), None, scope.module)


def _called(
    function: ast.AST, call: ast.Call, definition: _Scope, caller: _Scope
) -> _Scope:
    """Область помощника, чьи параметры связаны аргументами ЭТОГО вызова.

    Помощник вида `_post(client, "/billing/subscribe", …)` отдаёт адрес
    параметром: без связывания обход видел бы у него «адрес собран выражением» и
    терял бы утверждение, которое прочесть можно.
    """
    parameters = [argument.arg for argument in (*function.args.posonlyargs, *function.args.args)]
    bound = [
        (parameter, argument, caller)
        for parameter, argument in zip(parameters, call.args)
        if not isinstance(argument, ast.Starred)
    ]
    bound += [
        (keyword.arg, keyword.value, caller)
        for keyword in call.keywords
        if keyword.arg is not None
    ]
    return _Scope(function, definition.parent, definition.module, tuple(bound))


def _returns(function: ast.AST) -> list[ast.Return]:
    return [
        node
        for node in _own_nodes(function)
        if isinstance(node, ast.Return) and node.value is not None
    ]


def _normalized(address: str) -> str:
    return address.split("?", 1)[0].split("#", 1)[0]


def _shape(node: ast.AST, scope: _Scope, line: int, depth: int = 0) -> str | None:
    """Форма адреса: литералы как есть, подстановки — местозаполнитель `{}`."""
    if depth > _RESOLUTION_DEPTH:
        return None
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return _normalized(_FORMAT_FIELD.sub(_PLACEHOLDER, node.value))
    if isinstance(node, ast.JoinedStr):
        joined = "".join(
            part.value if isinstance(part, ast.Constant) else _PLACEHOLDER
            for part in node.values
        )
        return _normalized(joined)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        left = _shape(node.left, scope, line, depth + 1)
        right = _shape(node.right, scope, line, depth + 1)
        return None if left is None or right is None else _normalized(left + right)
    if isinstance(node, ast.Name):
        bound = _lookup(node.id, scope, line)
        if bound is None or isinstance(bound[0], _FUNCTIONS):
            return None
        value, inner = bound
        return _shape(value, inner, getattr(value, "lineno", line) + 1, depth + 1)
    if isinstance(node, ast.Call):
        func = node.func
        if isinstance(func, ast.Attribute) and func.attr == "format":
            return _shape(func.value, scope, line, depth + 1)
        if isinstance(func, ast.Name):
            bound = _lookup(func.id, scope, line)
            if bound is None or not isinstance(bound[0], _FUNCTIONS):
                return None
            inner = _called(bound[0], node, bound[1], scope)
            shapes = {
                _shape(ret.value, inner, ret.lineno, depth + 1)
                for ret in _returns(bound[0])
            }
            if len(shapes) == 1:
                return shapes.pop()
    return None


def _request(expr: ast.AST, scope: _Scope, line: int, depth: int = 0) -> _Request:
    """Какой запрос отправляет выражение — с разбором помощников по их `return`."""
    if depth > _RESOLUTION_DEPTH:
        return _Request("unresolved", reason="глубина разбора помощников исчерпана")
    if isinstance(expr, ast.Await):
        expr = expr.value
    if not isinstance(expr, ast.Call):
        return _Request("unresolved", reason="ответ связан не вызовом")

    func = expr.func
    if isinstance(func, ast.Attribute):
        if func.attr in _OTHER_METHODS:
            return _Request("other")
        if func.attr != "post":
            return _Request("unresolved", reason=f"вызов метода `{func.attr}`")
        address = expr.args[0] if expr.args else next(
            (keyword.value for keyword in expr.keywords if keyword.arg == "url"), None
        )
        if address is None:
            return _Request("unresolved", reason="у POST нет адреса")
        shape = _shape(address, scope, expr.lineno)
        if shape is None:
            return _Request("unresolved", reason="адрес POST собран выражением")
        return _Request("post", shape=shape)

    if not isinstance(func, ast.Name):
        return _Request("unresolved", reason="вызов не по имени")
    bound = _lookup(func.id, scope, line)
    if bound is None or not isinstance(bound[0], _FUNCTIONS):
        return _Request("unresolved", reason=f"вызов `{func.id}` вне модуля")
    inner = _called(bound[0], expr, bound[1], scope)
    outcomes = {
        _request(ret.value, inner, ret.lineno, depth + 1)
        for ret in _returns(bound[0])
    }
    if not outcomes:
        return _Request("unresolved", reason=f"помощник `{func.id}` ничего не возвращает")
    if len(outcomes) == 1:
        return outcomes.pop()
    return _Request("unresolved", reason=f"помощник `{func.id}` отвечает разными запросами")


def _segment_matches(address: str, route: str) -> int | None:
    """Посегментное сличение формы адреса с путём маршрута; число «угаданных» сегментов."""
    left = address.strip("/").split("/")
    right = route.strip("/").split("/")
    if len(left) != len(right):
        return None
    guessed = 0
    for given, declared in zip(left, right):
        parameter = declared.startswith("{") and declared.endswith("}")
        if _PLACEHOLDER in given:
            if not parameter:
                return None
            continue
        if parameter:
            guessed += 1
        elif given != declared:
            return None
    return guessed


def _route_of(
    shape: str, route_table: tuple[tuple[str, str], ...]
) -> tuple[str | None, str | None]:
    candidates = sorted(
        (guessed, key)
        for path, key in route_table
        if (guessed := _segment_matches(shape, path)) is not None
    )
    if not candidates:
        return None, f"адрес `{shape}` не совпал ни с одним POST-маршрутом"
    best = {key for guessed, key in candidates if guessed == candidates[0][0]}
    if len(best) > 1:
        return None, f"адрес `{shape}` совпал с несколькими маршрутами: {sorted(best)}"
    return best.pop(), None


def _302_subjects(test: ast.AST):
    """Подлежащие сравнений `<x>.status_code == 302` (и голого `status_code == 302`)."""
    if isinstance(test, ast.BoolOp):
        for value in test.values:
            yield from _302_subjects(value)
        return
    if not (
        isinstance(test, ast.Compare)
        and len(test.ops) == 1
        and isinstance(test.ops[0], ast.Eq)
        and isinstance(test.comparators[0], ast.Constant)
        and type(test.comparators[0].value) is int
        and test.comparators[0].value == 302
    ):
        return
    left = test.left
    if isinstance(left, ast.Attribute) and left.attr == "status_code":
        yield left.value
    elif isinstance(left, ast.Name) and left.id == "status_code":
        yield None


def _post_302_assertions(
    tests_root: Path,
    route_table: tuple[tuple[str, str], ...],
    *,
    exclude: frozenset[str] = frozenset(),
) -> "_Traversal":
    """Каждое утверждение 302 дерева тестов, отнесённое к POST либо не разобранное.

    Подлежащее утверждения — имя, связанное ПОСЛЕДНИМ предшествующим
    присваиванием в своей функции (или объемлющей). Связь с иным методом (`get`
    и соседи) выводит утверждение из записей; POST приписывается маршруту
    таблицы; всё, что обход прочесть не смог, остаётся записью без обработчика —
    с причиной, а не выпадает.
    """
    base = tests_root.parent
    visited = 0
    records: list[_Post302] = []

    for path in sorted(tests_root.rglob("*.py")):
        relative = path.relative_to(base).as_posix()
        if relative in exclude:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=relative)
        for scope in _function_scopes(tree):
            asserts = sorted(
                (node for node in _own_nodes(scope.function) if isinstance(node, ast.Assert)),
                key=lambda node: (node.lineno, node.col_offset),
            )
            for node in asserts:
                for subject in _302_subjects(node.test):
                    visited += 1

                    def unresolved(reason: str) -> _Post302:
                        return _Post302(relative, node.lineno, scope.function.name, None, reason)

                    if not isinstance(subject, ast.Name):
                        records.append(unresolved("статус снят не с именованного ответа"))
                        continue
                    bound = _lookup(subject.id, scope, node.lineno, module_level=False)
                    if bound is None or isinstance(bound[0], _FUNCTIONS):
                        records.append(
                            unresolved(f"имя `{subject.id}` не связано присваиванием")
                        )
                        continue
                    request = _request(bound[0], bound[1], node.lineno)
                    if request.kind == "other":
                        continue
                    if request.kind == "unresolved":
                        records.append(unresolved(request.reason))
                        continue
                    handler, reason = _route_of(request.shape, route_table)
                    records.append(
                        _Post302(relative, node.lineno, scope.function.name, handler, reason)
                    )

    return _Traversal(visited=visited, records=tuple(records))


PAIRS_MODULE = "tests/test_pages/test_htmx_post_pairs.py"
TESTS_ROOT = PROJECT_ROOT / "tests"


@dataclass(frozen=True)
class _Post302:
    """Одно утверждение 302 о POST-запросе (либо о запросе, который обход не разобрал)."""

    file: str
    line: int
    function: str
    handler: str | None
    reason: str | None = None

    @property
    def place(self) -> str:
        return f"{self.file}:{self.line}"

    @property
    def owner(self) -> str:
        return f"{self.file}::{self.function}"


@dataclass(frozen=True)
class _Traversal:
    """Итог обхода: сколько сравнений 302 встречено и какие из них — о POST."""

    visited: int
    records: tuple[_Post302, ...]


@dataclass(frozen=True)
class _Unattributed:
    """Утверждение, которое обход не приписал маршруту, и обработчики по чтению."""

    handlers: tuple[str, ...]
    reason: str


# Утверждения 302, которые обход НЕ приписал маршруту, — поимённо, с обработчиками,
# которые называет читатель. Правило пар требует пары и у названных; запись без
# неразобранного утверждения в функции краснит правило (перечень не копит мёртвых
# строк). Снято прогоном плана 11-20: двенадцать утверждений в десяти функциях.
_CONFIRM = "tests/test_pages/test_confirm_delete_transport.py"
UNATTRIBUTED_302_ASSERTIONS: dict[str, _Unattributed] = {
    f"{_CONFIRM}::test_every_confirmed_delete_route_answers_both_transports": _Unattributed(
        tuple(route.key for route in CONFIRMED_DELETE_ROUTES),
        "половина деградации САМОГО реестра пар Фазы 10: адрес — `degraded.url` "
        "случая, обработчики — ключи `CONFIRMED_DELETE_ROUTES`",
    ),
    f"{_CONFIRM}::test_the_branch_without_a_session_answers_both_transports": _Unattributed(
        tuple(route.key for route in CONFIRMED_DELETE_ROUTES if route.session_landing),
        "ветка «нет сессии» реестра Фазы 10: адрес — `arranged.url` случая",
    ),
    f"{_CONFIRM}::test_the_emptied_listing_branch_of_the_account_group_route_answers_both_transports": _Unattributed(
        ("app/pages/account_groups.py::account_groups_delete",),
        "опустевшая выдача удаления группы: адрес — `url` посева реестра Фазы 10",
    ),
    f"{_CONFIRM}::test_the_fragment_branch_needs_the_editor_flag": _Unattributed(
        ("app/pages/schedules.py::schedules_delete",),
        "фрагментная ветка удаления расписания: адрес — `url` посева реестра Фазы 10",
    ),
    "tests/test_pages/test_htmx_response_layer.py::test_a_full_reload_gets_a_redirect_with_the_outcome_in_the_address": _Unattributed(
        (),
        "не HTTP-запрос: прямой вызов `respond` — утверждение о самом слое ответа",
    ),
    "tests/test_pages/test_htmx_response_layer.py::test_an_external_address_leaves_by_the_redirect_header_only": _Unattributed(
        (),
        "не HTTP-запрос: прямой вызов `redirect_external` — утверждение о слое ответа",
    ),
    # Фаза 14, план 14-01.
    "tests/test_pages/test_htmx_response_layer.py::test_an_internal_full_load_answers_302_without_htmx_and_204_with_the_redirect_header": _Unattributed(
        (),
        "не HTTP-запрос: прямой вызов `redirect_internal` — утверждение о слое ответа",
    ),
    "tests/test_pages/test_notices_surface.py::test_without_the_htmx_flag_the_fragment_is_never_built": _Unattributed(
        (),
        "не HTTP-запрос: прямой вызов `respond` — утверждение о приклейке уведомления",
    ),
    "tests/test_routes/test_sync_groups.py::test_second_sync_during_a_running_sync_does_not_reach_the_messenger": _Unattributed(
        ("app/pages/accounts.py::accounts_sync_groups",),
        "вложенный POST на `/accounts/{id}/sync-groups` из подменённого адаптера, "
        "ответ лежит в словаре `nested`",
    ),
    "tests/test_routes/test_sync_groups.py::test_sync_slot_is_per_account": _Unattributed(
        ("app/pages/accounts.py::accounts_sync_groups",),
        "вложенный POST на `/accounts/{id}/sync-groups`, ответ лежит в словаре `nested`",
    ),
    "tests/test_schedules_out_of_domain_resume.py::test_page_toggle_refuses_a_row_whose_times_are_malformed": _Unattributed(
        ("app/pages/schedules.py::schedules_toggle",),
        "код снят кортежем `_press_page_toggle` (POST `/schedules/{id}/toggle`)",
    ),
    "tests/test_schedules_out_of_domain_resume.py::test_control_a_legal_row_is_still_switched_on": _Unattributed(
        ("app/pages/schedules.py::schedules_toggle",),
        "код снят кортежем `_press_page_toggle` (POST `/schedules/{id}/toggle`)",
    ),
    "tests/test_schedules_out_of_domain_resume.py::test_page_toggle_still_pauses_every_malformed_stored_form": _Unattributed(
        ("app/pages/schedules.py::schedules_toggle",),
        "код снят кортежем `_press_page_toggle` (POST `/schedules/{id}/toggle`)",
    ),
}


def _post_route_table(app) -> tuple[tuple[str, str], ...]:
    """Пары «путь маршрута → ключ обработчика» у POST-маршрутов ПРИЛОЖЕНИЯ.

    Префиксы роутеров учитывает само приложение: путь берётся у собранного
    маршрута, а не у декоратора. Ключ — та же форма `модуль::функция`, что у
    гейтов; расхождение формы правило пар ловит сличением с `_post_handlers`.
    """
    table = []
    for route in app.routes:
        if isinstance(route, APIRoute) and "POST" in route.methods:
            endpoint = route.endpoint
            module = endpoint.__module__.replace(".", "/") + ".py"
            table.append((route.path, f"{module}::{endpoint.__name__}"))
    return tuple(table)


def _lexical_302_comparisons(
    tests_root: Path, *, exclude: frozenset[str] = frozenset()
) -> int:
    """НЕЗАВИСИМЫЙ счёт: лексемы `status_code == 302` вне строк и комментариев.

    Второй инструмент намеренно не знает дерева разбора: обход, ослепший к форме
    записи, разойдётся с ним числом, а не совпадёт молча.
    """
    base = tests_root.parent
    count = 0
    skipped = {tokenize.COMMENT, tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT}
    for path in sorted(tests_root.rglob("*.py")):
        if path.relative_to(base).as_posix() in exclude:
            continue
        text = path.read_text(encoding="utf-8")
        tokens = [
            token
            for token in tokenize.generate_tokens(io.StringIO(text).readline)
            if token.type not in skipped
        ]
        for first, second, third in zip(tokens, tokens[1:], tokens[2:]):
            if (
                first.type == tokenize.NAME
                and first.string == "status_code"
                and second.string == "=="
                and third.type == tokenize.NUMBER
                and third.string == "302"
            ):
                count += 1
    return count


def _in_universe(
    traversal: _Traversal, converted: set[str], not_yet: frozenset[str]
) -> tuple[_Post302, ...]:
    """Записи вселенной D-14: обработчик переведён и не стоит в отставании."""
    return tuple(
        record
        for record in traversal.records
        if record.handler in converted and record.handler not in not_yet
    )


def _pairing_complaints(
    traversal: _Traversal,
    cases: tuple[_PairCase, ...],
    *,
    converted: set[str],
    not_yet: frozenset[str],
    unattributed: dict[str, _Unattributed],
) -> list[str]:
    """Жалобы правила пар: «файл:строка → обработчик» и неразобранные поимённо."""
    covered = _covered(cases)
    complaints = [
        f"{record.place} → {record.handler}: утверждение 302 есть, пары нет"
        for record in _in_universe(traversal, converted, not_yet)
        if record.handler not in covered
    ]

    unresolved = [record for record in traversal.records if record.handler is None]
    owners = {record.owner for record in unresolved}
    complaints += [
        f"{record.place} ({record.function}): обработчик не назван — {record.reason}"
        for record in unresolved
        if record.owner not in unattributed
    ]
    complaints += [
        f"{owner}: запись `UNATTRIBUTED_302_ASSERTIONS` стоит, а неразобранного "
        "утверждения в функции нет"
        for owner in sorted(set(unattributed) - owners)
    ]
    complaints += [
        f"{owner} → {handler}: утверждение 302 названо читателем, пары нет"
        for owner, entry in sorted(unattributed.items())
        for handler in entry.handlers
        if handler in converted and handler not in not_yet and handler not in covered
    ]
    return complaints


def _number_complaints(
    traversal: _Traversal, *, independent: int, counted: int, declared: int
) -> list[str]:
    """Жалобы правила числа — одна проверка на правило и на его контроль."""
    complaints = []
    if traversal.visited == 0:
        complaints.append(
            "обход не встретил ни одного сравнения `status_code == 302` — корень "
            "тестов пуст или разбор ослеп, и правило пар зеленеет вакуумно"
        )
    if traversal.visited != independent:
        complaints.append(
            f"обход разобрал {traversal.visited} сравнений `status_code == 302`, "
            f"счёт по лексемам даёт {independent} — форма записи ушла из-под обхода"
        )
    if counted != declared:
        complaints.append(
            f"утверждений 302 о переведённых обработчиках {counted}, объявлено "
            f"{declared}. Поставьте число ПРОГОНОМ этого отказа"
        )
    return complaints


# Утверждения `status_code == 302` о POST-запросах к переведённым обработчикам
# страничного слоя, СНЯТЫЕ ОБХОДОМ дерева `tests/` (без этого модуля).
#
# ЛЕТОПИСЬ ЧИСЛА (форма D-17 Фазы 10: прогнозы не вычёркиваются, а называются).
#   «160» — прогноз разведки 2026-08-26 о ВСЕЙ вехе (критерий 4 роадмапа).
#   «около 136» (`11-CONTEXT.md`, D-14) и 157 (`11-RESEARCH.md`, функции с `.post(`)
#   — эвристические замеры 2026-09-14 РАЗНЫХ единиц счёта: вхождения текста и
#   функции, а не утверждения, приписанные маршруту.
#   Ни один прогноз не был ошибкой — они устарели: объявлено число, которое
#   СНИМАЕТ ОБХОД этого правила, а не выводится из них.
#   0 → 158, Фаза 11, план 11-20. ПОСТАВЛЕНО ПРОГОНОМ: `утверждений 302 о
#   переведённых обработчиках 158, объявлено 0`. На дереве прогона: сравнений
#   `status_code == 302` 206 (обход и счёт по лексемам совпали), из них о POST —
#   184; вне вселенной 14 (обработчики `auth.py` из `NOT_YET_CONVERTED`: вход 7,
#   завершение регистрации 4, возврат из-под личности 2, смена пароля 1) и 12
#   неразобранных, названных в `UNATTRIBUTED_302_ASSERTIONS`.
#   ⚠️ ЧИСЛО ДВИНЕТСЯ САМО, когда Фазы 13–14 снимут обработчики из
#   `NOT_YET_CONVERTED`: это движение, а не регрессия.
#
# 158 → 159, Фаза 12, план 12-01: утверждение 302 о загрузке вложения в
# `tests/test_pages/test_ads_image_upload.py` — половина деградации новой пары.
# ПОСТАВЛЕНО ПРОГОНОМ покрасневшего правила, дословно: `утверждений 302 о
# переведённых обработчиках 159, объявлено 158`.
#
# 159 → 163, Фаза 13, план 13-01: четыре утверждения 302 модуля мастера
# Telegram `tests/test_routes/test_tg_user_auth.py` — старт и опрос без
# JavaScript приземляются на страницу мастера (два), старт и опрос без сессии
# входа — на `/login` (два). Обработчики стали переведёнными, и их утверждения
# вошли во вселенную правила; пары у обоих — случаи реестра выше. Адреса в этих
# функциях набраны литералом первым аргументом `.post(…)`: собранный выражением
# адрес обход не называл (первый прогон сказал `обработчик не назван — адрес
# POST собран выражением`, и тест переписан на литералы).
# ПОСТАВЛЕНО ПРОГОНОМ покрасневшего правила, дословно: `утверждений 302 о
# переведённых обработчиках 163, объявлено 159`.
#
# 163 → 165, Фаза 13, план 13-02: два утверждения 302 о подтверждении пароля
# 2FA мастера Telegram в `tests/test_routes/test_tg_user_auth.py`
# (`test_verify_2fa_degrades_and_requires_a_session`) — верный пароль без
# JavaScript приземляется на страницу мастера, запрос без сессии входа — на
# `/login`. Обработчик стал переведённым, и его утверждения вошли во вселенную
# правила; пары у него — два случая реестра выше. Адреса набраны литералом
# первым аргументом `.post(…)`, как у записей плана 13-01.
# ПОСТАВЛЕНО ПРОГОНОМ покрасневшего правила, дословно: `утверждений 302 о
# переведённых обработчиках 165, объявлено 163`.
#
# 165 → 167, Фаза 13, план 13-03: два утверждения 302 об обновлении QR-кода
# мастера Telegram в `tests/test_routes/test_tg_user_auth.py`
# (`test_refresh_degrades_and_requires_a_session`) — обновление без JavaScript
# приземляется на страницу мастера, запрос без сессии входа — на `/login`.
# Обработчик стал переведённым, и его утверждения вошли во вселенную правила;
# пары у него — два случая реестра выше. Адреса набраны литералом первым
# аргументом `.post(…)`, как у записей планов 13-01 и 13-02.
# ПОСТАВЛЕНО ПРОГОНОМ покрасневшего правила, дословно: `утверждений 302 о
# переведённых обработчиках 167, объявлено 165`.
#
# 167 → 176, Фаза 14, план 14-01: вход страничной формой стал переведённым
# (выход ошибки поля и выход полной перезагрузки, узнавание по семейству выходов
# слоя — RESEARCH Находка 2), и девять утверждений 302 о нём вошли во
# вселенную правила: восемь прежних — `test_blocked_user.py`,
# `test_confirm_delete_transport.py` (помощник входа), два в
# `test_cookie_flags.py`, два в `test_impersonation.py`, `test_password_reset.py`,
# `tests/test_routes/test_tg_user_auth.py` — и одно новое, половина деградации
# успеха в `tests/test_pages/test_auth_transport.py`. Прогноз планирования
# «+8 прежних плюс новые» совпал с замером. Пара у всех — случай реестра выше.
# Утверждение 302 прямого вызова выхода полной перезагрузки
# (`test_htmx_response_layer.py`) в счёт не входит — оно названо в
# `UNATTRIBUTED_302_ASSERTIONS` как утверждение о слое, а не о маршруте.
# ПОСТАВЛЕНО ПРОГОНОМ покрасневшего правила, дословно: `утверждений 302 о
# переведённых обработчиках 176, объявлено 167`.
#
# 176 → 176, Фаза 14, план 14-02: ДВИЖЕНИЯ НЕТ, И ЭТО ЗАМЕР, А НЕ ПРОПУСК. Шаг
# адреса регистрации и повтор кода вошли во вселенную правила переводом, но
# исхода 302 у них нет ни одного: смена экрана отвечает 200, ошибка на том же
# экране — 422, и утверждений 302 о них в суите нет. Утверждение 302 драйвера
# пар перенесено внутрь ветвей, ждущих перенаправления, — прогон правила числа
# после переноса и перевода зелен на прежнем 176
# (`test_the_number_of_paired_302_assertions_is_the_declared_one` — passed).
#
# 176 → 181, Фаза 14, план 14-03: завершение регистрации стало переведённым
# (выход ошибки поля, выход смены экрана и выход полной перезагрузки) и получило
# пары, и пять утверждений 302 о нём вошли во вселенную правила: четыре прежних —
# `test_access_lifecycle.py` (помощник `_register_through_the_pages`),
# `test_cookie_flags.py`, `test_registration.py`
# (`test_complete_registration_creates_user`), `test_trial.py` — и одно новое,
# половина деградации успеха в `tests/test_pages/test_auth_transport.py`.
# Прогноз планирования «+4 прежних плюс новые» совпал с замером. Подтверждение
# кода исхода 302 не имеет (смена экрана — 200, ошибка — 422) и числа не двигает.
# Пара у всех — случай реестра выше.
# ПОСТАВЛЕНО ПРОГОНОМ покрасневшего правила, дословно: `утверждений 302 о
# переведённых обработчиках 181, объявлено 176`.
#
# 181 → 181, Фаза 14, план 14-04: ДВИЖЕНИЯ НЕТ, И ЭТО ЗАМЕР, А НЕ ПРОПУСК. Шаг
# адреса восстановления пароля и повтор кода восстановления вошли во вселенную
# правила переводом, но исхода 302 у них нет ни одного: смена экрана отвечает
# 200, ошибка на том же экране — 422, отказ под чужой личностью — 403 и 204.
# Прогон после перевода и снятия ключей из отставания зелен на прежнем 181
# (`test_the_number_of_paired_302_assertions_is_the_declared_one` — passed).
#
# 181 → 184, Фаза 14, план 14-05: новый пароль стал переведённым (выход смены
# экрана, выход ошибки поля и выход полной перезагрузки на экран входа с кодом
# исхода) и получил пары, и два утверждения 302 о нём вошли во вселенную
# правила: одно прежнее — `test_password_reset.py` (`test_complete_password_reset`)
# — и одно новое, половина деградации успеха в
# `tests/test_pages/test_auth_transport.py`
# (`test_a_new_password_leaves_for_the_login_by_a_full_load_with_the_notice`).
# ТРЕТЬЕ — не перевод, а новое правило о давно переведённом входе: тот же тест
# утверждает 302 входа новым паролем, и во вселенную оно вошло вместе с правилом
# (вход переведён планом 14-01). Разбор вселенной по записям: `test_auth_transport.py`
# строки 1724 (новый пароль) и 1768 (вход), `test_password_reset.py` строка 165.
# Прогноз планирования «+1 прежнее плюс новые» совпал с замером. Подтверждение
# кода исхода 302 не имеет (смена экрана — 200, ошибка — 422) и числа не двигает.
# Пара у всех — случай реестра выше.
# ПОСТАВЛЕНО ПРОГОНОМ покрасневшего правила, дословно: `утверждений 302 о
# переведённых обработчиках 184, объявлено 181. Поставьте число ПРОГОНОМ этого отказа`.
#
# 184 → 188, Фаза 14, план 14-06: возврат из-под чужой личности стал переведённым
# и получил пару, и ЧЕТЫРЕ утверждения 302 о нём вошли во вселенную правила.
# ДВА ПРЕЖНИХ — они стояли в суите задолго до фазы и числа не двигали, потому что
# обработчик был непереведённым: `tests/test_pages/test_impersonation.py` строка
# 421 (`test_the_return_rewrites_the_cookie_with_the_same_attribute_set`) и строка
# 1648 (`test_a_blocked_actor_is_logged_out_by_the_return_not_re_admitted`, WR-02).
# ДВА НОВЫХ — половины деградации правил этого плана: строка 1761 («действующего
# лица нет») и строка 1846 («закрытое действующее лицо»). Прогноз планирования
# «+2 прежних плюс новые» совпал с замером ровно: 2 + 2.
# ⚠️ ПОЛОВИНЫ ДЕГРАДАЦИИ УСПЕХА СРЕДИ НИХ НЕТ, И ЭТО НЕ ПРОПУСК: успех возврата
# утверждается ТРОЙНОЙ парой, чья половина деградации живёт в прежнем правиле
# (строка 421) — второе утверждение 302 о том же исходе было бы его копией.
# ПОСТАВЛЕНО ПРОГОНОМ покрасневшего правила, дословно: `утверждений 302 о
# переведённых обработчиках 188, объявлено 184. Поставьте число ПРОГОНОМ этого отказа`.
#
# 188 → 189, Фаза 15, план 15-08: ОДНО НОВОЕ утверждение 302 о давно
# переведённой правке расписания (`schedules_update`) — половина деградации
# правила CR-01 о неподвижном предикате доступа:
# `tests/test_pages/test_editor_schedules.py`
# (`test_malformed_stored_zone_access_predicate_is_unchanged`, отказ по чужому
# расписанию и по чужому аккаунту на строке с испорченной зоной). Прочие
# правила плана сличают код ответа через помощника `_save_from_editor` и в
# счёт не входят. Пара — случай реестра выше для правки расписания (правило
# пар на этом утверждении жалобы не даёт). План 15-08 этого движения не
# прогнозировал, и число сдвинуто по замеру, а не по прогнозу.
# ПОСТАВЛЕНО ПРОГОНОМ покрасневшего правила, дословно: `утверждений 302 о
# переведённых обработчиках 189, объявлено 188. Поставьте число ПРОГОНОМ этого отказа`.
#
# 189 → 190, Фаза 15, план 15-03 (поправлено оркестратором после гейта волны 1):
# ОДНО НОВОЕ утверждение 302 о давно переведённой оплате (`billing/subscribe`) —
# половина деградации пары GATE-10
# `tests/test_pages/test_billing_section.py`
# (`test_the_payment_form_keeps_its_route_and_degrades_without_htmx`). План 15-03
# отправлял POST по адресу `action.group(1)`, и правило пар отказывало ему как
# «адрес POST собран выражением» — это правило не видел план 15-03, гоня свои
# гейты без полной суиты; поймал полный прогон волны 1 (`1 failed, 3775 passed`).
# Адрес стал литералом, равенство разметки литералу утверждено в самом тесте;
# после этого утверждение считается, и число сдвинуто по замеру.
# ПОСТАВЛЕНО ПРОГОНОМ покрасневшего правила, дословно: `утверждений 302 о
# переведённых обработчиках 190, объявлено 189. Поставьте число ПРОГОНОМ этого отказа`.
#
# 190 → 191, Фаза 15, план 15-23 (2026-09-25): ОДНО НОВОЕ утверждение 302 о давно
# переведённой правке расписания (`schedules_update`) — правило
# `tests/test_pages/test_editor_schedules.py`
# (`test_unrecognised_zone_hint_is_gone_after_the_save_and_no_notice_is_shown`)
# утверждает, что исход сохранения строки с нераспознанной зоной не сдвинулся:
# переход в редактор без кода уведомления (плашки успеха нет, D-03 Фазы 10).
# Пара — случай реестра выше для правки расписания (правило пар на этом
# утверждении жалобы не даёт). План 15-23 этого движения не прогнозировал, и
# число сдвинуто по замеру, а не по прогнозу.
# ПОСТАВЛЕНО ПРОГОНОМ покрасневшего правила, дословно: `утверждений 302 о
# переведённых обработчиках 191, объявлено 190. Поставьте число ПРОГОНОМ этого отказа`.
#
# 191 → 193, Фаза 18, план 18-02: ДВА новых утверждения 302 о переведённой ручной
# правке номера (`account_phone_save`), по одному в двух тестах модуля
# `tests/test_pages/test_account_phone_form.py`: сохранение
# (`test_a_valid_number_is_saved_and_the_redirect_carries_only_the_outcome_code`) и
# очистка (`test_an_empty_field_clears_the_number_and_never_shows_the_blank_error`).
# Параметризация лексический счёт не множит: утверждение одно на функцию. Прочие
# тесты фазы (в том числе `tests/test_pages/test_impersonation.py`) литерала
# сравнения с 302 НЕ несут — статус там сравнивается между ответами или не
# утверждается; иначе число было бы больше. Пары — случаи реестра выше.
# ПОСТАВЛЕНО ПРОГОНОМ покрасневшего правила, дословно: `утверждений 302 о
# переведённых обработчиках 193, объявлено 191`.
PAIRED_302_ASSERTIONS_DECLARED = 193


def _routes(settings) -> tuple[tuple[str, str], ...]:
    return _post_route_table(create_app(settings=settings))


@pytest.mark.asyncio
async def test_every_302_assertion_on_a_converted_handler_is_paired(test_settings):
    """Каждое утверждение 302 о переведённом обработчике имеет пару; жалоба — файл:строка."""
    route_table = _routes(test_settings)
    pages_keys = {key for _, key in route_table if key.startswith("app/pages/")}
    assert pages_keys == set(_post_handlers(_pages_sources())), (
        "ключи таблицы маршрутов приложения разошлись с ключами обхода гейтов — "
        "утверждение приписывалось бы не тому обработчику"
    )
    traversal = _post_302_assertions(
        TESTS_ROOT, route_table, exclude=frozenset({PAIRS_MODULE})
    )
    complaints = _pairing_complaints(
        traversal,
        POST_PAIR_CASES,
        converted=_converted(_pages_sources()),
        not_yet=NOT_YET_CONVERTED,
        unattributed=UNATTRIBUTED_302_ASSERTIONS,
    )
    assert not complaints, "утверждения 302 без пары:\n  " + "\n  ".join(complaints)


@pytest.mark.asyncio
async def test_the_number_of_paired_302_assertions_is_the_declared_one(test_settings):
    """Число утверждений вселенной D-14 равно объявленному; обход не вакуумен."""
    exclude = frozenset({PAIRS_MODULE})
    traversal = _post_302_assertions(TESTS_ROOT, _routes(test_settings), exclude=exclude)
    counted = len(
        _in_universe(traversal, _converted(_pages_sources()), NOT_YET_CONVERTED)
    )
    complaints = _number_complaints(
        traversal,
        independent=_lexical_302_comparisons(TESTS_ROOT, exclude=exclude),
        counted=counted,
        declared=PAIRED_302_ASSERTIONS_DECLARED,
    )
    assert not complaints, "\n".join(complaints)


def _synthetic_root(tmp_path: Path, name: str, text: str) -> Path:
    root = tmp_path / "tests"
    root.mkdir()
    (root / name).write_text(text, encoding="utf-8")
    return root


def _line_of(text: str, fragment: str) -> int:
    return next(
        number
        for number, line in enumerate(text.splitlines(), start=1)
        if fragment in line
    )


SYNTHETIC_UNPAIRED = '''
async def test_synthetic_schedule_edit(client):
    schedule_id = 1
    resp = await client.post(f"/schedules/{schedule_id}/edit", data={})
    assert resp.status_code == 302
'''


@pytest.mark.asyncio
async def test_control_an_unpaired_302_assertion_reddens_the_traversal(
    tmp_path, test_settings
):
    """Отрицательный контроль: 302 о правке расписания без её случаев — жалоба с файлом и строкой."""
    root = _synthetic_root(tmp_path, "test_synthetic_unpaired.py", SYNTHETIC_UNPAIRED)
    traversal = _post_302_assertions(root, _routes(test_settings))
    converted = _converted(_pages_sources())
    stripped = tuple(case for case in POST_PAIR_CASES if case.key != SCHEDULES_UPDATE)
    assert len(stripped) < len(POST_PAIR_CASES), "контроль ничего не снял"

    complaints = _pairing_complaints(
        traversal, stripped, converted=converted, not_yet=NOT_YET_CONVERTED, unattributed={}
    )
    place = (
        "tests/test_synthetic_unpaired.py:"
        f"{_line_of(SYNTHETIC_UNPAIRED, 'assert resp.status_code == 302')}"
    )
    assert any(
        complaint.startswith(place) and SCHEDULES_UPDATE in complaint
        for complaint in complaints
    ), f"обход не назвал непарное утверждение {place}: {complaints}"

    assert not _pairing_complaints(
        traversal,
        POST_PAIR_CASES,
        converted=converted,
        not_yet=NOT_YET_CONVERTED,
        unattributed={},
    ), "с полным реестром жалоба осталась — краснит не отсутствие пары"


SYNTHETIC_OUT_OF_COUNT = '''
async def test_synthetic_page_redirect(client):
    resp = await client.get("/ads")
    assert resp.status_code == 302


async def test_synthetic_unconverted_login(client):
    resp = await client.post("/login", data={})
    assert resp.status_code == 302


async def test_synthetic_reassigned_to_a_page(client):
    resp = await client.post("/schedules/1/toggle", data={})
    resp = await client.get("/schedules")
    assert resp.status_code == 302


async def test_synthetic_converted_toggle(client):
    schedule_id = 1
    resp = await client.post(f"/schedules/{schedule_id}/toggle?keep=1", data={})
    assert resp.status_code == 302
'''


@pytest.mark.asyncio
async def test_control_a_get_or_unconverted_302_stays_out_of_the_count(
    tmp_path, test_settings
):
    """GET и обработчик из отставания в счёт не входят; переведённый — входит.

    ⚠️ ЛЕТОПИСЬ, Фаза 14, план 14-01. Прежняя редакция строила контроль на ЖИВОМ
    отставании: вход стоял в `NOT_YET_CONVERTED` и был непереведённым членом
    вселенной. Вход переведён, живое отставание этой фазой доходит до нуля
    (D-14), и контроль на живом члене стал бы вакуумным — поэтому отставание
    здесь СИНТЕТИЧЕСКОЕ: вход объявлен непереведённым параметром, а не
    перечнем, и синтетический исходник прежний.
    """
    root = _synthetic_root(tmp_path, "test_synthetic_out.py", SYNTHETIC_OUT_OF_COUNT)
    traversal = _post_302_assertions(root, _routes(test_settings))
    not_yet = frozenset({AUTH_LOGIN_SUBMIT})
    converted = _converted(_pages_sources()) - not_yet

    assert traversal.visited == 4, f"обход встретил {traversal.visited} сравнений из 4"
    assert [record.handler for record in traversal.records] == [
        "app/pages/auth.py::login_submit",
        SCHEDULES_TOGGLE,
    ], f"POST-записи обхода: {traversal.records}"

    counted = _in_universe(traversal, converted, not_yet)
    assert [record.handler for record in counted] == [SCHEDULES_TOGGLE], (
        f"в счёт вошло не ровно утверждение о переведённом тумблере: {counted}"
    )
    assert not _in_universe(
        traversal, converted, not_yet | {SCHEDULES_TOGGLE}
    ), "обработчик, возвращённый в отставание, остался в счёте"


@pytest.mark.asyncio
async def test_control_an_empty_tests_root_reddens_the_number_rule(
    tmp_path, test_settings
):
    """Пустой корень тестов — правило числа краснеет даже при объявленном нуле."""
    root = tmp_path / "tests"
    root.mkdir()
    traversal = _post_302_assertions(root, _routes(test_settings))
    complaints = _number_complaints(
        traversal, independent=_lexical_302_comparisons(root), counted=0, declared=0
    )
    assert any("не встретил ни одного" in complaint for complaint in complaints), (
        f"пустой корень прошёл правило числа: {complaints}"
    )
