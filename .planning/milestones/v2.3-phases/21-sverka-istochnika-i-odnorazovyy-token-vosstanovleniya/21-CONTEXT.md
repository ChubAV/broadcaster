# Phase 21: Сверка источника и одноразовый токен восстановления - Context

**Gathered:** 2026-11-24
**Status:** Ready for planning

<domain>
## Phase Boundary

Закрывается долг безопасности v2.1: CR-01 и CR-02 Фазы 14, WR-06 Фазы 10.

1. **ORIG-01.** Сверку источника (`is_same_origin`) получают девять изменяющих POST `app/pages/auth.py`:
   `/login`, `/register/send-code`, `/register/verify`, `/register/resend-code`, `/register/complete`,
   `/forgot-password/send-code`, `/forgot-password/verify`, `/forgot-password/resend-code`,
   `/forgot-password/reset`. Новое правило по синтаксическому дереву краснеет на изменяющем POST
   авторизации без сверки.
2. **ORIG-02.** Сверку получают три изменяющих POST `app/pages/schedules.py`: `/schedules/new`,
   `/schedules/{schedule_id}/edit`, `/schedules/{schedule_id}/toggle`.
3. **RESET-01.** Подтверждённый токен восстановления срабатывает один раз.
4. **RESET-02.** Отказ «короткий пароль» не выпускает свежий токен с продлённым сроком.
   Правило Фазы 14, закрепившее старое поведение, переписывается вместе с починкой.

Новых экранов, форм и маршрутов нет. Тексты отказов, порядок прочих проверок, хеширование и экраны
авторизации не меняются, если ниже не сказано иное. Требования: ORIG-01, ORIG-02, RESET-01, RESET-02.

</domain>

<decisions>
## Implementation Decisions

### Как получены решения
Владелец лично решил D-01 и D-02 (2026-11-24, `/gsd-discuss-phase 21`). Оба раза выбран вариант
«(Рекомендуется)». Остальное принято по умолчанию при делегировании: владельцу показали находки и
умолчания до вопроса, возражений не было.

### Решения владельца
- **D-01: форма отказа по источнику — голый `Response(status_code=403)` на всех двенадцати новых
  обработчиках** (9 авторизации + 3 расписаний), как у `auth.py::stop_impersonation` и
  `schedules.py::schedules_delete`. Решение владельца 2026-11-24. Это **самостоятельное решение,
  а не распространение** D-08 Фазы 11 или D-01 Фазы 14: на эти обработчики ни одно из прежних
  решений не распространяется ни множеством, ни именем. Прежние решения здесь служат только
  прецедентом.
  - В `tests/test_pages/test_htmx_gates.py` заводится **своё состояние решения** по образцу
    `DECISION_OWNER_D15` и `DECISION_OWNER_D01_F14`, например `DECISION_OWNER_D01_F21` со ссылкой
    на `21-CONTEXT.md` D-01. Каждый новый собственный выход в `OWN_RESPONSE_EXITS` ссылается на это
    состояние. `OWN_RESPONSE_EXITS_DECLARED` поднимается на число добавленных записей, и рост
    сопровождается летописью. `DECISION_OWNER_D08` и `DECISION_OWNER_D01_F14` новым записям **не
    ставить**: их собственные абзацы прямо это запрещают.
  - Цену владелец принял: своя страница этот отказ не увидит, потому что шлёт `same-origin`. При
    сбое заголовков у прокси человек увидит общую плашку «Действие не выполнено». Поддельная форма
    стороннего сайта получит 403.
  - Граница `is_same_origin` не меняется: запрос без `Origin` и без `Sec-Fetch-Site` проходит, как
    и раньше (критерий 1 роадмапа).
- **D-02: одноразовость токена восстановления — без миграции, токен привязан к текущему паролю.**
  Решение владельца 2026-11-24. Подтверждённый токен (`purpose="password_reset"`, `verified=True`)
  несёт отпечаток текущего `User.password_hash`. `forgot_password_reset` сверяет отпечаток с
  текущим хешем пользователя. После успешной смены отпечаток расходится, и повторная отправка того
  же токена получает уже существующий отказ «Ссылка устарела. Начните сброс пароля заново.», а
  пароль второй раз не меняется. Заодно гаснут все параллельно выпущенные токены того же адреса.
  Схема базы не меняется, миграции нет. Вариант «пометка "использован" в базе (новая колонка +
  миграция)» — ОТВЕРГНУТО ВЛАДЕЛЬЦЕМ.
  - ⚠️ Полезная нагрузка JWT читается кем угодно (base64). Поэтому в токен идёт **не хеш и не его
    фрагмент**, а производный от секрета отпечаток, например HMAC от `password_hash` на
    `settings.secret_key`, усечённый. Конкретную форму выбирает планировщик, но хеш пароля в токене
    открытым текстом недопустим.
  - Подтверждённый токен выпускается только при `has_account` (`forgot_password_verify`), поэтому
    отпечаток берётся у существующего пользователя. Нельзя возвращать различение существующей и
    несуществующей учётки на шагах до подтверждения (quick-задача 261124-ei9).
  - Токены, выпущенные до выката, отпечатка не несут, и `forgot_password_reset` их отклоняет.
    Окно ≤ 30 минут у тех, кто был посреди восстановления в момент выката. Это принятая цена, а не
    поломка.
  - Сравнение отпечатков — постоянного времени (`hmac.compare_digest`).
  - Слова `.planning/PROJECT.md:166` «`forgot_password_reset` гасит `verified_at`» описывают долг
    на открытии вехи и написаны до D-02. Механизм они не задают: в требовании RESET-01
    (`.planning/REQUIREMENTS.md`) механизма нет, а D-02 выбирает отпечаток пароля. План, который
    не трогает `verified_at`, этим словам **не противоречит**. Строку `PROJECT.md` обновляют при
    закрытии фазы, а не планы.

### Принято по умолчанию при делегировании
- **D-03: место сверки — первая строка тела обработчика, до любого обращения к базе на
  страницах авторизации.** Так отказ по источнику не становится признаком существования учётки
  (Notes роадмапа, quick 261124-ei9), письмо с кодом не уходит, сессия не выдаётся. На расписаниях
  действует канон `ORIGIN_CHECK_BOUNDARY` (`app/pages/common.py`): после прав, до чтения целевой
  строки, как у `schedules_delete`. Зависимость `forbid_when_impersonating` остаётся на месте;
  порядок «зависимость → сверка» сохраняется. Обоснование: тот же порядок, что у уже защищённых
  соседей.
- **D-04: отказ «короткий пароль» отдаёт на экран тот же входящий токен.** Новый не выпускается,
  `exp` не продлевается, окно восстановления отсчитывается от подтверждения кода. Касается только
  `forgot_password_reset`. Ветка `register_complete` вне рамки фазы, см. Deferred. Обоснование:
  это минимальная правка, закрывающая RESET-02, а текст ошибки и код 422 остаются прежними
  (D-03/D-04 Фазы 14).
- **D-05: правило Фазы 14 переписывается, а не удаляется и не ослабляется.**
  `tests/test_pages/test_auth_transport.py::test_a_new_password_leaves_for_the_login_by_a_full_load_with_the_notice`
  разводит два транспорта на два независимых токена, то есть на два отдельных восстановления, и
  по-прежнему проверяет оба: 302 без htmx, 204 + `HX-Redirect` с htmx, отсутствие cookie сессии,
  исход на экране входа. Летопись «КОГДА CR-02 БУДУТ ЧИНИТЬ…» не стирается: она дописывается
  пометкой, что починка состоялась в Фазе 21. Её покраснение на починке ожидаемо (Notes
  роадмапа). Рядом появляются собственные правила RESET-01 (повтор того же токена → отказ, пароль
  не изменился, вход старым «новым» паролем по-прежнему работает) и RESET-02 (повторные короткие
  пароли → тот же токен, `exp` не вырос).
- **D-06: правило ORIG-01 — разбор дерева, а не поиск строки.** Форма берётся из
  `tests/test_pages/test_origin_guard_on_destructive_routes.py`: перечисление `@router.post` в
  `app/pages/auth.py`, замыкание «каждый найденный обработчик вызывает `is_same_origin`» и
  отрицательный контроль. Подложенный синтетический обработчик без сверки обязан покраснеть
  (критерий 2). Где правило живёт — расширением действующего гейта или соседним модулем —
  решает разведка. Вселенная правила называется числом, как у соседних гейтов (WR-05 Фазы 10).
- **D-07: доказательство «ничего не изменилось» на отказе — по каждому побочному эффекту.**
  Чужой источник (`Sec-Fetch-Site: cross-site` и/или чужой `Origin`): нет cookie сессии, функция
  отправки письма не вызвана, кодовая запись не создана и не погашена, пароль не изменился,
  строка расписания не изменилась (поля и `is_active`). Свой источник проходит с htmx и без него.
  Запрос без заголовков проходит, как прежде.
- **D-08: сквозные гейты v2.1 называются в каждом плане**, который трогает эти обработчики:
  `tests/test_pages/test_htmx_post_pairs.py`, инварианты расписаний (10-55#9,
  `test_schedule_invariants`), пары `*_degrades_without_htmx`, `tests/test_pages/test_htmx_gates.py`
  (`OWN_RESPONSE_EXITS`, G-2), `tests/test_pages/test_write_path_invariants.py`
  (`guard_placement_offences`), `tests/test_pages/test_send_code_parity.py`,
  `tests/test_pages/test_impersonation.py`, `tests/test_pages/test_origin_guard_on_destructive_routes.py`.

### Claude's Discretion
- Где живёт правило ORIG-01 (D-06), и покрывать ли тем же правилом изменяющие POST расписаний.
  Критерий 3 роадмапа машинного правила для расписаний не требует, но и не запрещает его.
- Конкретная форма отпечатка в D-02 (алгоритм, длина, имя поля в токене) при соблюдении
  ограничений D-02.
- Нарезка на планы и волны.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Рамка фазы
- `.planning/ROADMAP.md` §Phase 21: цель, пять критериев успеха, Research, Notes.
- `.planning/REQUIREMENTS.md`: ORIG-01, ORIG-02, RESET-01, RESET-02 и «Отправная точка».

### Находки, которые закрываются
- `.planning/milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-REVIEW.md`: CR-01 (девять POST
  без сверки), CR-02 (токен не гасится, короткий пароль чеканит свежий).
- `.planning/milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-SECURITY.md`: T-14-21 (CR-02 принят
  риском 2026-09-23; эта фаза снимает принятие).
- `.planning/milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-VERIFICATION.md` §Escalation:
  WR-07, правило Фазы 14, закреплявшее CR-02 зелёным.
- `.planning/milestones/v2.1-phases/10-rychag-components-modal-html/10-REVIEW.md`: WR-06 (три POST
  расписаний без сверки).

### Прецеденты формы отказа (D-01)
- `.planning/milestones/v2.1-phases/11-massovyy-perevod-razdelov-pisma/11-CONTEXT.md`: D-08 (голый
  403 — именованное изъятие).
- `.planning/milestones/v2.1-phases/14-avtorizatsiya-na-htmx/14-CONTEXT.md`: D-01 (продление на
  `stop_impersonation`), D-03/D-04/D-10/D-15 (формы ответов смены пароля), §Deferred (CR-01
  отложен владельцем).
- `tests/test_pages/test_htmx_gates.py`: `DECISION_OWNER_D08`, `DECISION_OWNER_D15`,
  `DECISION_OWNER_D01_F14`, `OWN_RESPONSE_EXITS`, `OWN_RESPONSE_EXITS_DECLARED`.

### Различение учёток
- `.planning/quick/261124-ei9-zakryt-perechislenie-adresov-na-shagah-o/`: снятое различение
  существующей и несуществующей учётки; отказ по источнику не должен его вернуть.

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- `app/pages/common.py:750` `is_same_origin(request)`: единственный гард проекта. Его докстринг
  описывает три ветви (`Sec-Fetch-Site`, `Origin`, без обоих заголовков — пропуск).
- `app/pages/common.py` `ORIGIN_CHECK_BOUNDARY`: канон места сверки в обработчике.
- `app/services/auth_service.py:143` `create_verification_token` / `decode_verification_token`:
  JWT HS256 `{email, verified, exp, purpose}`, срок 30 мин. Сюда добавляется отпечаток (D-02).
- `tests/test_pages/test_origin_guard_on_destructive_routes.py` `handlers_without_the_origin_guard()`:
  образец AST-правила с отрицательными контролями (D-06).
- `tests/test_pages/test_auth_transport.py`: `_verified_reset_token`, `HTMX_HEADERS`,
  `RESET_DONE_LANDING`, `_no_session_cookie_at_all`.

### Established Patterns
- Отказ по источнику: `if not is_same_origin(request): return Response(status_code=403)`
  (`auth.py:805`, `schedules.py:1713`).
- Экраны авторизации отвечают через `respond_screen` / `respond_field_error` / `redirect_internal`
  (якорь `#auth-step`, `HX-Redirect` на успехе смены пароля). Голый 403 идёт мимо слоя ответа,
  поэтому он и объявляется собственным выходом.
- `forgot_password_verify` выпускает подтверждённый токен только при `has_account`
  (`auth.py` ~1012–1059). `verified_at` кодовой записи ставится там же, а `forgot_password_reset`
  его не читает.
- `forgot_password_reset` (`auth.py:1144`): короткий пароль → `create_verification_token(...)`
  заново (CR-02), успех → `redirect_internal(..., notice=notices.PASSWORD_RESET_DONE)`.

### Integration Points
- `app/pages/auth.py`: девять обработчиков + `forgot_password_verify` (выпуск токена с отпечатком)
  + `forgot_password_reset` (сверка отпечатка, тот же токен на коротком пароле).
- `app/pages/schedules.py`: `schedules_create` (:987), `schedules_update` (:1221),
  `schedules_toggle` (:1472).
- `tests/test_pages/test_htmx_gates.py`: новое состояние решения и записи выходов.

</code_context>

<specifics>
## Specific Ideas

- Летопись в правиле Фазы 14 прямо предписывает: «Чинить надо ПРАВИЛО (развести два транспорта на
  два токена), а не возвращать переигрывание ради зелени». D-05 исполняет это предписание.

</specifics>

<deferred>
## Deferred Ideas

- **Продление токена регистрации на коротком пароле.** `register_complete`
  (`app/pages/auth.py` ~702) на ветке «пароль короче 6» тоже выпускает свежий подтверждённый
  токен. Повтор не заводит вторую учётку (проверка «адрес уже занят»), но окно подтверждения
  продлевается. Это тот же класс, что CR-02, но вне RESET-01/02. Кандидат в будущую веху.
- **Завершение прочих сессий после смены пароля.** Сессии — JWT без состояния, после
  восстановления пароля старые cookie живут до истечения. Новая возможность, вне рамки фазы.
- **Выход по `GET /logout`.** Межсайтовая ссылка разлогинивает пользователя. Это изменение без
  сверки источника, но не POST, и в ORIG-01 не входит. Наблюдение для будущего разбора.

- **Ещё 11 изменяющих POST страничного слоя без сверки источника.** Это наблюдение разведки
  (`21-RESEARCH.md`, `/gsd-plan-phase 21`, 2026-11-24): `ads_create`, `ads_update`,
  `profile_post`, `accounts_*`, `account_groups_toggle` и другие, итого 11 из 38. В ORIG-01/02 они
  не входят, а включать ли их в работу, решает владелец будущей вехи.

### Reviewed Todos (not folded)
- `plan-price-credibility-bound`: помечен `resolves_phase: 22` (PAY-04), к этой фазе не относится.
- `classify-420-prohibitions-outside-phase-10`: помечен `resolves_phase: 23` (CENS-01…04), к этой
  фазе не относится.

</deferred>

---

*Phase: 21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya*
*Context gathered: 2026-11-24*
