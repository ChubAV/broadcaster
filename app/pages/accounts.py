import base64
import io

import qrcode
import structlog
from fastapi import APIRouter, Depends, Query, Request, Response
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.dependencies import get_db, get_settings
from app.models.group import Group
from app.models.messenger_account import MessengerAccount
from app.models.schedule import Schedule
from app.models.send_log import SendLog
from app.application.accounts.labels import load_account_rows
from app.application.accounts.connect_phone import capture_connect_phone
from app.application.accounts.phone import record_reported_phone
from app.application.accounts.group_resync import (
    UNEXPECTED_FAILURE_MESSAGE,
    apply_group_resync,
    record_sync_failure,
)
from app.application.accounts.use_cases import (
    delete_account,
    detach_schedules_from_account,
    get_sync_status_view,
)
from app.messengers.telegram_user import (
    QrAuthResult,
    TelegramUserMessenger,
    start_qr_auth,
    get_qr_status,
    refresh_qr,
    submit_2fa,
    complete_auth,
)
from app.messengers.base import MessengerFetchError
from app.messengers.max import MaxMessenger
from app.messengers.whatsapp import WhatsAppMessenger
from app.pages.common import (
    check_is_admin,
    get_user_from_cookie,
    is_same_origin,
    templates,
)
# Первый вызов слоя ответа в этом модуле (план 10-03). До него слой звали только
# из модуля групп аккаунта; адрес деградации у `respond` объявлен ОБЯЗАТЕЛЬНЫМ
# ключевым аргументом, поэтому обработчик, забывший путь без JavaScript, не
# собирается как вызов.
from app.pages.htmx import respond, respond_field_error
from app.pages.identifiers import IdPath, PostIdPath, id_in_column
from app.services import worker_control
from app.services.account_label import AccountRow, build_labels, label_of
from app.services.phone import PhoneError, normalize_manual

# Разметка ответов опроса статуса подключения живёт в шаблоне, а не в строках
# обработчика (План 08). До этого она собиралась конкатенацией и несла
# utility-классы удалённого фреймворка, а адрес QR-кода от внешнего моста
# подставлялся в src без экранирования.
_CONNECT_STATUS = "accounts/partials/connect_status.html"


def _connect_status(
    macro: str, *args, status_code: int = 200, headers: dict[str, str] | None = None,
) -> HTMLResponse:
    """Рендерит макрос ответа опроса подключения через окружение Jinja2."""
    module = templates.env.get_template(_CONNECT_STATUS).module
    return HTMLResponse(str(getattr(module, macro)(*args)), status_code=status_code, headers=headers)

router = APIRouter(tags=["pages"])
logger = structlog.get_logger(__name__)
PAGE_SIZE = 30


async def _get_account_stats(
    db: AsyncSession, user_id: int, account_ids: list[int]
) -> dict[int, dict]:
    """Возвращает статистику по аккаунтам: группы, попытки, успехи, расписания, последняя отправка."""
    if not account_ids:
        return {}

    # groups_count
    groups_r = await db.execute(
        select(Group.account_id, func.count(Group.id).label("cnt"))
        .where(Group.account_id.in_(account_ids), Group.user_id == user_id)
        .group_by(Group.account_id)
    )
    groups_map = {r.account_id: r.cnt for r in groups_r}

    # schedules_count
    sched_r = await db.execute(
        select(Schedule.account_id, func.count(Schedule.id).label("cnt"))
        .where(Schedule.account_id.in_(account_ids))
        .group_by(Schedule.account_id)
    )
    sched_map = {r.account_id: r.cnt for r in sched_r}

    # send_attempts, send_success, last_sent_at (через Group -> account_id)
    send_sub = (
        select(
            Group.account_id,
            func.count(SendLog.id).label("attempts"),
            func.sum(case((SendLog.status == "ok", 1), else_=0)).label("success"),
            func.max(SendLog.sent_at).label("last_sent"),
        )
        .join(SendLog, SendLog.group_id == Group.id)
        .where(
            Group.account_id.in_(account_ids),
            Group.user_id == user_id,
            SendLog.user_id == user_id,
        )
        .group_by(Group.account_id)
    )
    send_result = await db.execute(send_sub)
    send_map = {}
    for r in send_result:
        send_map[r.account_id] = {
            "attempts": r.attempts or 0,
            "success": int(r.success or 0),
            "last_sent_at": r.last_sent,
        }

    # Собираем итог
    result = {}
    for aid in account_ids:
        result[aid] = {
            "groups_count": groups_map.get(aid, 0),
            "schedules_count": sched_map.get(aid, 0),
            "send_attempts": send_map.get(aid, {}).get("attempts", 0),
            "send_success": send_map.get(aid, {}).get("success", 0),
            "last_sent_at": send_map.get(aid, {}).get("last_sent_at"),
        }
    return result


def _generate_qr_base64(data: str) -> str:
    """Generate QR code as base64 PNG data URI."""
    img = qrcode.make(data)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"


@router.get("/accounts/partial", response_class=HTMLResponse)
async def accounts_partial(
    request: Request,
    offset: int = Query(0, ge=0),
    limit: int = Query(PAGE_SIZE, ge=1, le=100),
    # D-15: параметр компоновки принимается и игнорируется — см. app/pages/ads.py
    layout: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    user = await get_user_from_cookie(request, db, settings)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    result = await db.execute(
        select(MessengerAccount)
        .where(MessengerAccount.user_id == user.id)
        .order_by(MessengerAccount.id)
        .offset(offset)
        .limit(limit + 1)
    )
    rows = list(result.scalars().all())
    has_next = len(rows) > limit
    accounts = rows[:limit]
    account_stats = await _get_account_stats(
        db, user.id, [a.id for a in accounts]
    )
    # Тот же ключ и та же карта, что у `accounts_list` (Фаза 17, D-14): порция видит
    # только свои аккаунты, а признак двойника у неё обязан быть тем же, что на
    # странице, поэтому карта строится по ВСЕМ аккаунтам пользователя.
    acct_labels = build_labels(await load_account_rows(db, user.id))
    return templates.TemplateResponse(
        "accounts/partial_cards.html",
        {
            "request": request,
            "user": user,
            "accounts": accounts,
            "account_stats": account_stats,
            "acct_labels": acct_labels,
            "has_next": has_next,
            "next_offset": offset + limit,
            # ЛЕТОПИСЬ (DEF-09-03). План 15-09: литерал `limit=30` в разметке заменён
            # ключом контекста `page_size` = `PAGE_SIZE` — второй экземпляр числа
            # разъехался бы с константой молча. План 15-21 (2026-09-25, Г-2): размер
            # больше не едет в разметку вовсе — сервер знает его сам (`Query(PAGE_SIZE)`
            # у обработчика порции), а ключ контекста при мягком `Undefined` давал
            # `limit=` → 422 → вечная загрузка (UI-ревью, приоритет 3). Ключ снят:
            # ни один шаблон цепочки его не читает.
        },
    )


@router.get("/accounts", response_class=HTMLResponse)
async def accounts_list(
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    user = await get_user_from_cookie(request, db, settings)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    result = await db.execute(
        select(MessengerAccount)
        .where(MessengerAccount.user_id == user.id)
        .order_by(MessengerAccount.id)
        .limit(PAGE_SIZE + 1)
    )
    rows = list(result.scalars().all())
    has_next = len(rows) > PAGE_SIZE
    accounts = rows[:PAGE_SIZE]
    account_stats = await _get_account_stats(
        db, user.id, [a.id for a in accounts]
    )
    # Подпись номера (Фаза 17, D-14, D-18): карта по ВСЕМ аккаунтам пользователя,
    # а не по странице из 30 — иначе двойник, лежащий за её границей, остался бы
    # без `#id`, и тот же аккаунт читался бы в порции иначе, чем на странице.
    acct_labels = build_labels(await load_account_rows(db, user.id))
    return templates.TemplateResponse(
        "accounts/list.html",
        {
            "request": request,
            "user": user,
            "is_admin": check_is_admin(user, settings),
            "accounts": accounts,
            "account_stats": account_stats,
            "acct_labels": acct_labels,
            "has_next": has_next,
            "next_offset": PAGE_SIZE,
            # ЛЕТОПИСЬ (DEF-09-03). План 15-09: литерал `limit=30` в разметке заменён
            # ключом контекста `page_size` = `PAGE_SIZE` — второй экземпляр числа
            # разъехался бы с константой молча. План 15-21 (2026-09-25, Г-2): размер
            # больше не едет в разметку вовсе — сервер знает его сам (`Query(PAGE_SIZE)`
            # у обработчика порции), а ключ контекста при мягком `Undefined` давал
            # `limit=` → 422 → вечная загрузка (UI-ревью, приоритет 3). Ключ снят:
            # ни один шаблон цепочки его не читает.
            "active_page": "accounts",
        },
    )


@router.get("/accounts/connect/tg_user", response_class=HTMLResponse)
async def accounts_connect_tg_user_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    user = await get_user_from_cookie(request, db, settings)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    return templates.TemplateResponse(
        "accounts/connect_tg_user.html",
        {
            "request": request,
            "user": user,
            "is_admin": check_is_admin(user, settings),
            "active_page": "accounts",
            "step": "start",
        },
    )


TG_CONNECT_STEP_TEMPLATE = "accounts/includes/tg_connect_step.html"
TG_API_NOT_CONFIGURED_MESSAGE = "Telegram API не настроен. Обратитесь к администратору."
TG_AUTH_FAILED_MESSAGE = "Ошибка авторизации"
TG_SESSION_EXPIRED_MESSAGE = "Сессия авторизации истекла. Начните заново."
# Неизвестная ИЛИ чужая сессия (D-04, план 13-04): один текст и один фрагмент,
# поэтому существование чужой сессии не раскрывается. «Истекла» видит только
# владелец — слой сессий проверяет владельца раньше срока.
TG_SESSION_NOT_FOUND_MESSAGE = "Сессия подключения не найдена. Начните заново."
# Текст клиентской проверки страницы мастера до Фазы 13, дословно (D-08): после
# снятия скрипта пустой пароль ловят `required` у поля и сервер этим же текстом.
TG_EMPTY_PASSWORD_MESSAGE = "Введите пароль"
# Текст отказа обновления кода JSON-обработчика до Фазы 13, дословно (D-09).
TG_REFRESH_FAILED_MESSAGE = "Не удалось обновить QR. Начните заново."


def _tg_step_markup(
    *,
    step: str,
    session_id: str | None = None,
    qr_code: str | None = None,
    error: str | None = None,
    password_error: str | None = None,
) -> str:
    """Содержимое якоря шага мастера Telegram, собранное ОКРУЖЕНИЕМ ШАБЛОНОВ.

    ⚠️ ФОРМА ВЗЯТА У `_max_step_markup` И ОСНОВАНИЕ ТО ЖЕ: шаблон шага берётся
    из окружения и рендерится, а не склеивается строкой. Разметка шага объявлена
    ОДИН раз, включаемым шаблоном, которым рисуется и страница мастера, — вторая
    копия здесь разошлась бы с первой молча.

    ⚠️ ЭКРАНИРОВАНИЕ ОБЕСПЕЧИВАЕТ ОКРУЖЕНИЕ, А НЕ ЭТОТ ПОМОЩНИК (T-13-06). Текст
    исключения старта и текст ошибки Telethon попадают в документ; безопасность
    держится автоэкранированием, значения уезжают в шаблон параметрами и ни на
    одном шаге не объявляются готовой разметкой.
    """
    return templates.env.get_template(TG_CONNECT_STEP_TEMPLATE).render(
        step=step,
        session_id=session_id,
        qr_code=qr_code,
        error=error,
        password_error=password_error,
    )


async def _save_tg_account(db: AsyncSession, user, result: QrAuthResult) -> None:
    """ЕДИНСТВЕННОЕ место записи аккаунта Telegram, подключённого по QR.

    Мест, где мастер сохраняет аккаунт, два: опрос, первым увидевший
    «отсканировано» (D-01), и подтверждение пароля 2FA (план 13-02). Одинаковая
    запись двух мест сведена сюда, иначе они разойдутся (CONTEXT §Integration
    Points). Строка сессии берётся из результата `complete_auth`, который снимает
    сессию до первого ожидания, — поэтому одно сканирование даёт один аккаунт.

    Фаза 19. Номер приходит из ответа самого входа (D-02) в том же результате
    `complete_auth`, что и строка сессии. Пишет его только писатель Фазы 16
    `record_reported_phone` (D-01): признак «указан вручную» не ставится, а номер
    и `status="active"` уходят ОДНИМ коммитом. Сейвпоинта нет: мусор писатель
    отклоняет `UNPARSEABLE` без обращения к базе, а громкий `ValueError` при
    аккаунте вне сессии обязан остаться громким. В журнал идут только `account_id`
    и исход, без значения номера (D-07, PHONE-21). Шаг «Подключено» мастера номер
    не показывает (D-12) — он виден в списке аккаунтов.
    """
    account = MessengerAccount(
        user_id=user.id,
        type="tg_user",
        credentials=result.session_string,
        status="active",
    )
    db.add(account)
    outcome = await record_reported_phone(db, account, result.phone)
    await db.commit()
    logger.info("tg_phone_captured", account_id=account.id, outcome=outcome.value)


@router.post("/accounts/connect/tg_user/start-qr", response_class=HTMLResponse)
async def accounts_connect_tg_user_start_qr(
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Старт QR-входа: на htmx — шаг ожидания с QR и формой-опросчиком.

    ⚠️ НА СЛОЕ ОТВЕТА С ПЛАНА 13-01 (FETCH-02). Каждый исход — содержимое
    якоря `#tg-connect-step`: шаг ожидания либо шаг ошибки с «Начать заново»
    (D-09; тексты отказа переехали дословно). «Нет сессии» уходит переходом на
    `/login` (D-10). JSON этот обработчик больше не отдаёт.

    ⚠️ БЕЗ JAVASCRIPT СТАРТ ЗАВОДИТ КЛИЕНТА TELETHON, ЖИВУЩЕГО ДО ЧИСТКИ ПО СРОКУ
    (RESEARCH §Pitfall 9), и приземляет на страницу мастера (D-11). Так было и
    раньше: мастер без JavaScript не работал и не работает. Ветвление по
    признаку htmx здесь запрещено (G-1/G-2) — транспорт выбирает слой ответа.
    """
    user = await get_user_from_cookie(request, db, settings)
    if not user:
        return await respond(request, redirect="/login")

    if not settings.telegram_api_id or not settings.telegram_api_hash:

        async def _not_configured() -> HTMLResponse:
            """Шаг ошибки: API Telegram не настроен."""
            return HTMLResponse(
                _tg_step_markup(step="error", error=TG_API_NOT_CONFIGURED_MESSAGE)
            )

        return await respond(
            request, redirect="/accounts/connect/tg_user", fragment=_not_configured
        )

    try:
        # Сессия привязывается к тому, кто её начал (D-04): `user` — субъект,
        # которого вернул `get_user_from_cookie`, и под имперсонацией тоже;
        # на него же `_save_tg_account` запишет аккаунт.
        session_id, login_url = await start_qr_auth(
            api_id=settings.telegram_api_id,
            api_hash=settings.telegram_api_hash,
            user_id=user.id,
        )
    except Exception as e:
        start_error = f"Ошибка запуска QR авторизации: {e}"

        async def _start_failed() -> HTMLResponse:
            """Шаг ошибки: старт QR-входа отказал."""
            return HTMLResponse(_tg_step_markup(step="error", error=start_error))

        return await respond(
            request, redirect="/accounts/connect/tg_user", fragment=_start_failed
        )

    qr_code = _generate_qr_base64(login_url)

    async def _waiting() -> HTMLResponse:
        """Шаг ожидания: QR и форма-опросчик со скрытым `session_id`."""
        return HTMLResponse(
            _tg_step_markup(step="waiting", session_id=session_id, qr_code=qr_code)
        )

    return await respond(request, redirect="/accounts/connect/tg_user", fragment=_waiting)


@router.post("/accounts/connect/tg_user/qr-status", response_class=HTMLResponse)
async def accounts_connect_tg_user_qr_status(
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Опрос статуса QR-входа — и сохранение аккаунта, когда код отсканирован.

    ⚠️ ОПРОС ПИШЕТ В БАЗУ, ПОЭТОМУ ОН POST (D-01, решение владельца). Отдельного
    маршрута завершения больше нет: запрос опроса, первым увидевший успех, зовёт
    `complete_auth`, сохраняет аккаунт и отвечает шагом «Подключено» без
    опросчика — опрос остановлен ответом. `complete_auth` зовётся ТОЛЬКО на
    успехе: он снимает сессию до проверки строки, и вызов в ином статусе молча
    уничтожил бы живую сессию. Остаточное окно (вкладку закрыли между
    сканированием и следующим опросом, до ~3 с) принято владельцем.

    ⚠️ ОЖИДАНИЕ ОТВЕЧАЕТ 204. Подмена не трогает документ: QR и фокус остаются на
    месте, форма-опросчик жива и шлёт снова. Сборщик подан слою ИМЕНЕМ
    (RESEARCH §Pattern 6), поэтому его ответ — не собственный выход обработчика.

    ⚠️ ПОЛЕ ЧИТАЕТСЯ ИЗ ТЕЛА ФОРМЫ, А НЕ СИГНАТУРОЙ (RESEARCH §Pitfall 8):
    отсутствующее поле идёт авторским шагом ошибки, а не отказом валидации
    фреймворка. Идентификатор сессии в адрес запроса не попадает (D-06).

    ⚠️ ПУТЬ ДЕГРАДАЦИИ — СТРАНИЦА МАСТЕРА (D-11). Мастер работает только с
    JavaScript и сегодня; без него каждый POST приземляет на страницу мастера.
    Документная запись критерия 5 — план 13-06.
    """
    user = await get_user_from_cookie(request, db, settings)
    if not user:
        return await respond(request, redirect="/login")

    form = await request.form()
    session_id = str(form.get("session_id") or "")
    state = get_qr_status(session_id, user.id)
    status = state["status"]

    if status == "waiting":

        async def _unchanged() -> Response:
            """Ожидание: документ не трогается, опросчик жив."""
            return Response(status_code=204)

        return await respond(
            request, redirect="/accounts/connect/tg_user", fragment=_unchanged
        )

    step = "error"
    error: str | None = TG_AUTH_FAILED_MESSAGE
    if status == "success":
        result = await complete_auth(session_id, user.id)
        if result:
            await _save_tg_account(db, user, result)
            step, error = "connected", None
        else:
            # Проигравший гонку: сессию снял другой запрос того же владельца.
            error = TG_SESSION_NOT_FOUND_MESSAGE
    elif status == "gone":
        # Неизвестная ИЛИ чужая сессия — один ответ (D-04).
        error = TG_SESSION_NOT_FOUND_MESSAGE
    elif status == "expired":
        error = TG_SESSION_EXPIRED_MESSAGE
    elif status == "error":
        error = state.get("error") or TG_AUTH_FAILED_MESSAGE
    elif status == "needs_2fa":
        # Шаг пароля (план 13-02). Опросчика в нём нет: ответ 200 без него
        # останавливает опрос, и экран пароля не сотрётся через 3 с.
        step, error = "password", None
    elif status == "qr_expired":
        # Токен QR истёк, сессия жива (план 13-03, D-03): шаг «код истёк» с
        # кнопкой обновления. Опросчика в нём нет — опрос остановлен, и
        # автоматического обновления нет (D-02).
        step, error = "qr_expired", None
    # Любой иной статус, которого машина не знает, — шаг ошибки с
    # «Ошибкой авторизации».

    async def _step() -> HTMLResponse:
        """«Подключено», шаг пароля, «код истёк» либо шаг ошибки — без опросчика."""
        return HTMLResponse(_tg_step_markup(step=step, session_id=session_id, error=error))

    return await respond(request, redirect="/accounts/connect/tg_user", fragment=_step)


@router.post("/accounts/connect/tg_user/refresh-qr", response_class=HTMLResponse)
async def accounts_connect_tg_user_refresh_qr(
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """«Обновить QR-код»: новый код и возобновлённый опрос — по кнопке, не сам.

    ⚠️ НА СЛОЕ ОТВЕТА С ПЛАНА 13-03 (FETCH-02). Каждый исход — содержимое якоря
    `#tg-connect-step`: шаг ожидания с новым QR и тем же опросчиком (D-02) либо
    шаг ошибки с «Начать заново» (D-09). «Нет сессии входа» уходит переходом на
    `/login` (D-10). JSON этот обработчик больше не отдаёт — последний
    JSON-обработчик мастера снят.

    ⚠️ ОБНОВЛЕНИЕ — КНОПКА, А НЕ АВТОМАТ (D-02, решение владельца): забытая
    вкладка не должна продолжать обращаться к Telegram. Шаг «код истёк» опроса
    не несёт, и опрос возобновляет только ответ этого обработчика.

    ⚠️ ДВА СРОКА (D-03). Истёк токен QR (~30 с) — сессия жива, код пересоздаётся.
    Истекла сессия целиком (`QR_SESSION_TTL`) — «Сессия авторизации истекла»,
    и `refresh_qr` код не пересоздаёт. Из иного статуса, чем «код истёк»,
    обновлять нечего — прежний текст отказа, сессия не тронута.

    ⚠️ ПОЛЕ ЧИТАЕТСЯ ИЗ ТЕЛА ФОРМЫ, А НЕ СИГНАТУРОЙ (RESEARCH §Pitfall 8).

    ⚠️ ПУТЬ ДЕГРАДАЦИИ — СТРАНИЦА МАСТЕРА (D-11): мастер работает только с
    JavaScript и сегодня; без него каждый исход приземляет на страницу мастера.
    """
    user = await get_user_from_cookie(request, db, settings)
    if not user:
        return await respond(request, redirect="/login")

    form = await request.form()
    session_id = str(form.get("session_id") or "")
    status = get_qr_status(session_id, user.id)["status"]

    step = "error"
    error: str | None = TG_REFRESH_FAILED_MESSAGE
    qr_code: str | None = None
    if status == "gone":
        # Неизвестная ИЛИ чужая сессия — один ответ (D-04).
        error = TG_SESSION_NOT_FOUND_MESSAGE
    elif status == "expired":
        error = TG_SESSION_EXPIRED_MESSAGE
    elif status == "qr_expired":
        new_url = await refresh_qr(session_id, user.id)
        if new_url:
            step, error, qr_code = "waiting", None, _generate_qr_base64(new_url)

    async def _step() -> HTMLResponse:
        """Шаг ожидания с новым QR и опросчиком либо шаг ошибки."""
        return HTMLResponse(
            _tg_step_markup(step=step, session_id=session_id, qr_code=qr_code, error=error)
        )

    return await respond(request, redirect="/accounts/connect/tg_user", fragment=_step)


@router.post("/accounts/connect/tg_user/verify-2fa", response_class=HTMLResponse)
async def accounts_connect_tg_user_verify_2fa(
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Пароль двухфакторной защиты — и сохранение аккаунта, когда он верен.

    ⚠️ НА СЛОЕ ОТВЕТА С ПЛАНА 13-02 (FETCH-02). Каждый исход — содержимое якоря
    `#tg-connect-step`: «Подключено», шаг пароля с ошибкой у поля либо шаг
    ошибки с «Начать заново» (D-09). «Нет сессии входа» уходит переходом на
    `/login` (D-10). JSON этот обработчик больше не отдаёт.

    ⚠️ ПАРОЛЬ НЕ ЭХАЕТСЯ (D-08, T-06-02). Неверный и пустой пароль отвечают 422
    шагом пароля с ошибкой у поля на обоих транспортах; в контекст шаблона
    пароль не кладётся ни на странице, ни во фрагменте, поле приходит пустым.
    Запись журнала об отказе Telethon несёт только тип исключения.

    ⚠️ СТРОКА СЕССИИ ДЛЯ ЗАПИСИ БЕРЁТСЯ ИЗ РЕЗУЛЬТАТА `complete_auth`, А НЕ ИЗ
    `submit_2fa` (RESEARCH §Pitfall 3). `complete_auth` снимает сессию `pop` до
    первого ожидания, поэтому из двух конкурентных подтверждений строку
    получает ровно один запрос; второй получает пустоту и отвечает шагом
    ошибки. Возврат `submit_2fa` для записи не годится: его получают ОБА
    запроса, и одно сканирование дало бы два аккаунта. Запись — общий помощник
    `_save_tg_account`, тот же, что у опроса (D-01).

    ⚠️ ИНАЯ ОШИБКА TELETHON — ФРАГМЕНТ, А НЕ 500 (RESEARCH §Pitfall 5). `submit_2fa`
    ловит только отказ пароля; сеть, FloodWait и прочее поднялись бы 500, а 500
    на этом месте поднимает общий баннер отказа вместо шага.

    ⚠️ ПОЛЯ ЧИТАЮТСЯ ИЗ ТЕЛА ФОРМЫ, А НЕ СИГНАТУРОЙ (RESEARCH §Pitfall 8):
    отсутствующее поле идёт авторским шагом, а не отказом валидации фреймворка.

    ⚠️ ПУТЬ ДЕГРАДАЦИИ — СТРАНИЦА МАСТЕРА (D-11): исходы переходят на неё, а
    ошибка поля отвечает ею же с кодом 422. Мастер без JavaScript не работал и
    не работает — без опроса до этого шага не дойти.
    """
    user = await get_user_from_cookie(request, db, settings)
    if not user:
        return await respond(request, redirect="/login")

    form = await request.form()
    session_id = str(form.get("session_id") or "")
    password = str(form.get("password") or "")

    step = "error"
    error: str | None = TG_AUTH_FAILED_MESSAGE
    password_error: str | None = None

    if not password.strip():
        password_error = TG_EMPTY_PASSWORD_MESSAGE
    else:
        status = get_qr_status(session_id, user.id)["status"]
        if status == "gone":
            # Неизвестная ИЛИ чужая сессия — один ответ (D-04).
            error = TG_SESSION_NOT_FOUND_MESSAGE
        elif status == "expired":
            error = TG_SESSION_EXPIRED_MESSAGE
        elif status == "needs_2fa":
            try:
                await submit_2fa(session_id, user.id, password)
            except ValueError as e:
                # «Неверный пароль 2FA.» дословно — у поля (D-08, D-09).
                password_error = str(e)
            except RuntimeError as e:
                error = str(e)
            except Exception as e:
                import structlog
                structlog.get_logger().error(
                    "tg_verify_2fa_error", error_type=type(e).__name__
                )
            else:
                result = await complete_auth(session_id, user.id)
                if result:
                    await _save_tg_account(db, user, result)
                    step, error = "connected", None
                else:
                    # Проигравший гонку: сессию снял другой запрос.
                    error = TG_SESSION_NOT_FOUND_MESSAGE
        # Любой иной статус — «Ошибка авторизации»: подтверждать пароль нечего.

    if password_error is not None:
        field_error = password_error

        async def _page() -> HTMLResponse:
            """Страница мастера с шагом пароля и ошибкой у поля — путь без JS."""
            return templates.TemplateResponse(
                "accounts/connect_tg_user.html",
                {
                    "request": request,
                    "user": user,
                    "is_admin": check_is_admin(user, settings),
                    "active_page": "accounts",
                    "step": "password",
                    "session_id": session_id,
                    "password_error": field_error,
                },
            )

        async def _fragment() -> HTMLResponse:
            """Тот же шаг пароля с ошибкой у поля — содержимое якоря."""
            return HTMLResponse(
                _tg_step_markup(
                    step="password", session_id=session_id, password_error=field_error
                )
            )

        return await respond_field_error(request, page=_page, fragment=_fragment)

    async def _step() -> HTMLResponse:
        """Шаг «Подключено» либо шаг ошибки с «Начать заново»."""
        return HTMLResponse(_tg_step_markup(step=step, error=error))

    return await respond(request, redirect="/accounts/connect/tg_user", fragment=_step)


@router.get("/accounts/connect/wa", response_class=HTMLResponse)
async def accounts_connect_wa_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Start QR-based WA connection (default flow)."""
    user = await get_user_from_cookie(request, db, settings)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    # Check if user already has an active or syncing WA account
    existing = await db.execute(
        select(MessengerAccount).where(
            MessengerAccount.user_id == user.id,
            MessengerAccount.type == "wa",
            MessengerAccount.status.in_(["active", "syncing"]),
        )
    )
    if existing.scalar_one_or_none():
        return RedirectResponse(url="/accounts", status_code=302)

    # Clean up stale connecting/failed accounts
    stale = await db.execute(
        select(MessengerAccount).where(
            MessengerAccount.user_id == user.id,
            MessengerAccount.type == "wa",
            MessengerAccount.status.in_(["connecting", "sync_failed"]),
        )
    )
    for old in stale.scalars().all():
        # issue #35: расписания сохраняются и приостанавливаются, а не удаляются
        await detach_schedules_from_account(db, old.id)
        await db.delete(old)
    await db.commit()

    # Create a pending WA account to get a session_id
    account = MessengerAccount(
        user_id=user.id,
        type="wa",
        credentials="pending",
        status="connecting",
    )
    db.add(account)
    await db.commit()
    await db.refresh(account)

    session_id = str(account.id)

    qr_code = None
    connected = False
    error = None

    try:
        # Адрес воркера — ПЕРВОЙ инструкцией внутри `try` (D-08): лежащий исполнитель
        # очереди — названный отказ в `error`, а не 500. `bridge_url=` передан явно:
        # свойство без адреса пошло бы в Docker из `web` (OPS-01, D-07).
        endpoint = await worker_control.ensure_worker(worker_control.CHANNEL_WA, account.id)
        messenger = WhatsAppMessenger(session_id=session_id, bridge_url=endpoint)
        await messenger.start_session()
        qr_data = await messenger.get_qr()
        qr_code = qr_data.get("qr")
        if qr_data.get("status") == "connected":
            connected = True
    except Exception as e:
        error = f"Ошибка подключения к WA Bridge: {e}"

    return templates.TemplateResponse(
        "accounts/connect_wa.html",
        {
            "request": request,
            "user": user,
            "is_admin": check_is_admin(user, settings),
            "active_page": "accounts",
            "step": "qr",
            "qr_code": qr_code,
            "connected": connected,
            "error": error,
            "account_id": account.id,
        },
    )


@router.get("/accounts/connect/wa/status", response_class=HTMLResponse)
async def accounts_connect_wa_status(
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    user = await get_user_from_cookie(request, db, settings)
    if not user:
        return _connect_status("notice", "Не авторизован")

    # Find the pending/connecting WA account for this user
    result = await db.execute(
        select(MessengerAccount).where(
            MessengerAccount.user_id == user.id,
            MessengerAccount.type == "wa",
            MessengerAccount.status == "connecting",
        )
    )
    account = result.scalar_one_or_none()
    if not account:
        return _connect_status("notice", "Нет активной сессии подключения")

    session_id = str(account.id)

    try:
        # Адрес воркера через шов, не через Docker из `web` (OPS-01, D-07); внутри
        # `try`, чтобы отказ шва лёг в прежнюю строку «Ошибка соединения» (D-08).
        endpoint = await worker_control.ensure_worker(worker_control.CHANNEL_WA, account.id)
        messenger = WhatsAppMessenger(session_id=session_id, bridge_url=endpoint)
        is_connected = await messenger.check_connection()
        if is_connected:
            # Номер и `syncing` уходят ОДНИМ коммитом (D-01). Захват — в собственной
            # обёртке с сейвпоинтом (внутри помощника): сбой в общем `try` ниже дал бы
            # «Ошибку соединения» и вечный `connecting` (D-05, Pitfall 5). Номер
            # читается одним дополнительным GET, без повтора (D-15), а шаг
            # «Подключено» его не показывает (D-12). `account_id` снят заранее: после
            # отката сейвпоинта чтение атрибута объекта от его загрузки не зависит.
            account_id = account.id
            reported_phone = await messenger.get_own_phone()
            await capture_connect_phone(db, account_id, reported_phone)
            account.credentials = session_id
            await _queue_account_sync(db, account)

            return _connect_status("connected", "WhatsApp")

        # Not connected — get fresh QR
        qr_data = await messenger.get_qr()
        qr = qr_data.get("qr")

        if qr:
            return _connect_status("qr", qr, "WhatsApp")

        return _connect_status("notice", "Ожидание...", "warning")

    except Exception as e:
        import structlog
        structlog.get_logger().error("wa_connect_status_error", error=str(e), exc_info=True)
        return _connect_status("notice", "Ошибка соединения с WA Bridge")


@router.get("/accounts/connect/max", response_class=HTMLResponse)
async def accounts_connect_max_page(
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Show phone input form for MAX connection."""
    user = await get_user_from_cookie(request, db, settings)
    if not user:
        return RedirectResponse(url="/login", status_code=302)

    # Check if user already has an active or syncing MAX account
    existing = await db.execute(
        select(MessengerAccount).where(
            MessengerAccount.user_id == user.id,
            MessengerAccount.type == "max",
            MessengerAccount.status.in_(["active", "syncing"]),
        )
    )
    if existing.scalar_one_or_none():
        return RedirectResponse(url="/accounts", status_code=302)

    # Clean up stale connecting/failed accounts
    stale = await db.execute(
        select(MessengerAccount).where(
            MessengerAccount.user_id == user.id,
            MessengerAccount.type == "max",
            MessengerAccount.status.in_(["connecting", "sync_failed"]),
        )
    )
    for old in stale.scalars().all():
        # issue #35: расписания сохраняются и приостанавливаются, а не удаляются
        await detach_schedules_from_account(db, old.id)
        await db.delete(old)
    await db.commit()

    return templates.TemplateResponse(
        "accounts/connect_max.html",
        {
            "request": request,
            "user": user,
            "is_admin": check_is_admin(user, settings),
            "active_page": "accounts",
            "step": "phone",
        },
    )


MAX_CONNECT_STEP_TEMPLATE = "accounts/includes/max_connect_step.html"


def _max_step_markup(
    *,
    step: str,
    qr_code: str | None = None,
    error: str | None = None,
    phone: str = "",
) -> str:
    """Содержимое контейнера шага мастера MAX, собранное ОКРУЖЕНИЕМ ШАБЛОНОВ.

    ⚠️ ФОРМА ВЗЯТА У `app/pages/profile.py` И ОСНОВАНИЕ ТО ЖЕ: шаблон шага
    берётся из окружения и рендерится, а не склеивается строкой. Разметка шага
    объявлена ОДИН раз, включаемым шаблоном, которым рисуется и страница
    мастера, — вторая копия здесь разошлась бы с первой молча.

    ⚠️ ЭКРАНИРОВАНИЕ ОБЕСПЕЧИВАЕТ ОКРУЖЕНИЕ, А НЕ ЭТОТ ПОМОЩНИК (T-11-31). В
    отличие от часового пояса профиля, номер телефона — свободный текст, и на
    ветке ошибки он ПОПАДАЕТ в документ: безопасность здесь держится
    автоэкранированием макроса поля, а не недостижимостью. Значение уезжает в
    шаблон параметром и ни на одном шаге не объявляется готовой разметкой.
    """
    return templates.env.get_template(MAX_CONNECT_STEP_TEMPLATE).render(
        connected=False, step=step, qr_code=qr_code, error=error, phone=phone
    )


@router.post("/accounts/connect/max/start", response_class=HTMLResponse)
async def accounts_connect_max_start(
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Receive phone, create account, start session, show QR.

    ⚠️ НА СЛОЕ ОТВЕТА С ПЛАНА 11-18 — ПОСЛЕДНИЙ ОБРАБОТЧИК ФАЗЫ 11 (FORM-03).
    На htmx старт отвечает 200 и СОДЕРЖИМЫМ контейнера шага мастера
    (`#max-connect-step`): шаг QR с узлом опроса статуса либо шаг с ошибкой
    подключения (D-02). «Нет сессии» уходит переходом на `/login`.

    ⚠️ НЕВЕРНЫЙ И ПУСТОЙ ТЕЛЕФОН ОТВЕЧАЮТ 422 ТЕКСТОМ `PhoneError` (Фаза 19,
    D-09; PHONE-14). Поле разбирает `normalize_manual`: и пустой ввод, и
    неверный, и слишком длинный дают один из `PHONE_ERROR_MESSAGES` с примером
    написания. 422 уходит на обоих транспортах: без htmx — страницей мастера,
    на htmx — фрагментом шага телефона; оба несут текст ошибки и ПРИСЛАННОЕ
    значение в поле (эхо автоэкранировано макросом поля). Введённое в текст
    ошибки НЕ подставляется (D-18 Фазы 16, PHONE-21). Поле читается из тела
    формы самим обработчиком, а не сигнатурой, поэтому и ОТСУТСТВУЮЩЕЕ поле идёт
    этой же веткой, а не отказом валидации фреймворка. Прежний текст абзаца —
    «до Фазы 19: пустой телефон — второй и последний авторский 422 фазы 11;
    номер из одних пробелов отвечал 422 текстом "Введите номер телефона", любой
    непустой текст шёл дальше к QR, а в `credentials` ложился сырой ввод».

    ⚠️ В `credentials` И ВОРКЕРУ УХОДИТ НОРМАЛИЗОВАННЫЙ E.164 (D-10). Номер
    формы — ЗАПАСНЫЙ источник опроса статуса (план 19-07): опросчик читает его
    строгим нормализатором писателя, который отвергает даже плейсхолдер поля,
    поэтому сырой ввод здесь не хранится. Колонку номера старт НЕ пишет — ни
    писателем, ни мимо него: номер формы, записанный при POST, заблокировал бы
    номер, сообщённый самим MAX (писатель пишет только неизвестный номер).

    ⚠️ АДРЕС ДЕГРАДАЦИИ УСПЕХА — `/accounts`, И ОН ВЫБРАН ИЗМЕРЕНИЕМ (решение
    планировщика, обратимое). Прежде путь без JavaScript получал страницу QR
    прямо в ответ на POST. Прочитано по коду: подключение завершает ТОЛЬКО опрос
    htmx `accounts_connect_max_status` — без JavaScript мастер не завершался и
    раньше, — а GET `/accounts/connect/max` удаляет аккаунты в статусе
    `connecting`, то есть приземление на мастер уничтожило бы только что
    заведённую запись. Экран аккаунтов показывает аккаунт любого статуса, и
    запись там видна. Ни одной работавшей возможности приземление не отнимает.

    ⚠️ ПЯТИСЕКУНДНОЕ ОЖИДАНИЕ СОХРАНЕНО. Мосту нужно время между стартом сессии
    и выдачей QR; поэтому запрос длится не меньше пяти секунд, и блокировка
    кнопки с индикатором ожидания видны на каждом нажатии.
    """
    user = await get_user_from_cookie(request, db, settings)
    if not user:
        return await respond(request, redirect="/login")

    form = await request.form()
    submitted = str(form.get("phone") or "")
    try:
        phone = normalize_manual(submitted)
    except PhoneError as exc:
        field_error = str(exc)

        async def _page() -> HTMLResponse:
            """Страница мастера с ошибкой поля — путь деградации ошибки заполнения."""
            return templates.TemplateResponse(
                "accounts/connect_max.html",
                {
                    "request": request,
                    "user": user,
                    "is_admin": check_is_admin(user, settings),
                    "active_page": "accounts",
                    "step": "phone",
                    "error": field_error,
                    "phone": submitted,
                },
            )

        async def _fragment() -> HTMLResponse:
            """Тот же включаемый шаг с тем же контекстом — без шелла."""
            return HTMLResponse(
                _max_step_markup(step="phone", error=field_error, phone=submitted)
            )

        return await respond_field_error(request, page=_page, fragment=_fragment)

    # Reuse existing "connecting" MAX account or create a new one
    account = await _connecting_max_account(db, user.id)
    if account:
        account.credentials = phone
        await db.commit()
    else:
        account = MessengerAccount(
            user_id=user.id,
            type="max",
            credentials=phone,
            status="connecting",
        )
        db.add(account)
        await db.commit()
        await db.refresh(account)

    session_id = str(account.id)

    qr_code = None
    error = None

    try:
        # Адрес воркера через шов, не через Docker из `web` (OPS-01, D-07); внутри
        # `try`, чтобы отказ шва лёг в прежнюю строку ошибки подключения (D-08).
        endpoint = await worker_control.ensure_worker(worker_control.CHANNEL_MAX, account.id)
        messenger = MaxMessenger(session_id=session_id, bridge_url=endpoint)
        await messenger.start_session(phone=phone)
        import asyncio
        await asyncio.sleep(5)
        qr_data = await messenger.get_qr()
        qr_link = qr_data.get("qr")
        if qr_link:
            qr_code = _generate_qr_base64(qr_link)
    except Exception as e:
        error = f"Ошибка подключения к MAX: {e}"

    async def _step() -> HTMLResponse:
        """Шаг QR (или шаг с ошибкой подключения) — содержимое контейнера шага."""
        return HTMLResponse(_max_step_markup(step="qr", qr_code=qr_code, error=error))

    return await respond(request, redirect="/accounts", fragment=_step)


async def _connecting_max_account(db: AsyncSession, user_id: int) -> MessengerAccount | None:
    return await db.scalar(
        select(MessengerAccount).where(
            MessengerAccount.user_id == user_id,
            MessengerAccount.type == "max",
            MessengerAccount.status == "connecting",
        ).order_by(MessengerAccount.id).limit(1)
    )


@router.get("/accounts/connect/max/status", response_class=HTMLResponse)
async def accounts_connect_max_status(
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """HTMX polling endpoint for MAX connection status."""
    user = await get_user_from_cookie(request, db, settings)
    if not user:
        return _connect_status("notice", "Не авторизован")

    account = await _connecting_max_account(db, user.id)
    if not account:
        return _connect_status("notice", "Нет активной сессии подключения")

    session_id = str(account.id)

    try:
        # Адрес воркера через шов, не через Docker из `web` (OPS-01, D-07); внутри
        # `try`, чтобы отказ шва лёг в прежнюю строку «Ошибка соединения» (D-08).
        endpoint = await worker_control.ensure_worker(worker_control.CHANNEL_MAX, account.id)
        messenger = MaxMessenger(session_id=session_id, bridge_url=endpoint)
        is_connected = await messenger.check_connection()
        if is_connected:
            # Сначала номер, который сообщил сам MAX; не сообщил (воркер старого
            # образа, `phone: null`) — номер из формы подключения как автоматический
            # (D-10, решение владельца OQ1). Форма хранит его в `credentials` строки
            # `connecting` как E.164 (план 19-06), поэтому читается ДО перезаписи
            # `session_id`. Номер и `syncing` уходят одним коммитом (D-01); захват —
            # в собственной обёртке с сейвпоинтом (внутри помощника): сбой в общем
            # `try` ниже дал бы «Ошибку соединения» и вечный `connecting` (D-05).
            # Номер читается одним дополнительным GET, без повтора (D-15), а шаг
            # «Подключено» его не показывает (D-12). `account_id` снят заранее.
            account_id = account.id
            entered_phone = account.credentials
            reported_phone = await messenger.get_own_phone()
            await capture_connect_phone(db, account_id, reported_phone, entered_phone)
            account.credentials = session_id
            await _queue_account_sync(db, account)

            return _connect_status("connected", "MAX")

        qr_data = await messenger.get_qr()
        status = qr_data.get("status")
        challenge = qr_data.get("challenge")
        if status in {"password_required", "password_rejected"} and isinstance(challenge, str):
            error = "MAX не принял пароль. Попробуйте ещё раз." if status == "password_rejected" else None
            # Stop the poll and replace its node so it can't overwrite password input.
            return _connect_status(
                "max_password", challenge, error, status_code=286,
                headers={"HX-Reswap": "outerHTML", "Cache-Control": "no-store"},
            )
        if status == "password_verifying":
            return _connect_status("notice", "Проверяем пароль MAX…", "warning")
        if status in {"failed", "not_found"}:
            return _connect_status("max_retry", status_code=286)

        qr_link = qr_data.get("qr")

        if qr_link:
            qr_img = _generate_qr_base64(qr_link)
            return _connect_status("qr", qr_img, "MAX", "Отсканируйте QR-код в приложении MAX")

        return _connect_status("notice", "Ожидание...", "warning")

    except Exception as e:
        import structlog
        structlog.get_logger().error("max_connect_status_error", error=str(e), exc_info=True)
        return _connect_status("notice", "Ошибка соединения с MAX")


@router.post("/accounts/connect/max/password", response_class=HTMLResponse)
async def accounts_connect_max_password(
    request: Request,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    user = await get_user_from_cookie(request, db, settings)
    if not user:
        return await respond(request, redirect="/login")
    if not is_same_origin(request):
        return Response(status_code=403)

    account = await _connecting_max_account(db, user.id)
    if account is None:
        return await respond(request, redirect="/accounts")

    form = await request.form()
    challenge = form.get("challenge")
    password = form.get("password")
    if not isinstance(challenge, str) or not isinstance(password, str) or not 1 <= len(password) <= 1024:
        async def invalid_password() -> HTMLResponse:
            return _connect_status(
                "max_password", challenge if isinstance(challenge, str) else "",
                "Введите пароль двухфакторной защиты MAX.", headers={"Cache-Control": "no-store"},
            )

        return await respond(request, redirect="/accounts", fragment=invalid_password)

    try:
        endpoint = await worker_control.ensure_worker(worker_control.CHANNEL_MAX, account.id)
        messenger = MaxMessenger(session_id=str(account.id), bridge_url=endpoint)
        accepted = await messenger.submit_password(challenge, password)
    except Exception as exc:
        logger.warning("max_connect_password_error", error_type=type(exc).__name__)
        accepted = False

    async def poll() -> HTMLResponse:
        message = "Проверяем пароль MAX…" if accepted else "Обновляем статус подключения MAX…"
        return _connect_status("max_poll", message, headers={"Cache-Control": "no-store"})

    return await respond(request, redirect="/accounts", fragment=poll)


@router.get("/accounts/{account_id}/sync-status", response_class=HTMLResponse)
async def accounts_sync_status(
    request: Request,
    account_id: IdPath,
    # D-15: параметр компоновки принимается и игнорируется — см. app/pages/ads.py
    layout: str | None = Query(None),
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """HTMX polling endpoint: reads account status from DB (Celery task updates it)."""
    user = await get_user_from_cookie(request, db, settings)
    if not user:
        return _connect_status("notice", "Не авторизован")

    # Используем application-слой для чтения актуального статуса.
    view = await get_sync_status_view(db, user.id, account_id)
    if view is None:
        return _connect_status("notice", "Аккаунт не найден")

    if view.status in ("active", "sync_failed", "syncing"):
        stats_map = await _get_account_stats(db, user.id, [account_id]) if view.status == "active" else {}
        stats = stats_map.get(account_id, {}) if view.status == "active" else {}
        # Подпись номера (Фаза 17, D-14, D-18): номер приносит `view.phone`, признак
        # двойника — строки пользователя одним `SELECT` на ответ. Подпись уходит
        # во фрагмент ОБЪЕКТОМ: ключ, которого нет, при мягком `Undefined` печатал
        # бы пустоту, а обращение к полю отсутствующего объекта падает громко.
        # Строится только после `view is not None` — владение проверил
        # `get_sync_status_view`, чужой аккаунт сюда не доходит (T-17-05).
        rows = await load_account_rows(db, user.id)
        acct_label = label_of(AccountRow(account_id, view.messenger_type, view.phone, view.phone_is_manual), rows)
        html = templates.env.get_template("accounts/partials/sync_status_card.html").render(
            account_id=account_id,
            status=view.status,
            messenger_type=view.messenger_type,
            user=user,
            stats=stats,
            acct_label=acct_label,
        )
        return HTMLResponse(html)

    return HTMLResponse("")


@router.post("/accounts/{account_id}/retry-sync")
async def accounts_retry_sync(
    request: Request,
    account_id: PostIdPath,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Повторный запуск упавшей синхронизации групп.

    Фаза 11, план 11-16 (FORM-04, D-02): действие НАВИГАЦИОННОЕ — нажатие уводит
    на экран групп аккаунта, и все три выхода идут слоем ответа. Без htmx — 302,
    с htmx — 204 и `HX-Location` на тот же адрес посимвольно. Заявки на
    синхронизацию (`_SYNC_IN_FLIGHT`) этот вход не занимает, поэтому освобождать
    на выходах нечего.
    """
    user = await get_user_from_cookie(request, db, settings)
    if not user:
        return await respond(request, redirect="/login")

    # ГРАНИЦА ИДЕНТИФИКАТОРА — ПЕРВЫМ ИСПОЛЬЗОВАНИЕМ ПАРАМЕТРА (Фаза 11, план
    # 11-17, D-07). Параметр объявлен POST-псевдонимом без границы на сигнатуре:
    # отказ валидации фреймворка отвечал бы телом `{"detail": …}` без заголовка
    # перехода, в обход слоя ответа. Проверка стоит ДО первой выборки: величина
    # вне колонки, ушедшая операндом запроса, роняет обработчик отказом драйвера
    # (`DataError` на боевом PostgreSQL). Ветка та же, что у несуществующего либо
    # чужого аккаунта.
    account = None
    if id_in_column(account_id):
        result = await db.execute(
            select(MessengerAccount).where(
                MessengerAccount.id == account_id,
                MessengerAccount.user_id == user.id,
                MessengerAccount.type.in_(["wa", "max"]),
            )
        )
        account = result.scalar_one_or_none()
    if not account:
        return await respond(request, redirect="/accounts")

    restart_sync = True
    try:
        endpoint = await worker_control.ensure_worker(account.type, account.id)
    except worker_control.WorkerUnavailable:
        # Фоновая задача сама запустит повтор после получения адреса воркера.
        pass
    else:
        session_id = str(account.id)
        if account.type == "max":
            messenger = MaxMessenger(session_id=session_id, bridge_url=endpoint)
        else:
            messenger = WhatsAppMessenger(session_id=session_id, bridge_url=endpoint)
        reply = await messenger.retry_sync()
        restart_sync = reply.get("status") not in {"already_syncing", "sync_started", "ok"}

    await _queue_account_sync(db, account, restart_sync=restart_sync)

    # Повторный запуск нажимают с экрана групп аккаунта — туда же и возвращаем.
    return await respond(request, redirect=f"/accounts/{account_id}/groups")


async def _queue_account_sync(
    db: AsyncSession, account: MessengerAccount, *, restart_sync: bool = False,
) -> None:
    account.status = "syncing"
    await db.commit()
    try:
        await worker_control.enqueue_group_sync(account.type, account.id, restart_sync=restart_sync)
    except worker_control.WorkerUnavailable:
        # Keep the retry action available if no polling task can be queued.
        await db.refresh(account, ["status"])
        if account.status == "syncing":
            await record_sync_failure(db, account, UNEXPECTED_FAILURE_MESSAGE)
            account.status = "sync_failed"
            await db.commit()


# Аккаунты, синхронизация которых идёт прямо сейчас в ЭТОМ процессе. Реестр —
# в памяти, а не в БД; обоснование формы, её границы и угроза T-03-36 записаны
# у точки занятия заявки в accounts_sync_groups ниже.
_SYNC_IN_FLIGHT: set[int] = set()


def _claim_sync_slot(account_id: int) -> bool:
    """Занимает заявку на синхронизацию аккаунта. `False` — заявка уже занята.

    Функция СИНХРОННАЯ и не содержит ни одного `await` намеренно: между
    проверкой и добавлением не должно быть точки переключения задач, иначе
    гонка вернётся ровно туда, откуда её убирают.
    """
    if account_id in _SYNC_IN_FLIGHT:
        return False
    _SYNC_IN_FLIGHT.add(account_id)
    return True


def _release_sync_slot(account_id: int) -> None:
    """Освобождает заявку. К БД не обращается и отказать не может.

    Вызывается из `finally` — в том числе после `IntegrityError`, когда сессия
    непригодна ни для чего, кроме отката. Именно поэтому освобождение не имеет
    права зависеть от состояния сессии. `discard`, а не `remove`: повторный
    вызов обязан быть безобидным.
    """
    _SYNC_IN_FLIGHT.discard(account_id)


@router.post("/accounts/{account_id}/sync-groups")
async def accounts_sync_groups(
    request: Request,
    account_id: PostIdPath,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Синхронизация состава групп аккаунта прямо в запросе.

    Фаза 11, план 11-17 (FORM-04, D-02): действие НАВИГАЦИОННОЕ — состав групп
    заменяется целиком, и нажатие уводит на экран групп аккаунта. Все выходы идут
    слоем ответа: без htmx — 302, с htmx — 204 и `HX-Location` на тот же адрес
    посимвольно.

    ⚠️ ЗАЯВКА `_SYNC_IN_FLIGHT` ОСВОБОЖДАЕТСЯ НА КАЖДОМ ВЫХОДЕ ПОСЛЕ ЕЁ ЗАНЯТИЯ
    (Pitfall 8, T-11-28). Поэтому КАЖДЫЙ `return await respond(...)` после
    `_claim_sync_slot` стоит ВНУТРИ внешнего `try`, чей `finally` освобождает, и
    сборка ответа до входа в `try` не выносится: выход, минующий `finally`,
    запер бы аккаунт до перезапуска процесса. Выходы ДО занятия (нет сессии,
    аккаунта нет, тип не поддержан, статус `syncing`, заявка уже занята) заявку
    не брали и не освобождают — иначе отказанный запрос снял бы чужую заявку.
    Оба свойства стерегут тесты `test_sync_groups_over_htmx_*` в
    `tests/test_routes/test_sync_groups.py` поведением, а не только кодом ответа.
    """
    user = await get_user_from_cookie(request, db, settings)
    if not user:
        return await respond(request, redirect="/login")

    # ГРАНИЦА ИДЕНТИФИКАТОРА — ПЕРВЫМ ИСПОЛЬЗОВАНИЕМ ПАРАМЕТРА (Фаза 11, план
    # 11-17, D-07). Параметр объявлен POST-псевдонимом без границы на сигнатуре:
    # отказ валидации фреймворка отвечал бы телом `{"detail": …}` без заголовка
    # перехода, в обход слоя ответа. Проверка стоит ДО первой выборки: величина
    # вне колонки, ушедшая операндом запроса, роняет обработчик отказом драйвера
    # (`DataError` на боевом PostgreSQL). Ветка та же, что у несуществующего либо
    # чужого аккаунта.
    # ⚠️ И ДО ЗАНЯТИЯ ЗАЯВКИ `_SYNC_IN_FLIGHT` ниже: негодная величина уходит
    # веткой «аккаунта нет», не взяв заявки, и освобождать ей нечего.
    account = None
    if id_in_column(account_id):
        result = await db.execute(
            select(MessengerAccount).where(
                MessengerAccount.id == account_id,
                MessengerAccount.user_id == user.id,
            )
        )
        account = result.scalar_one_or_none()
    # Адрес несуществующего экрана предлагать нечему: аккаунт, не разрешённый в
    # собственный аккаунт пользователя, уводит на список аккаунтов. Все
    # остальные ветки возвращают пользователя туда, откуда он нажал кнопку.
    if not account:
        return await respond(request, redirect="/accounts")

    account_groups_url = f"/accounts/{account_id}/groups"

    if account.type not in ("tg_user", "wa", "max"):
        return await respond(request, redirect=account_groups_url)

    # Guard повторного запуска, ступень ПЕРВАЯ — поверх ФОНОВЫХ путей.
    #
    # Обработчик нигде не выставляет `syncing` — синхронизация выполняется
    # синхронно, прямо здесь; значение `syncing` ставят фоновые пути
    # (accounts_retry_sync, accounts_connect_*_status), и эта проверка отсекает
    # страничный запуск, пока работает один из них. Двойное нажатие она не
    # закрывает и закрыть не может: два одновременных POST-а для tg_user оба
    # читают `active` и оба проходят. Его закрывает ступень вторая.
    if account.status == "syncing":
        return await respond(request, redirect=account_groups_url)

    # Guard повторного запуска, ступень ВТОРАЯ — внутрипроцессная заявка.
    #
    # ПОЧЕМУ ЗАЯВКА НЕ ПИШЕТСЯ В `MessengerAccount.status`. Диспетчеризация
    # отправок пропускает аккаунт с неактивным статусом в ДВУХ местах, и оба
    # теряют подошедшую отправку, но ПО-РАЗНОМУ:
    #
    #   - app/application/scheduling/use_cases.py:98 — условие внутри отбора
    #     расписаний. Ветка не откладывает слот, а пересчитывает `next_run_at`
    #     вперёд и делает `continue`: слот исчезает БЕЗ СЛЕДА, ни строки в
    #     истории, ни отметки. Потеря МОЛЧАЛИВАЯ;
    #   - app/application/scheduling/use_cases.py:280 — то же условие уже в
    #     самой отправке. Ветка пишет строку SendLog со
    #     `status="account_disconnected"`, коммитит и прекращает обработку:
    #     отправка тоже не состоится, но след в истории остаётся. Потеря
    #     ВИДИМАЯ. Пересчёта `next_run_at` здесь НЕТ — это другое место.
    #
    # Окно — вся длительность get_groups() на аккаунте с сотнями чатов. Запись
    # `syncing` на это время внесла бы регрессию хуже закрываемого дефекта:
    # отправка, которую настроил пользователь, не случилась бы.
    #
    # ПОЧЕМУ ВЕЧНОЙ БЛОКИРОВКИ НЕ БЫВАЕТ. Заявка живёт в памяти процесса.
    # Запрос, умерший между «занял» и «освободил», оставил бы аккаунт в
    # `syncing` навсегда — фоновой задачи-уборщика на этом пути нет; реестр же
    # стирается вместе с процессом по построению. Это прямой ответ на
    # возражение, ради которого статус здесь раньше не занимали.
    #
    # ГРАНИЦЫ КОНТРОЛЯ — угроза T-03-36, два РАЗНЫХ направления.
    #
    # (а) Заявка покрывает весь HTTP-трафик, пока приложение раскладывается
    # ОДНИМ воркером uvicorn: флаг числа воркеров не задан ни в Dockerfile:30,
    # ни в docker-compose.yml:25, ни в docker-compose.prod.yml:78, ни в
    # justfile:11, а сервис `web` вдобавок несёт `container_name`
    # (docker-compose.yml:26, docker-compose.prod.yml:79) и репликами не
    # масштабируется без правки файла раскладки. При увеличении числа
    # процессов заявка вырождается в защиту НА ПРОЦЕСС.
    #
    # (б) Отдельно от (а) и без смешения с ним: фоновый путь заявка не видит
    # УЖЕ СЕГОДНЯ. Тот же apply_group_resync вызывается из `_sync_groups_async`
    # (app/worker/tasks.py:300, вызов хелпера :331), а celery-worker-telegram
    # раскладывается двумя репликами (docker-compose.yml:61-62). Сверх того
    # страничный путь по построению не пишет `account.status`, поэтому фоновый
    # повтор синка, запущенный через accounts_retry_sync во время идущего
    # страничного, внутрипроцессной заявкой не блокируется.
    #
    # Кросс-процессным запасом для ОБОИХ направлений остаются
    # uq_groups_account_external (ревизия 0015) и ветка IntegrityError ниже:
    # они исключают дублирующие СТРОКИ, но не дублирующий внешний запрос.
    if not _claim_sync_slot(account_id):
        return await respond(request, redirect=account_groups_url)

    # ВСЁ, что ниже занятия заявки, обёрнуто внешним `try`: заявка обязана
    # освобождаться на КАЖДОМ выходе обработчика — успешном возврате, узком
    # `except`, широком `except` и ветке конфликта уникальности. Иначе
    # пользователь остался бы без синхронизации до перезапуска процесса.
    try:
        # Протоколы обращения к мессенджерам не меняются: те же конструкторы и
        # тот же единственный get_groups() в каждой ветке. Новое здесь только
        # одно — отказ внешней системы записывается на аккаунт, а не теряется
        # 500-й.
        #
        # Ветка отказа ДОСТИЖИМА только потому, что адаптеры больше не глушат
        # исключение и не возвращают вместо него пустой список:
        # `MessengerFetchError` — это «состав групп получить не удалось», и оно
        # отличимо от «групп нет». Пока адаптеры возвращали `[]`, этот except не
        # срабатывал никогда, а сбой моста доезжал до переинвентаризации
        # сводкой успеха.
        try:
            if account.type == "tg_user":
                messenger = TelegramUserMessenger(
                    session_string=account.credentials,
                    api_id=settings.telegram_api_id,
                    api_hash=settings.telegram_api_hash,
                )
                fetched_groups = await messenger.get_groups()
                messenger_type = "tg_user"

            elif account.type == "wa":
                # Фаза 22, D-07: адрес воркера — от шва (очередь Celery), а не из
                # Docker в процессе `web`; `bridge_url=` передан явно.
                endpoint = await worker_control.ensure_worker(worker_control.CHANNEL_WA, account.id)
                messenger = WhatsAppMessenger(session_id=str(account.id), bridge_url=endpoint)
                fetched_groups = await messenger.get_groups()
                messenger_type = "wa"

            elif account.type == "max":
                endpoint = await worker_control.ensure_worker(worker_control.CHANNEL_MAX, account.id)
                messenger = MaxMessenger(session_id=str(account.id), bridge_url=endpoint)
                fetched_groups = await messenger.get_groups()
                messenger_type = "max"

        except MessengerFetchError as e:
            import structlog
            structlog.get_logger().error(
                "sync_groups_fetch_failed",
                account_id=account_id,
                account_type=account.type,
                error=str(e),
                exc_info=True,
            )
            # Пишется сообщение исключения, а не строка подключения (T-03-17).
            await record_sync_failure(db, account, str(e) or e.__class__.__name__)
            await db.commit()
            return await respond(request, redirect=account_groups_url)

        except Exception as e:
            # Широкий except СОХРАНЁН намеренно и стоит ПОСЛЕ узкого: отказ на
            # конструкторе адаптера или на запуске wa-worker (RuntimeError из
            # свойства `bridge_url`) случается ДО запроса за составом групп, и
            # он тоже обязан лечь сводкой на аккаунт, а не пятисоткой. Сузить
            # блок до одного `MessengerFetchError` означало бы вернуть на экран
            # стек-трейс там, где раньше была красная плашка.
            # С Фазы 22 (D-08) сюда же приходит `WorkerUnavailable` шва
            # `worker_control.ensure_worker`: воркер не поднялся вовремя — отказ
            # ложится на аккаунт своей строкой этой ветки, заявка освобождается
            # внешним `finally`.
            #
            # На аккаунт пишется СВОЙ текст, а не `str(e)`: сюда долетает что
            # угодно, включая `IntegrityError` с полным SQL и значениями
            # параметров, а шаблон печатает `error` пользователю дословно
            # (T-03-17). Исходный текст остаётся в логе строкой ниже — с
            # `exc_info=True`.
            import structlog
            structlog.get_logger().error(
                "sync_groups_failed",
                account_id=account_id,
                account_type=account.type,
                error=str(e),
                exc_info=True,
            )
            await record_sync_failure(db, account, UNEXPECTED_FAILURE_MESSAGE)
            await db.commit()
            return await respond(request, redirect=account_groups_url)

        # Состав групп считает единственная реализация переинвентаризации —
        # та же, что у обеих фоновых задач (D-10, D-11, D-12). Транзакцией
        # по-прежнему управляет обработчик: хелпер не коммитит.
        await apply_group_resync(
            db, account, fetched_groups, messenger_type=messenger_type
        )
        try:
            await db.commit()
        except IntegrityError:
            # Сработало ограничение уровня схемы (uq_groups_account_external):
            # состав групп этого аккаунта уже записал параллельный запрос — та
            # самая гонка двойного нажатия, ради которой ограничение и заведено
            # (см. комментарий к guard выше). Заявка выше сужает окно этой
            # гонки до межпроцессного, но не закрывает его: ограничение схемы
            # остаётся последним рубежом. До этой ветки исключение уходило в
            # generic_error_handler, и пользователь, отправивший обычную
            # HTML-форму, получал `{"detail": "Internal server error"}` — сырой
            # JSON вместо страницы, причём на аккаунт не ложилось НИЧЕГО: у
            # отказа не оставалось следа в UI. Это противоречило правилу,
            # объявленному широким except выше: «отказ обязан лечь сводкой на
            # аккаунт, а не пятисоткой».
            #
            # Откат обязателен: после IntegrityError сессия непригодна ни для
            # чего, кроме rollback, — и объект аккаунта после него приходится
            # получать заново.
            await db.rollback()
            import structlog
            # В событие идут только собственные значения обработчика: после
            # отката атрибуты `account` просрочены, и обращение к ним потянуло
            # бы ленивую догрузку вне greenlet-контекста — то есть новое
            # исключение внутри обработчика исключения.
            structlog.get_logger().warning(
                "sync_groups_conflict", account_id=account_id
            )
            account = await db.get(MessengerAccount, account_id)
            if account:
                await record_sync_failure(
                    db, account, "Синхронизация уже выполнялась — откройте экран заново"
                )
                await db.commit()
        return await respond(request, redirect=account_groups_url)
    finally:
        _release_sync_slot(account_id)


@router.post("/accounts/{account_id}/delete")
async def accounts_delete(
    request: Request,
    account_id: PostIdPath,
    db: AsyncSession = Depends(get_db),
    settings: Settings = Depends(get_settings),
):
    """Удаление аккаунта мессенджера из карточки списка. Необратимо.

    ⚠️ ФОРМА ОТВЕТА — ПЕРЕХОД, И ЭТО ОБЪЯВЛЕННОЕ ИЗЪЯТИЕ, А НЕ КЛАСС ДЕЙСТВИЯ.
    Действие убирает строку с экрана, который ОСТАЁТСЯ, то есть по правилу
    выбора формы ответа принадлежало бы фрагментному пути. Основание изъятия
    ИЗМЕРЕНО: обе копии разметки порции раздела просят следующую порцию
    СМЕЩЁННЫМ курсором, и фрагментное удаление сдвинуло бы список — следующая
    порция пропустила бы ровно одну карточку. Изъятие записано перечнем с
    обоснованием, фазой-снимателем и условием снятия
    (`OFFSET_CURSOR_EXCEPTIONS` в `tests/test_pages/test_htmx_gates.py`), а не
    оставлено умолчанием: снять его можно ТОЛЬКО вместе с переводом курсора на
    ключ последней строки.

    ⚠️ СОБСТВЕННОГО ОТВЕТА-ПЕРЕНАПРАВЛЕНИЯ ЗДЕСЬ НЕТ НИ В ОДНОЙ ВЕТКЕ, ВКЛЮЧАЯ
    «НЕТ СЕССИИ» (G-2): два решения об одной форме ответа означают, что какое из
    них исполнится, решает ветка, — то есть путь деградации снова перестаёт быть
    обязательным. Форма 302 при этом не теряется, её строит сам слой ответа.

    Код исхода на успехе НЕ выдаётся (D-03): исчезнувшая карточка и есть ответ,
    а плашка на каждый успех превратила бы обратную связь в шум.
    """
    user = await get_user_from_cookie(request, db, settings)
    if not user:
        return await respond(request, redirect="/login")

    # СВЕРКА ИСТОЧНИКА (`WR-07`, ревизия 2026-09-04; прецедент — `CR-02` ревизии
    # Фазы 6, закрывшей ту же
    # асимметрию у административного удаления пользователя). ГДЕ ОНА СТОИ́Т — сказано ОДИН РАЗ НА ПРОЕКТ, константой
    # `ORIGIN_CHECK_BOUNDARY` (`app/pages/common.py`, канон заведён планом
    # 10-25); текст канона здесь НЕ ПОВТОРЯЕТСЯ, площадка переведена на ССЫЛКУ
    # планом 10-32 (`WR-02`, ревизия 2026-09-07). Чужому источнику причина
    # отказа не сообщается, и отказ по происхождению не имеет права стать
    # признаком существования строки.
    if not is_same_origin(request):
        return Response(status_code=403)

    # ГРАНИЦА ИДЕНТИФИКАТОРА — ПЕРВЫМ ИСПОЛЬЗОВАНИЕМ ПАРАМЕТРА, ПОСЛЕ СВЕРКИ
    # ИСТОЧНИКА (она идентификатора не читает) и ДО удаления (Фаза 11, план 11-17,
    # D-07). Величина вне колонки ничего не удаляет и уходит тем же переходом на
    # список аккаунтов, что несуществующий либо чужой аккаунт: удалять нечего.
    if id_in_column(account_id):
        await delete_account(db, user.id, account_id)
    return await respond(request, redirect="/accounts")
