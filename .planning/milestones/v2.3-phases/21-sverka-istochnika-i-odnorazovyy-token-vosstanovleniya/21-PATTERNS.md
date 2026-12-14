# Phase 21: Сверка источника и одноразовый токен восстановления - Pattern Map

**Mapped:** 2026-11-24
**Files analyzed:** 15 (9 изменяемых, 4 новых теста, 2 косвенно)
**Analogs found:** 15 / 15
**Источники:** 21-CONTEXT.md, 21-RESEARCH.md (прочитан по строкам 1-378; нарезка планов и красные наборы там же), код читан с file:line. Все аналоги — отслеживаемые git-файлы (`app/`, `tests/`), зеркал `.gsd/capabilities` нет.

## File Classification

| Файл | Роль | Поток данных | Ближайший аналог | Качество |
|------|------|--------------|------------------|----------|
| `app/pages/auth.py` (9 гардов) | страничный обработчик | request-response | `app/pages/auth.py::stop_impersonation` (:805-818) | exact |
| `app/pages/schedules.py` (3 гарда) | страничный обработчик | request-response | `app/pages/schedules.py::schedules_delete` (:1704-1714) | exact |
| `app/pages/auth.py` (`forgot_password_verify` / `_reset`) | страничный обработчик | request-response, токен | сам файл :1056, :1145-1198 | exact |
| `app/services/auth_service.py` (отпечаток) | сервис | transform | `create_verification_token` (:143-150), `create_access_token(..., *, actor_id)` | role-match |
| `tests/test_pages/test_htmx_gates.py` | тест-реестр | batch | запись `DECISION_OWNER_D01_F14` (:5435-5455, :3649, :5579) | exact |
| `tests/test_pages/test_origin_guard_on_destructive_routes.py` (числа) | тест-гейт | transform (AST) | сам файл :738, :761 | exact |
| `tests/test_pages/test_write_path_invariants.py` (числа) | тест-гейт | transform (AST) | импорт :106-110, :383 | exact |
| `tests/test_pages/test_auth_transport.py` | тест | request-response | правило :1726 | exact |
| `tests/test_pages/test_htmx_post_pairs.py` | тест | request-response | арранжировщик «новый пароль» (кует токен без отпечатка) | exact |
| `tests/test_services/test_auth_token.py` | тест | transform | `test_the_actor_parameter_is_keyword_only...` (:213) | exact |
| `tests/test_pages/test_origin_guard_on_form_routes.py` (new) | тест-гейт AST | transform | `test_origin_guard_on_destructive_routes.py` :423-483 + `test_admin_panel.py` :2808-2848 | exact |
| `tests/test_pages/test_origin_guard_auth_behaviour.py` (new) | тест | request-response | `test_impersonation.py:612-631` + фикстура `mail` из `test_send_code_parity.py:124-139` | role-match |
| `tests/test_pages/test_origin_guard_schedule_behaviour.py` (new) | тест | request-response | `test_schedule_ownership.py` (`_seed_ad`:52, `_seed_account`:60, `_seed_schedule`:68) | role-match |
| `tests/test_pages/test_reset_token_single_use.py` (new) | тест | request-response | `test_auth_transport.py` :584-640 (настоящий поток + токены) | role-match |

## Pattern Assignments

### `app/pages/auth.py`, 9 гардов (D-01, D-03)

**Analog:** `stop_impersonation`, `app/pages/auth.py:805-818`. Импорт `is_same_origin` уже есть (:31). Форма дословная (её сличают `guard_refusal_offences` и `ORIGIN_GUARD_REFUSAL = "return Response(status_code=403)"`):
```python
    if not is_same_origin(request):
        # ...комментарий допустим между if и return (регулярка контроля его переживает)
        return Response(status_code=403)
```
Правило размещения: ПЕРВАЯ инструкция тела после докстринга, выше `decode_verification_token`, `_address_has_account`, `select(User)` (у `login_submit` первое — `select(User)`). Зависимости (`forbid_when_impersonating` на `forgot-password/*`) остаются в сигнатуре. В каждом из девяти докстрингов ссылаться на `21-CONTEXT.md` D-01/D-03 и на `DECISION_OWNER_D01_F21`, как делает `stop_impersonation` для `DECISION_OWNER_D01_F14`.
Тесты слать с ПОЛНОЙ формой: `Form(...)` разбирается до тела, пропуск поля даст 422, а не 403.

### `app/pages/schedules.py`, 3 гарда (ORIG-02)

**Analog:** `schedules_delete`, `app/pages/schedules.py:1704-1714`: сначала блок `if not user: return await respond(request, redirect="/login")`, затем сверка:
```python
    if not is_same_origin(request):
        return Response(status_code=403)
```
Место — сразу после `if not user:`, до чтения целевой строки (канон `ORIGIN_CHECK_BOUNDARY`, `app/pages/common.py:736-747`). Ставить в `schedules_create`, `schedules_update`, `schedules_toggle`. Комментарий-ссылку на канон не пересказывать, а ссылаться, как :1708-1712.

### `app/services/auth_service.py` (D-02)

**Analog:** `create_verification_token`, :143-150 (сегодня `payload = {"email":..., "verified":..., "exp":..., "purpose":...}`) и именованный-только параметр `actor_id` у `create_access_token` (правило `test_auth_token.py:213`). Скопировать готовый набросок RESEARCH Pattern 2: `RESET_FINGERPRINT_CLAIM = "pwf"`, `password_fingerprint()` (HMAC-SHA256 от метки + `password_hash`, 32 hex), `password_fingerprint_matches()` (`hmac.compare_digest` по байтам, нестроковый claim = False), `create_verification_token(..., *, fingerprint: str | None = None)`. Без `fingerprint` нагрузка байт-в-байт прежняя (регистрационные токены :425, :465, :560, :643, :703 не трогать).

### `app/pages/auth.py`, `forgot_password_verify` и `forgot_password_reset` (RESET-01/02)

**Analog:** сам код. Выпуск подтверждённого токена сегодня (`:1056`):
```python
    verified_token = create_verification_token(email, settings.secret_key, verified=True, purpose="password_reset")
```
Здесь нужно прочитать хеш пользователя (учётка есть: токен выпускается только при `has_account`) и добавить `fingerprint=password_fingerprint(user.password_hash, settings.secret_key)`; не вводить различимых ответов до подтверждения (quick 261124-ei9).

В `forgot_password_reset` (:1145-1198) порядок: decode -> `verified/purpose` (:1169) -> `select(User)` (:1178, добавить `.with_for_update()`, прецедент `app/services/payment_service.py:908`) -> «Пользователь не найден.» (:1180) -> НОВАЯ сверка `password_fingerprint_matches(payload.get("pwf"), user.password_hash, ...)`, при несовпадении тот же экран «Ссылка устарела. Начните сброс пароля заново.» через `_screen_builders(request, "forgot_password", error=...)` + `respond_screen` (:1169-1176) -> длина пароля -> смена. Сверка ДО длины, иначе повтор старого токена с коротким паролем даст 422.

Ветка короткого пароля (:1186-1196, D-04): убрать выпуск `verified_token` на :1188 и передать в экран входящий `token=token`:
```python
        page, fragment = _screen_builders(
            request, "forgot_password_reset", email=email, token=token,
            error="Пароль должен быть не менее 6 символов",
        )
        return await respond_field_error(request, page=page, fragment=fragment)
```
Докстринг (:1157-1160, «токен — новый подтверждённый, как сегодня») обновить.

### `tests/test_pages/test_htmx_gates.py` (D-01, реестр)

**Analog:** запись `stop_impersonation` (:5435-5455) и состояние `DECISION_OWNER_D01_F14` (:3649):
```python
DECISION_OWNER_D01_F14 = (
    "РЕШЕНО ВЛАДЕЛЬЦЕМ: решение владельца 2026-09-22, `14-CONTEXT.md` D-01 — "
    "голый 403 ... остаётся именованным изъятием; продление D-08 Фазы 11"
```
Завести `DECISION_OWNER_D01_F21` по той же форме со ссылкой на `21-CONTEXT.md` D-01 (самостоятельное решение, не продление D-08/D-01 Ф.14; абзацы :3585-3604, :3632-3648 запрещают ставить им новые записи). Запись — `_OwnResponseExit(entry, kind, reason, lifting_condition=LIFTING_CONDITION_OWN_RESPONSE_RETURN, decision_state=DECISION_OWNER_D01_F21)` (класс :4992, пять полей); `reason` строится из `_OWN_RESPONSE_ORIGIN_GUARD + "..."`, цена названа следствием (своя страница шлёт `same-origin`, при сбое заголовков общая плашка, чужая форма получает 403). 12 записей. `OWN_RESPONSE_EXITS_DECLARED = 15` (:5579) -> 27 с датированной строкой «ЛЕТОПИСЬ ЧИСЛА» (:5551 и далее).

### Числа гейтов

`test_origin_guard_on_destructive_routes.py:738` `ORIGIN_GUARD_CALL_SITES_MEASURED = 15` -> 27; `:761` `GATE_UNIVERSE_HANDLERS_MEASURED = 10` -> 23 (RESEARCH §Q3; читают :893, :898 и `test_write_path_invariants.py:383`). НЕ добавлять второе изъятие по владению: `:681` `(ADMIN_MODULE,) = tuple(DESTRUCTIVE_ROUTE_OWNERSHIP_EXEMPTIONS)` уронит импорт. Рост сопровождать летописью рядом с существующей.

### `tests/test_pages/test_origin_guard_on_form_routes.py` (new, ORIG-01/02)

**Analog 1 (синтетика):** `test_origin_guard_on_destructive_routes.py:423-483`:
```python
_SYNTHETIC_ONE_UNGUARDED = '''
from fastapi import APIRouter, Request, Response
router = APIRouter()
@router.post("/widgets/{widget_id}/delete")
async def widgets_delete(request: Request):
    return Response(status_code=204)
...'''

def test_control_a_route_without_the_guard_is_named():
    found = _delete_handlers(_SYNTHETIC_ONE_UNGUARDED)
    assert set(found) == {"widgets_delete"}, ...
    missing = handlers_without_the_origin_guard("widgets.py", _SYNTHETIC_ONE_UNGUARDED)
    assert missing == {"widgets_delete"}, ...
```
Импортировать разборщики оттуда (прецедент межфайлового импорта `test_write_path_invariants.py:106-110`). Для вселенной «все POST модуля»: auth = 10, schedules без `/delete` = 3 (объявлены числами). Реестр имён auth: `login_submit`, `register_send_code`, `register_verify`, `register_resend_code`, `register_complete`, `stop_impersonation`, `forgot_password_send_code`, `forgot_password_verify`, `forgot_password_resend_code`, `forgot_password_reset`.

**Analog 2 (контроль на боевом исходнике):** `test_admin_panel.py:2808-2848`:
```python
    block = re.compile(
        r"[ \t]*if not " + ORIGIN_GUARD + r"\(request\):\n"
        r"(?:[ \t]*#.*\n)*"
        r"[ \t]*return Response\(status_code=403\)\n"
    )
    stripped, removed = block.subn("", original)
    assert removed == ADMIN_MUTATING_ROUTE_COUNT, ...
    assert ORIGIN_GUARD in stripped, ...
    missing = _admin_routes_without_the_origin_guard(stripped)
    assert len(missing) == ADMIN_MUTATING_ROUTE_COUNT, ...
```
Для auth: снимается 10 блоков, пропущено 10; для schedules: снимается 4 (с `delete`), пропущено 3. Добавить антивакуум на пустой набор (`test_admin`/destructive `:934-958`) и правило «гард — первая инструкция тела» (auth) / «сразу после `if not user:`» (schedules): канон в суите ничем не принуждается.

### `tests/test_pages/test_origin_guard_auth_behaviour.py` (new, D-07)

**Cross-origin идиома:** заголовок `{"sec-fetch-site": "cross-site"}` либо `Origin: https://evil.example` в `client.post(...)`; утверждения как в `test_impersonation.py:612-631`: `status_code == 403`, `refused.text == ""` (:2041), `"access_token" not in` cookies. Свой источник: `Sec-Fetch-Site: same-origin` и `Origin: http://test` проходят (с htmx и без: `htmx_client` из `conftest.py:~70`); без заголовков проходит. Обязательны все три контроля, иначе гард «отказывать всегда» останется зелёным.

**Шов письма** (`test_send_code_parity.py:124-139`):
```python
@pytest_asyncio.fixture
async def mail(test_settings):
    test_settings.smtp_host = "smtp.test"
    with patch("app.pages.auth.send_password_reset_email", new_callable=AsyncMock) as reset, \
         patch("app.pages.auth.send_verification_email", new_callable=AsyncMock) as verification, \
         patch("app.pages.auth.send_registration_attempt_email", new_callable=AsyncMock) as attempt:
        yield {"reset": reset, "verification": verification, "attempt": attempt}
```
`smtp_host` обязателен непустым, иначе «письмо не ушло» вакуумно (`auth.py:207-209`). Проверять `.assert_not_called()` на отказе, и что `EmailVerificationCode` не создан и не погашен, пароль не изменён.

### `tests/test_pages/test_origin_guard_schedule_behaviour.py` (new)

**Analog:** посев `test_schedule_ownership.py` (`_seed_ad`:52, `_seed_account`:60, `_seed_schedule`:68), затем cross-site POST на create/update/toggle: 403, поля и `is_active` строки не изменились (читать из БД после), свой источник и без заголовков проходят. Плюс идиома `_post` с заголовками из соседних тестов. Назвать в плане `test_schedule_invariants` (10-55#9).

### `tests/test_pages/test_reset_token_single_use.py` (new, RESET-01/02)

**Analog:** настоящий поток `send-code -> verify -> reset` из `test_password_reset.py` и ковка токенов `test_auth_transport.py` (:584, :921: `create_verification_token(email, test_settings.secret_key, verified=True, purpose="password_reset")` — теперь с `fingerprint=password_fingerprint(user.password_hash, key)`). Правила: повтор того же токена -> «Ссылка устарела…», пароль не изменился, вход прежним «новым» паролем работает; токен без `pwf` отклонён; короткие пароли дважды -> тот же токен на экране, `exp` не вырос (токен с коротким сроком из-за грани в секунду, Pitfall 3). Фикстуры `client`, `db_session`, `test_settings` (`conftest.py:60-67`).

### `tests/test_pages/test_auth_transport.py` (D-05)

Правило `test_a_new_password_leaves_for_the_login_by_a_full_load_with_the_notice` (:1726) сегодня шлёт ОДИН токен на оба транспорта (абзац «ОДИН ТОКЕН НА ОБА ТРАНСПОРТА — СЕГОДНЯШНЕЕ СВОЙСТВО…» прямо предвидит переписывание). Переписать на два независимых токена (два отдельных восстановления), сохранив проверки: 302 без htmx, 204 + `HX-Redirect` с htmx, нет cookie, исход на экране входа. Летопись «КОГДА CR-02 БУДУТ ЧИНИТЬ…» дописать пометкой Фазы 21, не стирать. Тест короткого пароля (ковка без отпечатка, :584-640) и помощники ковки токенов — на отпечаток.

### `tests/test_pages/test_htmx_post_pairs.py`

Арранжировщик пары «новый пароль — успех» кует подтверждённый токен без `pwf` (красный по замеру копии B) — перевести на токен с отпечатком.

### `tests/test_services/test_auth_token.py`

**Analog:** :213 (`inspect.signature(...).parameters["actor_id"].kind is KEYWORD_ONLY`). Новые юнит-свойства: `fingerprint` keyword-only; нагрузка без отпечатка не меняется; в нагрузке нет `password_hash` и его фрагмента; отпечаток меняется при новой соли (`hash_password("same-pass-1") != hash_password("same-pass-1")`); нестроковый claim -> False без `TypeError`.

## Shared Patterns

### Голый 403 по источнику
**Source:** `app/pages/auth.py:805-818`, `app/pages/schedules.py:1713-1714`. **Apply to:** все 12 обработчиков. Форма `if not is_same_origin(request): return Response(status_code=403)` без `else`, один аргумент `request`.

### Сквозные гейты (D-08), называть в КАЖДОМ плане
`test_htmx_post_pairs.py`, `test_schedule_invariants` (10-55#9), пары `*_degrades_without_htmx`, `test_htmx_gates.py` (G-2, `OWN_RESPONSE_EXITS`), `test_write_path_invariants.py` (`guard_placement_offences`), `test_send_code_parity.py`, `test_impersonation.py`, `test_origin_guard_on_destructive_routes.py`. Исполнители отключают `tests/test_planning/`; полный прогон делает оркестратор (~46 мин, таймаут 5400 с).

### Доказательство «по каждому побочному эффекту»
Cookie, письмо (шов `mail`), кодовая запись, `password_hash`, строка расписания; тест-клиент не шлёт заголовков, поэтому суита сама сверки не видит — заголовки выставлять явно.

## No Analog Found

Нет файлов без аналога. Новое только: функция `password_fingerprint*` (HMAC), для неё берётся набросок RESEARCH Pattern 2; прямого аналога в коде нет, ближайшие по стилю — токены `auth_service.py`.

## Metadata

**Analog search scope:** `app/pages/`, `app/services/`, `tests/test_pages/`, `tests/test_services/`
**Pattern extraction date:** 2026-11-24
**Оговорка:** RESEARCH.md прочитан до строки 378 из 757 (вывод усечён); разделы §Q3 и далее (красные наборы, Pitfalls, Assumptions) использованы только по цитатам из резюме.
