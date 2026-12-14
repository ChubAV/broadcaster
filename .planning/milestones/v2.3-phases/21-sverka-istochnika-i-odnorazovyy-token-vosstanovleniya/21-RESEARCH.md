# Phase 21: Сверка источника и одноразовый токен восстановления - Research

**Researched:** 2026-11-24
**Domain:** страничная авторизация FastAPI (cookie-сессия, htmx-слой ответа) — серверная сверка источника (`is_same_origin`) на двенадцати изменяющих POST, отпечаток пароля в подписанном JWT восстановления, машинные гейты суиты
**Confidence:** HIGH по коду и по гейтам (всё прочитано и прогнано в этой сессии, красные наборы ИЗМЕРЕНЫ на копиях дерева, а не выведены в уме); MEDIUM по поведению браузеров на краях (`Origin: null`, `Referrer-Policy`) — это знание из спецификации, а не из этой сессии, и оно помечено `[ASSUMED]`.

**Как читать метки.** `[VERIFIED: путь:строки]` — файл открыт `Read`/`sed` в этой сессии, значение процитировано дословно рядом; `[VERIFIED: замер …]` — команда прогнана на копии дерева в этой сессии, результат приведён; `[CITED: …]` — документация/спецификация; `[ASSUMED]` — знание без проверки в этой сессии (собрано в «Assumptions Log»). Тексты прозой — по-русски, идентификаторы и пути — как в коде.

**Как делались замеры.** Дерево `HEAD` распаковано (`git archive`) в три копии в каталоге-черновике сессии; боевое дерево НЕ правилось. Копия A — 12 гипотетических строк `if not is_same_origin(request): return Response(status_code=403)` на девяти обработчиках авторизации и трёх обработчиках расписаний. Копия B — гипотетический отпечаток пароля в токене восстановления (D-02/D-04). Копия C — A и B вместе. Тесты гнались интерпретатором боевого `.venv` из корня копии.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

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

### Deferred Ideas (OUT OF SCOPE)
- **Продление токена регистрации на коротком пароле.** `register_complete`
  (`app/pages/auth.py` ~702) на ветке «пароль короче 6» тоже выпускает свежий подтверждённый
  токен. Повтор не заводит вторую учётку (проверка «адрес уже занят»), но окно подтверждения
  продлевается. Это тот же класс, что CR-02, но вне RESET-01/02. Кандидат в будущую веху.
- **Завершение прочих сессий после смены пароля.** Сессии — JWT без состояния, после
  восстановления пароля старые cookie живут до истечения. Новая возможность, вне рамки фазы.
- **Выход по `GET /logout`.** Межсайтовая ссылка разлогинивает пользователя. Это изменение без
  сверки источника, но не POST, и в ORIG-01 не входит. Наблюдение для будущего разбора.

### Reviewed Todos (not folded)
- `plan-price-credibility-bound`: помечен `resolves_phase: 22` (PAY-04), к этой фазе не относится.
- `classify-420-prohibitions-outside-phase-10`: помечен `resolves_phase: 23` (CENS-01…04), к этой
  фазе не относится.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ORIG-01 | каждый изменяющий POST страниц авторизации (вход, регистрация, восстановление пароля — все шаги, включая повтор и подтверждение кода) отказывает запросу с чужим источником так же, как уже защищённый обработчик; правило по синтаксическому дереву краснеет на новом изменяющем POST авторизации без сверки | §Q1 (что видит человек и атакующий), §Q5 (порядок «зависимость → сверка», первая строка тела), §Q2 (новый модуль-гейт со вселенной 10 и контролями), §Q3 (7 красных гейтов и их правка), §Q6 (швы «ничего не изменилось») |
| ORIG-02 | три изменяющих POST страничного модуля расписаний (WR-06 Фазы 10) отказывают запросу с чужим источником | §Q5 (точное место после `if not user:`, строки), §Q2 (вселенная 3 без `/delete`, чтобы не двоить владение), §Q3, §Q6 (посев расписания из `test_schedule_ownership.py`) |
| RESET-01 | подтверждённый токен восстановления срабатывает один раз — после успешной смены пароля повторная отправка того же токена отказывает | §Q4 (отпечаток HMAC-SHA256 от `password_hash`, `hmac.compare_digest`, порядок проверок, `with_for_update`), §Q3 (3 измеренных красных теста), Pitfall 3, 4 |
| RESET-02 | отказ «короткий пароль» не выдаёт свежий токен с продлённым сроком; правило Фазы 14, закреплявшее прежнее поведение, переписано вместе с починкой | §Q4 (тот же входящий токен), §Q3 (правило `test_auth_transport.py:1726` — переписать, а не удалить), Pitfall 3 (`exp` с гранью в секунду: доказательство красноты через токен с коротким сроком) |
</phase_requirements>

## Project Constraints (from CLAUDE.md)

Прочитаны `/source/broadcaster/CLAUDE.md`, `/source/broadcaster/.claude/CLAUDE.md` и пользовательские глобальные инструкции. Действующие директивы, которые планы обязаны соблюдать:

- **graphify до grep.** `graphify-out/graph.json` существует: для вопросов о коде сначала `graphify query "<вопрос>"` / `graphify explain "<понятие>"` / `graphify path "<A>" "<B>"`, и только потом сырые файлы. После правки кода — `graphify update .` (AST, без стоимости). Это правило передаётся и субагентам. `[VERIFIED: CLAUDE.md §graphify]`
- **Команды проекта — через `just`/`uv`.** Тесты: `just test` (`uv run pytest tests/ -v`), точечно `uv run pytest <файл>::<тест> -q`. Зависимости — `just add <package>`. Новых зависимостей фаза не вводит (только stdlib `hmac`, `hashlib`).
- **Тесты:** `sqlite+aiosqlite:///:memory:`, полная схема на каждый тест, фикстуры `client`, `db_session`, `auth_headers` из `tests/conftest.py`. `[VERIFIED: tests/conftest.py:44-66]`
- **Стек:** Python 3.12, FastAPI + SQLAlchemy async + Jinja2; страницы — `app/pages/`, сервисы — `app/services/`.
- **Из памяти владельца проекта (MEMORY.md), существенное для этой фазы** `[VERIFIED: /home/orca/.claude/projects/-source-broadcaster/memory/MEMORY.md]`: вопросы владельцу — по-русски; гейт перед коммитом в цепочке только через `&&`; исполнители отключают `tests/test_planning/` — полный прогон гейтов делает оркестратор; сквозные гейты называть в КАЖДОМ диспатче (`test_htmx_post_pairs`, `test_schedule_invariants`, …); `type: tdd` меряет TDD-гейт по-настоящему, на `type: execute` он даёт вакуум; RED-улика — это текст конкретного падения, а не `test $? -ne 0`; гейт уникальности ID угроз (`T-NN` не повторяются между планами фазы); шаг 5.5 plan-phase обнуляет `VALIDATION.md` — на пере-планировании пропускать; регрессионный прогон суиты ~46 мин (таймаут 5400 с).

## Summary

Работа фазы делится на три независимые по файлам части. **Сверка источника** — это 12 одинаковых строк `if not is_same_origin(request): return Response(status_code=403)` (9 в `app/pages/auth.py`, 3 в `app/pages/schedules.py`). Замер на копии A показал, что единственное, что краснеет в суите от этих строк, — **семь тестов в трёх файлах**, и все они лечатся двумя числами и двенадцатью записями реестра: `ORIGIN_GUARD_CALL_SITES_MEASURED` 15 → 27 (читается тремя правилами в двух файлах) и `OWN_RESPONSE_EXITS` +12 записей с новым состоянием `DECISION_OWNER_D01_F21`, `OWN_RESPONSE_EXITS_DECLARED` 15 → 27. Остальные сквозные гейты (`test_htmx_post_pairs`, `test_schedule_invariants`, `test_send_code_parity`, `test_impersonation*`, `test_identifier_bounds`, `test_auth_transport`, `test_password_reset`) на копии A остались зелёными, потому что тест-клиент не шлёт `Origin`/`Sec-Fetch-Site`, а `is_same_origin` такой запрос пропускает. Из этого же следует главный риск: **суита по построению не видит ни наличия, ни отсутствия сверки** — поэтому доказательство ORIG-01/02 обязано быть тестами с явно выставленными заголовками и контролями «свой источник проходит» и «без заголовков проходит» (иначе гард «отказывать всегда» остался бы зелёным).

**Одноразовость токена** (D-02) — это HMAC-SHA256 от `User.password_hash` на `settings.secret_key` с доменной меткой, усечённый до 128 бит, в новом ключевом поле `pwf` подтверждённого токена; `forgot_password_reset` сверяет его `hmac.compare_digest` ПОСЛЕ чтения пользователя и ДО проверки длины пароля. Замер на копии B: краснеют ровно три теста (`test_auth_transport.py` ×2 — короткий пароль и правило Фазы 14; `test_htmx_post_pairs.py` — пара «новый пароль — успех»), все по одной причине: их помощники куют подтверждённый токен БЕЗ отпечатка. Тесты, идущие настоящим потоком `send-code → verify → reset` (`test_password_reset.py`), и тесты «исчезнувший пользователь» и «под чужой личностью» зеленеют без правки. Отказ «короткий пароль» (D-04) возвращает на экран тот же входящий токен — новый не выпускается.

**Primary recommendation:** три плана в две волны — Волна 1: план 21-01 (RESET-01/02: `auth_service.py` + два обработчика восстановления + переписанное правило Фазы 14) параллельно с планом 21-02 (ORIG-02: три обработчика расписаний + новый гейт-модуль со вселенной 3 + первые +3 к числам реестров); Волна 2: план 21-03 (ORIG-01: девять обработчиков авторизации + вселенная 10 + +9 к числам). Все три — `type: tdd`; каждая строка защиты вводится только после красного теста с явно выставленным заголовком источника.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| Сверка источника (`Origin` / `Sec-Fetch-Site`) | API / Backend (обработчик страницы) | Browser (шлёт заголовки сам) | Решает сервер по заголовкам запроса; браузер лишь их выставляет. Нельзя на CDN/nginx: гард — единый предикат `is_same_origin` в `app/pages/common.py`, полнота держится гейтами по исходнику. `[VERIFIED: app/pages/common.py:750-892]` |
| Форма отказа (голый 403) | API / Backend | Browser (htmx-слой показывает общую плашку) | Ответ собирает обработчик мимо слоя ответа; плашка — клиентский обработчик `htmx:responseError`. `[VERIFIED: app/templates/includes/htmx_error_banner.html:313-317]` |
| Выпуск и проверка токена восстановления | API / Backend (`auth_service.py`) | Database (источник отпечатка — `users.password_hash`) | Подпись и отпечаток считает сервер; токен живёт у клиента как скрытое поле формы, состояния на сервере нет (миграции нет — D-02). |
| Одноразовость | API / Backend (сравнение отпечатка при `reset`) | Database (смена `password_hash` — единственный «счётчик использования») | «Использование» = смена хеша; других хранилищ не вводится. |
| Полнота сверки на новых обработчиках | Test infrastructure (AST-гейты) | — | Суита не видит отсутствия сверки поведением (тест-клиент не шлёт заголовков), поэтому полноту обязаны держать разбор дерева, объявленные числа и отрицательные контроли. |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| `hmac`, `hashlib` (stdlib, Python 3.12) | stdlib | HMAC-SHA256 отпечаток пароля, `hmac.compare_digest` | Никакой новой зависимости; `compare_digest` — штатное сравнение постоянного времени. `[VERIFIED: замер, .venv/bin/python 3.12.13]` |
| `python-jose` | 3.5.0 | JWT HS256 (`jwt.encode`/`jwt.decode`) — уже в проекте | Менять нечего: отпечаток — обычное поле нагрузки. `[VERIFIED: uv pip list]` |
| FastAPI / Starlette | 0.129.0 | `Response(status_code=403)`, `Request.headers` | Уже в проекте. `[VERIFIED: uv pip list]` |
| SQLAlchemy | 2.0.46 | `select(User).with_for_update()` (по желанию, см. Pattern 3) | На SQLite `FOR UPDATE` не рисуется, на PostgreSQL рисуется. `[VERIFIED: замер compile()]` |
| passlib[bcrypt] | 1.7.4 / bcrypt 4.0.1 | хеш пароля (соль случайна — хеш у одинакового пароля разный) | Уже в проекте; даёт нужное свойство «смена пароля всегда двигает отпечаток». `[VERIFIED: замер, `hash_password("same-pass-1") != hash_password("same-pass-1")`]` |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest / pytest-asyncio / httpx | 9.0.2 / 1.3.0 / ASGITransport | Тесты | Везде; `AsyncClient(base_url="http://test")` из `tests/conftest.py:65` `[VERIFIED]`. |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Отпечаток пароля в токене (D-02) | колонка «использован» + миграция | **ОТВЕРГНУТО ВЛАДЕЛЬЦЕМ** — не рассматривать. |
| Голый 403 (D-01) | своя страница «Запрос отклонён» | **ОТВЕРГНУТО ВЛАДЕЛЬЦЕМ** — не рассматривать. |

**Installation:** новых пакетов нет — `hmac` и `hashlib` входят в стандартную библиотеку.

**Version verification:** версии сняты командой `uv pip list` в боевом `.venv` 2026-11-24 (python-jose 3.5.0, passlib 1.7.4, bcrypt 4.0.1, SQLAlchemy 2.0.46, FastAPI 0.129.0, pytest 9.0.2, pytest-asyncio 1.3.0). Новых внешних пакетов фаза не устанавливает, поэтому реестровая проверка (`npm view`/`pip index`) не требуется.

## Package Legitimacy Audit

Фаза не устанавливает ни одного внешнего пакета: только стандартная библиотека Python (`hmac`, `hashlib`) и уже установленные зависимости проекта. Аудит по протоколу `package-legitimacy check` не запускался за отсутствием кандидатов.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| — (stdlib only) | — | — | — | — | — | Approved (нет установок) |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none

## Architecture Patterns

### System Architecture Diagram

```
Запрос браузера / чужой страницы
        │  (Origin, Sec-Fetch-Site, Cookie, форма)
        ▼
  nginx (Host: $host, X-Forwarded-Proto)            ── nginx/nginx.conf.template:87
        ▼
  uvicorn --forwarded-allow-ips=*                    ── docker-compose.prod.yml:103
        ▼
  FastAPI: зависимости ПЕРЕД телом
     • get_db        — открывает сессию, НИ ОДНОГО запроса, НИ ОДНОГО commit  (dependencies.py:22-26)
     • get_settings
     • forbid_when_impersonating — только forgot-password/* ; читает токен, БД не трогает (dependencies.py:326-386)
     • Form(...)/Path — разбор тела; пропуск поля → 422 ДО тела (безвредно: побочных эффектов нет)
        ▼
  ┌─────────── ТЕЛО ОБРАБОТЧИКА ───────────────────────────────────────────┐
  │ [auth: ПЕРВАЯ инструкция] / [schedules: сразу после `if not user:`]     │
  │   if not is_same_origin(request): return Response(status_code=403) ─────┼──► голый 403, пустое тело,
  │                                                                         │    без Set-Cookie, без БД, без письма
  │ …прежнее тело: БД → код → письмо (BackgroundTasks) → respond_*()        │
  └──────────────────────────────────────────────────────────────────────────┘
        │ свой источник / без заголовков
        ▼
  htmx: 200/422/204+HX-Redirect → слой ответа (#auth-step, якорь шага)   |   без JS: 200 страница / 302

Поток токена восстановления (D-02/D-04):
 send-code ──► token(verified=False, без pwf) ──► verify: код верен И учётка есть
      ──► token(verified=True, pwf = HMAC(secret, "метка" + users.password_hash)[:32])
      ──► reset: payload → user = SELECT … [FOR UPDATE] → compare_digest(pwf, HMAC(текущий hash))
            ├─ нет pwf / не совпал ─► экран «Ссылка устарела. Начните сброс пароля заново.» (200)
            ├─ пароль < 6 ─► 422, В ЭКРАН ТОТ ЖЕ входящий токен (новый НЕ чеканится)
            └─ успех ─► UPDATE password_hash (соль новая → pwf прежних токенов мёртв)
                        ─► 302 / 204+HX-Redirect на /login?notice=password_reset_done
```

### Recommended Project Structure
```
app/services/auth_service.py          # + RESET_FINGERPRINT_CLAIM, password_fingerprint(), password_fingerprint_matches(); create_verification_token(..., *, fingerprint=None)
app/pages/auth.py                     # +9 строк гарда (первые в теле); verify: чтение хеша и токен с pwf; reset: проверка pwf, тот же токен на коротком пароле
app/pages/schedules.py                # +3 строки гарда после `if not user:`
app/pages/common.py                   # ТОЛЬКО датированная летопись в докстринге is_same_origin (абзацы «ОСТАЛЬНЫЕ ДВАДЦАТЬ ТРИ…»); логика не меняется
tests/test_pages/test_origin_guard_on_form_routes.py      # НОВЫЙ гейт ORIG-01/02: разбор дерева, вселенные 10 и 3, контроли
tests/test_pages/test_origin_guard_*_behaviour.py         # НОВЫЕ поведенческие тесты (чужой/свой/без заголовков × htmx/без JS)
tests/test_pages/test_reset_token_single_use.py           # НОВЫЕ правила RESET-01/02
tests/test_pages/test_auth_transport.py                   # переписанное правило Фазы 14 + помощник токена
tests/test_pages/test_htmx_post_pairs.py                  # арранжировщик успеха сброса пароля (токен с отпечатком)
tests/test_pages/test_htmx_gates.py                       # DECISION_OWNER_D01_F21, +12 записей, DECLARED 15 → 27
tests/test_pages/test_origin_guard_on_destructive_routes.py   # ORIGIN_GUARD_CALL_SITES_MEASURED 15 → 27, GATE_UNIVERSE_HANDLERS_MEASURED 10 → 23
tests/test_services/test_auth_token.py (или test_auth_service.py)  # юнит-свойства отпечатка
```

### Pattern 1: сверка источника — первая инструкция тела (D-03)
**What:** `if not is_same_origin(request): return Response(status_code=403)` — ровно эта форма, потому что её сличают дословно `guard_refusal_offences` и `ORIGIN_GUARD_REFUSAL`. `[VERIFIED: tests/test_pages/test_write_path_invariants.py:295]` `ORIGIN_GUARD_REFUSAL = "return Response(status_code=403)"`; сверка стоит под отрицанием как условие `if` целиком, без `else`, один аргумент `request`.
**When to use:** на всех девяти обработчиках `auth.py` (первая инструкция после докстринга) и трёх обработчиках `schedules.py` (сразу после блока `if not user:`).
**Example:**
```python
# Source: app/pages/auth.py:805-818 (stop_impersonation — действующий образец), форма отказа
if not is_same_origin(request):
    return Response(status_code=403)
```

### Pattern 2: отпечаток пароля в токене (D-02)
**What:** claim `pwf`; значение — `HMAC-SHA256(secret_key, метка + password_hash)` в hex, первые 32 знака (128 бит). Параметр выпуска — только именованный (образец: `actor_id` у `create_access_token` держится правилом `test_the_actor_parameter_is_keyword_only_so_positional_calls_are_untouched`, `tests/test_services/test_auth_token.py:213`), нагрузка без `pwf` остаётся байт-в-байт прежней (регистрационные токены не затронуты). Сверка — `hmac.compare_digest` по БАЙТАМ (`str` с не-ASCII бросил бы `TypeError`), а нестроковый/отсутствующий claim — просто «не совпало».
**Example:**
```python
# Source: набросок планировщику; проверен на копии B (3 красных теста — см. Q3). Имена — предложение.
import hashlib, hmac

RESET_FINGERPRINT_CLAIM = "pwf"
_FINGERPRINT_LABEL = b"password-reset-fingerprint:v1\x00"
_FINGERPRINT_HEX_LENGTH = 32  # 128 бит; RFC 2104 §5: не короче половины хеша и не короче 80 бит


def password_fingerprint(password_hash: str, secret_key: str) -> str:
    digest = hmac.new(
        secret_key.encode("utf-8"),
        _FINGERPRINT_LABEL + password_hash.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return digest[:_FINGERPRINT_HEX_LENGTH]


def password_fingerprint_matches(claim, password_hash: str, secret_key: str) -> bool:
    if not isinstance(claim, str):
        return False
    expected = password_fingerprint(password_hash, secret_key)
    return hmac.compare_digest(claim.encode("utf-8"), expected.encode("utf-8"))


def create_verification_token(
    email: str, secret_key: str, verified: bool = False,
    expires_minutes: int = 30, purpose: str = "email_verification",
    *, fingerprint: str | None = None,
) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)
    payload = {"email": email, "verified": verified, "exp": expire, "purpose": purpose}
    if fingerprint is not None:
        payload[RESET_FINGERPRINT_CLAIM] = fingerprint
    return jwt.encode(payload, secret_key, algorithm=ALGORITHM)
```
Сигнатура и тело `create_verification_token` сегодня — `[VERIFIED: app/services/auth_service.py:143-150]`: `def create_verification_token(` / `email: str, secret_key: str, verified: bool = False,` / `expires_minutes: int = 30, purpose: str = "email_verification"` / `payload = {"email": email, "verified": verified, "exp": expire, "purpose": purpose}`.

### Pattern 3: порядок проверок в `forgot_password_reset` и гонка повтора
**What:** `decode → (verified, purpose) → SELECT User [FOR UPDATE] → «Пользователь не найден.» → сверка pwf → длина пароля → смена хеша`. Пользователь читается ДО сверки отпечатка (отпечаток считается от его хеша), а сверка стоит ДО проверки длины — иначе повтор старого токена с коротким паролем получил бы 422 вместо «Ссылка устарела». Замер копии B: тесты `…vanished_user…` (токен без `pwf`, пользователя нет) остаются зелёными именно из-за порядка «пользователь → отпечаток».
**Гонка двух одновременных повторов:** два параллельных POST с одним токеном оба прочли бы старый хеш и оба «успели» бы сменить пароль. Дешёвое закрытие — `.with_for_update()` на существующей выборке `select(User).where(User.email == email)`: второй запрос ждёт коммита первого и читает НОВЫЙ хеш: `[CITED: postgresql.org/docs/current/transaction-iso.html]` «In the case of `SELECT FOR UPDATE` and `SELECT FOR SHARE`, this means it is the updated version of the row that is locked and returned to the client» (Read Committed — умолчание PostgreSQL; движок проекта изоляцию не переопределяет: `app/database.py:81` `create_async_engine(database_url, echo=False, pool_pre_ping=True)` `[VERIFIED]`). На SQLite опция не рисуется (`[VERIFIED: замер compile()]`), тесты не меняются. Прецедент использования в проекте: `app/services/payment_service.py:908` `.with_for_update()` `[VERIFIED: grep]`. Это рекомендация, не требование D-02 (владелец о ней не решал) — планировщик включает её как часть RESET-01 (критерий «ровно один раз»), прогоном под SQLite её действие не доказать (опция там не рисуется), а на PostgreSQL в среде разведки она не гонялась — основание только документация (A3).

### Anti-Patterns to Avoid
- **Класть `password_hash` или его фрагмент в токен.** Нагрузка читается без ключа: `{'email': 'a@b.c', 'verified': True, 'exp': 1795537917, 'purpose': 'password_reset'}` `[VERIFIED: замер, base64url-декод среднего сегмента токена]`.
- **Расширять `test_origin_guard_on_destructive_routes.py` новым изъятием по владению.** Строка `(ADMIN_MODULE,) = tuple(DESTRUCTIVE_ROUTE_OWNERSHIP_EXEMPTIONS)` `[VERIFIED: tests/test_pages/test_origin_guard_on_destructive_routes.py:681]` распаковывает РОВНО ОДИН элемент: второе изъятие роняет ИМПОРТ модуля (`ValueError`), а вместе с ним и `test_write_path_invariants.py`, который импортирует отсюда `ADMIN_MODULE`, `ORIGIN_GUARD`, `ORIGIN_GUARD_CALL_SITES_MEASURED` (`:106-110`).
- **Ставить сверку НИЖЕ первого обращения к БД на экранах авторизации.** Отказ по источнику не должен стать признаком существования учётки (quick 261124-ei9); у `login_submit` первая инструкция тела сегодня — `select(User)`, у остальных — `decode_verification_token`/`_address_has_account`.
- **Подставлять `DECISION_OWNER_D08` / `DECISION_OWNER_D01_F14` новым записям.** Их абзацы это прямо запрещают (`tests/test_pages/test_htmx_gates.py:3585-3604`, `:3632-3648`).
- **Строить тест «ничего не отправлено» при `smtp_host=""`.** При пустом хосте `_deliver_email` ничего не шлёт и без гарда (`app/pages/auth.py:207-209`) — тест был бы вакуумным (Pitfall 2).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Сравнение отпечатков | `==` по строкам | `hmac.compare_digest` по байтам | D-02 требует постоянного времени; обёртка `password_fingerprint_matches` прячет `TypeError` на нестроковом claim |
| Производное от хеша пароля | своя схема «хеш от хеша», срезы, `sha256(hash)` без ключа | `hmac.new(secret_key, метка + hash, sha256)` | Без ключа отпечаток подбирается по утёкшему JWT; HMAC на `secret_key` — тот, что уже подписывает токены |
| Одноразовость | новая колонка / таблица использованных токенов | сдвиг `password_hash` | ОТВЕРГНУТО ВЛАДЕЛЬЦЕМ (D-02): миграции нет |
| Полнота сверки на новом POST | список из 12 имён в одном тесте | AST-гейт по модулю с объявленным числом + отрицательные контроли | Перечень, который надо не забыть править, забывают (докстринг `is_same_origin`, абзац «ОБ ОПРОВЕРГНУТОМ ПЕРЕЧНЕ ПОТРЕБИТЕЛЕЙ») |
| Форма отказа по источнику | новая страница/код реестра уведомлений | `Response(status_code=403)` | D-01 владельца |
| Почтовый шов в тестах | свой мок SMTP | `patch("app.pages.auth.send_password_reset_email" / "send_verification_email" / "send_registration_attempt_email", new_callable=AsyncMock)` + `test_settings.smtp_host = "smtp.test"` | Образец — фикстура `mail` в `tests/test_pages/test_send_code_parity.py:124-139` |

**Key insight:** в этой фазе почти всё уже существует как идиома проекта (гард, форма отказа, гейт «разбор дерева + число + контроль», реестр собственных выходов, шов письма). Любое новое «своё» решение здесь — это второе решение о том, что уже решено, и его краснит гейт.

## Ответы на вопросы разведки

### Q1. Что происходит с отказом на экранах авторизации

**htmx (`HX-Request`).** Формы экранов — `hx-post` с `hx-target="#auth-step"` и `hx-swap="innerHTML"` `[VERIFIED: tests/test_pages/test_auth_transport.py:1886-1888]` (`assert f'hx-post="{action}"' in tag`, `assert STEP_TARGET in tag`, `assert 'hx-swap="innerHTML"' in tag`). Конфигурация htmx `[VERIFIED: app/templates/includes/htmx_config.html:191-197]`:

```
"responseHandling": [
    {"code":"204", "swap": false},
    {"code":"[23]..", "swap": true},
    {"code":"422", "swap": true, "error": true},
    {"code":"[45]..", "swap": false, "error": true},
    {"code":"...", "swap": false}
]
```
Значит 403 **не подменяет** `#auth-step` (`swap: false`) и поднимает `htmx:responseError`. Слушатель `[VERIFIED: app/templates/includes/htmx_error_banner.html:313-317]`: `document.body.addEventListener('htmx:responseError', function (event) {` / `if (event.detail && event.detail.xhr && event.detail.xhr.status === 422) { return; }` … `server.removeAttribute('hidden')` — снимает `hidden` с `#htmx-failure-server` («Действие не выполнено. Попробуйте ещё раз через минуту.», `:308`). Любой следующий успешный htmx-запрос прячет плашку обратно (`:324-330`).

**Обе оболочки несут и конфигурацию, и плашку:** `app/templates/auth_base.html:42` (`{% include "includes/htmx_config.html" %}`) и `:66` (`{% include "includes/htmx_error_banner.html" %}`), `app/templates/base.html:26` и `:258`. Экрана авторизации «без плашки» нет — вопрос «auth-оболочка против основной» снят замером.

**Без JS.** Нативный POST формы получает пустой ответ 403 (тело `""` — это же утверждает действующее правило `tests/test_pages/test_impersonation.py:2041`: `assert refused.text == ""`) — человек видит пустую страницу браузера. Достижимо только при сбое: свой браузер шлёт `Sec-Fetch-Site: same-origin`, а у браузеров без этого заголовка работает ветвь `Origin`, чей хост сравнивается с хостом запроса; боевой nginx ставит `proxy_set_header Host $host;` `[VERIFIED: nginx/nginx.conf.template:87]`, uvicorn стартует с `--forwarded-allow-ips=*` `[VERIFIED: docker-compose.prod.yml:103]`, и 15 гардов уже работают за этим прокси. Сбой возможен лишь если прокси перепишет `Host` или срежет оба заголовка (тогда запрос пройдёт как «без заголовков» — граница D-01, а не отказ).

**Чужой сайт получает** пустой 403 без `Set-Cookie`, без записи в БД и без письма: гард — первая инструкция тела; зависимости до него не пишут (`get_db` только открывает сессию без запросов и без commit — `app/dependencies.py:22-26`; `forbid_when_impersonating` читает токен и БД не трогает — `:354-358`, `:376`); `BackgroundTasks` регистрируются только внутри тела. `[VERIFIED: замер на копии A, одноразовый пробный тест вне репозитория]` `/login` с верными учётными данными и `Sec-Fetch-Site: cross-site` → `403`, тело `''`, `Set-Cookie` пуст — и без htmx, и с ним; `/forgot-password/send-code` (известный адрес) с `cross-site` → `403` `''`; `/register/send-code` с `Origin: https://evil.example` → `403` `''`; в таблице `EmailVerificationCode` после этого нет строк ни для известного адреса, ни для нового, а три отправителя не вызваны ни разу; те же формы со `Sec-Fetch-Site: same-origin`, с `Origin: http://test` и без заголовков → `200`. Нюанс для тестов: поля `Form(...)` разбирает FastAPI ДО тела, поэтому «подделка» без обязательного поля получит 422, а не 403 (побочных эффектов нет) — тесты шлют ПОЛНУЮ форму.

### Q2. Где живёт правило ORIG-01 — рекомендация: НОВЫЙ соседний модуль

**Рекомендация:** `tests/test_pages/test_origin_guard_on_form_routes.py` (имя — на усмотрение планировщика), который импортирует разборщики из `test_origin_guard_on_destructive_routes.py` (прецедент межфайлового импорта — `test_write_path_invariants.py:106-110`).

Почему не расширение действующего гейта:
1. Его вселенная — «POST + путь на `/delete`», названная числами `DESTRUCTIVE_ROUTES_FOUND_DECLARED = 5` (`:85`) и `DESTRUCTIVE_ROUTES_DECLARED = 4` (`:92`), реестр `DESTRUCTIVE_ROUTE_HANDLERS` (`:68-73`) сличается с деревом в ОБЕ стороны (`test_the_number_of_destructive_routes_is_declared`, `:263-328`). Девять маршрутов входа/регистрации/восстановления `/delete` не оканчиваются — их нельзя внести без перекройки критерия.
2. Единственный механизм расширения модулем — изъятие по владению, а он ломается на втором изъятии (Anti-Pattern выше).
3. `schedules.py::schedules_delete` уже во вселенной этого гейта (`:72`); третье правило над тем же маршрутом — «два числа, которые придётся не забыть править вместе» (`:119-124`). Поэтому вселенная расписаний нового гейта — **три** маршрута без `/delete`.
4. Админский гейт (`test_every_mutating_admin_route_checks_the_origin`, `tests/test_pages/test_admin_panel.py:2779`) — другая форма: ОДИН модуль (`ADMIN_PAGES_SOURCE`), число `ADMIN_MUTATING_ROUTE_COUNT = 6` (`:2723`). Он и есть ближайший образец «вселенная = модуль целиком», но расширять его нельзя: его имя названо изъятием в чужом гейте (`DESTRUCTIVE_ROUTE_OWNERSHIP_EXEMPTIONS["admin.py"].gate_test`, `:130-141`), и `test_every_ownership_exemption_names_a_living_gate` (`:374-413`) читает его исходник.

**Вселенные и объявленные числа нового гейта:**

| Модуль | Вселенная | Число | Обоснование |
|--------|-----------|-------|-------------|
| `app/pages/auth.py` | ВСЕ POST-обработчики | **10** | 9 новых + `stop_impersonation` (уже зовёт гард, `:805`). Включать десятый нужно: по замеру он единственный из обработчиков авторизации, который несёт гард, но не лежит ни в одной вселенной гейта полноты (`:745-761`) — иначе его гард можно снять, и ничего не покраснеет. Реестр имён: `login_submit`, `register_send_code`, `register_verify`, `register_resend_code`, `register_complete`, `stop_impersonation`, `forgot_password_send_code`, `forgot_password_verify`, `forgot_password_resend_code`, `forgot_password_reset` `[VERIFIED: замер page_post_handlers на копии A — 10 POST в auth.py]`. |
| `app/pages/schedules.py` | POST-обработчики БЕЗ пути на `/delete` | **3** | `schedules_create`, `schedules_update`, `schedules_toggle`; `schedules_delete` остаётся во вселенной разрушительного гейта. |

**Что копировать из образцов (отрицательные контроли):**
- Синтетический исходник строкой + проверка, что разборщик нашёл ровно ожидаемые имена, затем правило называет пропущенное: `_SYNTHETIC_ONE_UNGUARDED` и `test_control_a_route_without_the_guard_is_named` (`test_origin_guard_on_destructive_routes.py:423-441`, `:465-483`). Это и есть «подложенный синтетический обработчик» критерия 2.
- Контроль на БОЕВОМ исходнике: вырезать блоки гарда регуляркой и потребовать, чтобы число снятых блоков равнялось числу блоков в модуле, а пропущенных — вселенной: `test_control_negative_a_mutating_admin_route_without_the_guard_reddens` (`test_admin_panel.py:2808-2848`), регулярка `r"[ \t]*if not " + ORIGIN_GUARD + r"\(request\):\n(?:[ \t]*#.*\n)*[ \t]*return Response\(status_code=403\)\n"` (`:2825-2829`) — она переживает комментарии между `if` и `return`, как у `stop_impersonation` (`auth.py:805-818`). Для `auth.py` снимается 10 блоков, пропущенных 10; для `schedules.py` снимается 4 блока (включая `delete`), пропущенных во вселенной 3.
- Антивакуум на пустом наборе и на исходнике без POST (`test_control_the_universe_boundary_rule_reddens_on_an_empty_measure`, `:934-958`).
- **Рекомендуемое усиление D-03 (в рамках усмотрения):** правило «сверка — первая инструкция тела» для `auth.py` и «сверка — инструкция сразу после блока `if not user:`» для расписаний. Канон `ORIGIN_CHECK_BOUNDARY` (`common.py:736-747`) в суите НЕ принуждается ни одним тестом (`grep` по `tests/` — ноль вхождений), поэтому без этого правила главное свойство D-03 («до любого обращения к базе») держится только дисциплиной.

`[VERIFIED: замер прототипа правил на копии A]` объявляемые числа и контроли воспроизводятся: `auth.py` — регулярка снимает 10 блоков гарда, POST-обработчиков 10, вселенная 10, после вырезания без гарда остаются все 10, а у каждого из 10 гард — первая инструкция после докстринга; `schedules.py` — регулярка снимает 4 блока (вместе с `delete`), POST-обработчиков 4, вселенная без `/delete` — 3, после вырезания без гарда остаются 3 (у `schedules_create/update/toggle/delete` гард НЕ первая инструкция, а следующая за блоком `if not user:` — отсюда отдельная форма правила порядка для расписаний).

**Граница вселенных (честность числа):** `handlers_inside_both_gate_universes` (`:833-853`) и `GATE_UNIVERSE_HANDLERS_MEASURED = 10` (`:761`) называют «маршруты внутри вселенной гейта полноты». Новый гейт — третья вселенная; чтобы число не врало, рекомендуется ввести её в это объединение (вселенные 10 + 3 добавляются, `GATE_UNIVERSE_HANDLERS_MEASURED` 10 → 23; разность «зовут гард, но вне вселенных» после фазы — 27 − 23 = 4: `subscribe_to_plan`, `history_retry`, `ads_images_upload`, `account_phone_save` `[VERIFIED: замер на копии A — 27 зовущих гард]`). Чтобы не завести цикл импорта, определение вселенных (реестр «модуль → признак») кладётся в старый файл рядом с `ADMIN_MODULE`, а новый файл импортирует его и держит правила и контроли. Альтернатива — оставить 10 и записать в шапку границы, что новый гейт стоит вне этого счёта; она слабее (число перестаёт называть границу).

**Правило не покрывает** (и это не нужно скрывать): после фазы 11 POST-обработчиков страничного слоя гард по-прежнему НЕ зовут — `account_groups_toggle`, `accounts_connect_max_start`, `accounts_connect_tg_user_qr_status`, `…_refresh_qr`, `…_start_qr`, `…_verify_2fa`, `accounts_retry_sync`, `accounts_sync_groups`, `ads_create`, `ads_update`, `profile_post` `[VERIFIED: замер на копии A]`. Это вне ROADMAP-фазы; наблюдение для владельца вехи, не работа фазы.

### Q3. Какие гейты краснеют и какая правка нужна

Красные наборы ИЗМЕРЕНЫ (а не выведены): копия A — 7 красных; копия B — 3 красных; копия C — см. «Замер полного набора» ниже.

**Копия A (12 гардов) — 7 красных в 3 файлах, всё лечится правкой чисел и реестра:**

| # | Тест | Почему краснеет | Точная правка |
|---|------|-----------------|---------------|
| 1 | `test_origin_guard_on_destructive_routes.py::test_the_boundary_of_both_gate_universes_is_declared_by_number` | `замерено: POST-обработчиков 38 (объявлено 38), зовут гард 27 (объявлено 15), внутри вселенных обоих гейтов 10 (объявлено 10)` `[VERIFIED: замер]` | `ORIGIN_GUARD_CALL_SITES_MEASURED = 15` (`:738`) → 18 после плана расписаний → 27 после плана авторизации; число ставится ПРОГОНОМ покрасневшего правила (идиома файла, летопись `:718-737`). Если принята рекомендация Q2 — также `GATE_UNIVERSE_HANDLERS_MEASURED` (`:761`) 10 → 13 → 23. `PAGE_POST_HANDLERS_MEASURED = 38` (`:716`) НЕ двигается: новых маршрутов нет. |
| 2 | `test_write_path_invariants.py::test_the_origin_guard_is_called_only_inside_post_route_handlers` | АНТИВАКУУМ `guard_placement_offences` (`:383-387`): найдено `len(guarded)`, а `ORIGIN_GUARD_CALL_SITES_MEASURED` старое | та же константа — правка самого файла не нужна (импорт `:106-110`) |
| 3 | `…::test_control_a_guard_on_a_read_route_or_in_a_middleware_is_named` | контроль заканчивается `assert guard_placement_offences(sources) == []` на боевом дереве (`:446`) — то же число | та же константа |
| 4 | `…::test_every_origin_guard_site_answers_the_refusal_of_the_existing_consumers` | `guard_refusal_offences`: `len(refusing) != ORIGIN_GUARD_CALL_SITES_MEASURED` (`:494-499`) | та же константа. Форма отказа 12 новых мест уже дословно `return Response(status_code=403)` — отдельной правки нет |
| 5 | `…::test_control_a_refusal_with_a_body_is_named` | финальное утверждение на боевом дереве | та же константа |
| 6 | `test_htmx_gates.py::test_every_own_response_exit_of_a_converted_handler_is_declared` | `НАЙДЕН ЗАМЕРОМ, НО НЕ ОБЪЯВЛЕН` для 12 входов, вид `Response(status_code=403)` у каждого `[VERIFIED: замер — 27 измеренных против 15 объявленных; 12 NEW]` | +12 записей `_OwnResponseExit` (см. ниже) |
| 7 | `…::test_control_a_shortened_own_response_list_reddens_the_completeness_rule` | «протечка» той же жалобы за границу контроля (так же было в плане 14-06, `:5563-5569`) | лечится теми же 12 записями |

`test_the_number_of_own_response_exits_is_declared` (`:5704`) НЕ краснеет, пока записи не добавлены (длина перечня и число равны друг другу) — краснеть он начнёт, если добавить записи, не подняв `OWN_RESPONSE_EXITS_DECLARED`.

**`OWN_RESPONSE_EXITS` — сколько записей и из чего каждая:**
- **12 записей, по одной на обработчик** (9 авторизации + 3 расписаний); ключ `entry="app/pages/<модуль>.py::<имя>"`, `kind="Response(status_code=403)"` — это ТОЧНАЯ строка, которую выдаёт `_own_response_builds` (`:4954`: `kind = f"{name}(status_code={status})"`), замер подтвердил `{'Response(status_code=403)'}` для всех 27.
- Поля `_OwnResponseExit` `[VERIFIED: tests/test_pages/test_htmx_gates.py:4992-5006]`: `entry: str`, `kind: str`, `reason: str`, `lifting_condition: str`, `decision_state: str`.
- Что требуют правила (`:5613-5676`): все пять полей непусты; `lifting_condition` обязано содержать подстроки `"Фаза 11"` (`:5653`) и `"ВЛАДЕЛЬЦУ"` (`:5660`); `reason` обязано содержать `_OWN_RESPONSE_PRICE.split(":")[0]`, то есть «ЦЕНА НАЗВАНА ТРЕМЯ СЛЕДСТВИЯМИ» (`:5669`); `decision_state` обязано совпасть с `_DECISION_REFERENCE = re.compile(r"\bD-\d{2}\b|\bокн[оа]\s+№?\s*\d+")` (`:4240`, правило `:5679-5701`) — состояние `DECISION_OWNER_D01_F21` называет «`21-CONTEXT.md` D-01» и этим выражением принимается.
- Образцы записей — `schedules_delete` (`:5385-5400`) и `stop_impersonation` (`:5429-5454`). Условие снятия — по образцу `LIFTING_CONDITION_OWN_RESPONSE_RETURN` (`:5070-5081`): префикс `LIFTING_CONDITION_OWN_RESPONSE` + «ЧЕМ ЭТОТ ВЫХОД ОТЛИЧАЕТСЯ» с Фазой 21; префикс сохраняет обе обязательные подстроки.
- Новое состояние — по образцу `DECISION_OWNER_D01_F14` (`:3649-3653`), с абзацем-пояснением «своё состояние, а не D-08 и не D-01 Ф14» (идиома абзацев `:3585-3604`, `:3632-3648`).
- `OWN_RESPONSE_EXITS_DECLARED = 15` (`:5579`) → 18 → 27 с летописью по форме `:5462-5578` (источник движения, «число поставлено прогоном покрасневшего правила» с дословной жалобой).
- Цена записи для авторизации читается так же, как у `stop_impersonation`: следствия (1) и (3) наблюдаемы (экран не перерисовывается, плашка «Действие не выполнено»); у экранов без панели следствие (2) «панель остаётся открытой» не наблюдаемо — это называется в «СВОЁ У ЭТОГО ВХОДА», а не обходится (идиома `:5408-5424`, `:5436-5450`).
- Записи можно строить циклом/генератором внутри кортежа (`*(…for …)`), но каждая получает свой `entry`; завершённость, обоснования и авторство принимают кортеж как значение.

**Копия B (отпечаток) — 3 красных `[VERIFIED: замер]`:**

| # | Тест | Почему | Правка |
|---|------|--------|--------|
| 1 | `test_auth_transport.py::test_a_short_new_password_answers_422_without_echo_on_both_transports` (`:1503`) | помощник `_verified_reset_token` (`:1480-1483`) куёт токен БЕЗ отпечатка → «Ссылка устарела» вместо 422 | токен получать настоящим потоком `verify` (чёрный ящик) либо помощником с отпечатком; утверждение «токен в ответе — подтверждённый» (`_is_verified_reset_token`, `:1486-1492`) остаётся, добавляется «и он тот же, что послан» |
| 2 | `…::test_a_new_password_leaves_for_the_login_by_a_full_load_with_the_notice` (`:1726`) | ДВЕ причины сразу: токен без отпечатка и повтор того же токена на втором транспорте | ПЕРЕПИСАТЬ (D-05), см. Pattern ниже |
| 3 | `test_htmx_post_pairs.py::test_every_pair_case_answers_both_transports[forgot_password_reset-новый пароль — успех]` | арранжировщик `_arrange_forgot_reset_success` (`:1378-1395`) куёт токен без отпечатка | токен получить настоящим `verify` для пользователя, которого арранжировщик заводит (аргументы `client, db, settings, identity` это позволяют); `POST_PAIR_CASES_DECLARED = 81` (`:2542`) не двигается |

Зелёными на копии B остались: `test_password_reset.py` (весь поток настоящий: `:130-192`, `:196-231`), `test_a_vanished_user…` (`:1696`, токен без отпечатка + пользователя нет → «Пользователь не найден.» из-за порядка «пользователь → отпечаток»), `test_the_last_recovery_steps_are_refused_under_another_identity…` (`:1810`, отказ в зависимости до тела), `test_stale_recovery_links…` (токен `"x"`), `test_send_code_parity.py`, `test_impersonation*`, `test_reset_code_source.py`, `test_cookie_flags.py` (регистрационный токен без отпечатка), `test_htmx_response_layer.py`, `test_notices_*`, `test_services/test_auth_service.py`.

**Правило Фазы 14 (`test_auth_transport.py:1726`) — как переписать (D-05):** два независимых восстановления (два адреса, либо один адрес с токеном, выкованным ПОСЛЕ первой смены), по токену на транспорт; прежние утверждения сохраняются — 302 без htmx + `RESET_DONE_LANDING` + `_no_session_cookie_at_all`; 204 + `HX-Redirect` + пустое тело + `_no_session_cookie_at_all` на htmx; страница входа `RESET_DONE_LANDING` рисует `RESET_DONE_TEXT` ДО якоря; вход новым паролем даёт 302 на `/dashboard`. Летопись «КОГДА CR-02 БУДУТ ЧИНИТЬ…» (`:1744-1748`) НЕ стирается — дописывается пометка «починка состоялась в Фазе 21» (идиома D-30/D-32 проекта). `[VERIFIED: tests/test_pages/test_auth_transport.py:1744-1748]` — текст летописи: «КОГДА CR-02 БУДУТ ЧИНИТЬ, ЭТО ПРАВИЛО ОБЯЗАНО ПОКРАСНЕТЬ — на втором POST… Чинить надо ПРАВИЛО (развести два транспорта на два токена), а не возвращать переигрывание ради зелени».

**Сквозные гейты D-08 — итог по каждому:**
- `test_htmx_post_pairs.py`: `POST_PAIR_CASES_DECLARED = 81` не двигается (отказ по источнику в реестр пар не входит — граница объяснена там же, `:1335-1338`); **`PAIRED_302_ASSERTIONS_DECLARED = 193` (`:3556`) двигает каждое новое утверждение `status_code == 302` на POST к переведённому обработчику с литеральным адресом**. Новые тесты фазы нужно писать БЕЗ литерального `== 302` там, где возможно (утверждать исход: cookie поставлена, строка изменилась, `location` равен литералу), а где неизбежно — число ставится прогоном покрасневшего `test_the_number_of_paired_302_assertions_is_the_declared_one`, и ЕДИНСТВЕННЫЙ план волны правит эту строку. Переписанное правило Фазы 14 сохраняет по одному литералу 302 на сброс пароля и на вход — число не меняется (замер B: зелёное).
- `test_schedule_invariants.py`: на копии A зелёное. Правило `10-55#9` (`:517-551`) судит КАЖДЫЙ `PRAGMA ignore_check_constraints = ON` по `app/`, `scripts/`, `tests/`: новые тесты расписаний не должны снимать проверки СУБД; если понадобится строка вне области значений — `try/finally` с `rollback()` первой строкой `finally`. Правила `10-55#0` и `10-55#2` стерегут `compute_next_run_at`, `_clean_times`, `_reject_malformed_times`, `validate_timezone` — гард их не трогает.
- `test_send_code_parity.py`: зелёное. Сверка не считает запросы к БД, а сличает статусы, нормализованные тела, записи кода и вызовы отправителей (`:63-69`, `:362-399`); гард ДО БД паритет «известный/неизвестный» сохраняет тривиально (оба получают один 403).
- `test_impersonation.py`, `test_impersonation_gate.py`: зелёные; `test_a_cross_origin_return_is_refused_with_a_bare_403_on_both_transports` (`:2010-2051`) — образец идиомы чужого источника.
- `*_degrades_without_htmx` (`tests/test_pages/test_editor_schedules.py:2141` и др.): шаблонов фаза не трогает; тест-клиент без заголовков проходит гард.

### Q4. Деталь реализации D-02

- **Где считать:** `app/services/auth_service.py`, рядом с `create_verification_token` (`:143`) — одно место, константа имени claim, как `ACTOR_CLAIM` (`:21`). Сигнатуры: `create_verification_token(..., *, fingerprint=None)` (именованный-только, остальные вызовы байт-в-байт прежние); `decode_verification_token` НЕ меняется (возвращает всю нагрузку); новый помощник `password_fingerprint(password_hash, secret_key)` и `password_fingerprint_matches(claim, password_hash, secret_key)` (Pattern 2).
- **Как `forgot_password_verify` получает хеш без смены того, что ответ говорит об учётке:** сегодня `has_account = await _address_has_account(db, email)` (`auth.py:1012`) — запрос `select(User.id)` (`:156-164`). Рекомендуется заменить его в ЭТОМ обработчике запросом `select(User.password_hash).where(User.email == email)` и `has_account = stored_hash is not None`: число и порядок обращений к БД у известного и неизвестного адреса остаются равными (один запрос на тот же шаг), ветка неверного кода, счёт попыток и тексты не меняются. Прочие шаги продолжают звать `_address_has_account`. Ни один тест не стережёт имя `_address_has_account` (`grep` по `tests/` пуст). Токен выпускается в той же ветке, где сегодня (`:1056`) — только после совпадения кода И существующей учётки.
- **Сравнение:** `forgot_password_reset` после `if not user:` (`:1181-1185`) и до `if len(password) < 6:` (`:1187`): `if not password_fingerprint_matches(payload.get(RESET_FINGERPRINT_CLAIM), user.password_hash, settings.secret_key):` → тот же экран и тот же текст, что у первой ветки: `_screen_builders(request, "forgot_password", error="Ссылка устарела. Начните сброс пароля заново.")` + `respond_screen(...)` `[VERIFIED: app/pages/auth.py:1169-1175]`. Токен без `pwf` (выпущенный до выката) проходит ровно этой ветвью: `payload.get(...)` → `None` → «не совпало».
- **Регистрационные токены:** `purpose="email_verification"` и вызовы без `fingerprint` дают прежнюю нагрузку; `register_complete` (`:686-692`) и JSON-регистрация `app/routes/auth.py:45-48` не меняются. Побочное наблюдение: JSON-регистрация принимает ЛЮБОЙ `verified` токен подходящего адреса, и токен восстановления тоже; на существующий адрес она отвечает «Email already registered», так что вреда нет — вне рамки.
- **Короткий пароль (D-04):** `token=token` (входящий) вместо `create_verification_token(...)` в `_screen_builders(..., "forgot_password_reset", email=email, token=…, error="Пароль должен быть не менее 6 символов")`; код 422 и текст прежние (`respond_field_error`). `exp` не продлевается, потому что строка токена та же. Две фразы после правки перестают быть правдой и правятся датированной летописью (идиома D-30/D-32: прежняя редакция называется, а не стирается): докстринг `forgot_password_reset` — «токен — новый подтверждённый, как сегодня» `[VERIFIED: app/pages/auth.py:1155-1158]`, и докстринг теста `test_a_short_new_password_answers_422_without_echo_on_both_transports` — «Короткий новый пароль — 422, текст прежний, пароля в теле нет, новый токен (D-03, D-04)» `[VERIFIED: tests/test_pages/test_auth_transport.py:1506]`. Тот же оборот в `register_complete` (`:667-670`) остаётся верным — ветка регистрации вне рамки (Deferred).
- **Что видит тот, чей токен повторён / выпущен до выката:** экран начала восстановления («Ссылка устарела. Начните сброс пароля заново.»), 200 на обоих транспортах (`test_stale_recovery_links_return_to_the_start_with_200`, `:1664-1692`, закрепляет форму для токена `"x"`).
- **JWT читается без ключа:** подтверждено замером (Anti-Patterns). Хеш пароля в токен не идёт; отпечаток без `secret_key` из JWT назад в хеш не обращается, а при утечке самого `secret_key` JWT и так подделываются.
- **Прототип RED → GREEN для RESET-01/02** `[VERIFIED: замер, три одноразовых пробных теста вне репозитория, прогнаны на копии HEAD и на копии B]`. Токен берётся настоящим `verify` (посев кода, POST `/forgot-password/verify`, разбор скрытого поля `token`). На `HEAD` (CR-02 воспроизведён): повтор того же токена → `302` (а не «Ссылка устарела»), вход вторым «новым» паролем `302`, первым — `422` (второй пароль перекрыл первый); три подряд отказа «короткий пароль» с токеном `expires_minutes=5` → `422`, но токен в ответе НЕ равен входящему (выпущен новый); токен без `pwf` принимается (`302`); два токена, выпущенные до смены, оба срабатывают (`302 302`). На копии B: повтор → `200` «Ссылка устарела», вход первым паролем `302`, вторым `422`; три отказа → `(422, токен равен входящему)` ×3; токен без `pwf` → `200` «Ссылка устарела»; параллельный токен после смены → `200` «Ссылка устарела». Это и есть RED-улики для задач плана 21-01: конкретные утверждения падают на старом коде и держатся на новом.
- **Побочное свойство:** любое изменение `users.password_hash` гасит все выпущенные токены адреса. Других писателей хеша в `app/` два — создание пользователя (`auth.py:714`, `routes/auth.py:56`) и сам `reset` (`:1198`) `[VERIFIED: grep]`; смены пароля в профиле нет.

### Q5. Что стоит ПЕРЕД телом и куда ставить гард (D-03)

Зависимости перед телом `[VERIFIED: app/pages/auth.py, чтение сигнатур]`:

| Обработчик (до правки) | Зависимости/параметры до тела | Читают БД / шлют до тела? | Место гарда |
|---|---|---|---|
| `login_submit` `:341` | `get_db`, `get_settings`, `Form` email/password | нет (сессия без запросов) | ПЕРВАЯ инструкция после докстринга (до `select(User)` `:364`) |
| `register_send_code` `:392` | + `BackgroundTasks` | нет; письмо ставится только в теле | первая (до `_address_has_account` `:421`) |
| `register_verify` `:474` | `get_db`, `get_settings` | нет | первая (до `decode_verification_token` `:504`) |
| `register_resend_code` `:567` | + `BackgroundTasks` | нет | первая (до `decode…` `:594`) |
| `register_complete` `:656` | `get_db`, `get_settings` | нет | первая (до `decode…` `:686`) |
| `forgot_password_send_code` `:898` | + `BackgroundTasks`, `forbid_when_impersonating` | `forbid…` читает токен, БД не трогает (`dependencies.py:354-358`) | первая (до `_address_has_account` `:932`); порядок «зависимость → сверка» сохраняется (под чужой личностью отвечает зависимость) |
| `forgot_password_verify` `:974` | `…`, `forbid_when_impersonating` | нет | первая (до `decode…` `:1002`) |
| `forgot_password_resend_code` `:1063` | + `BackgroundTasks`, `forbid…` | нет | первая (до `decode…` `:1091`) |
| `forgot_password_reset` `:1144` | `forbid_when_impersonating` | нет | первая (до `decode…` `:1168`) |

Расписания `[VERIFIED: app/pages/schedules.py]`: у всех трёх нет зависимостей кроме `get_db`, `get_settings` и параметров `AdIdForm`/`ScheduleIdPath` (проверка величины — первым использованием в теле, отдельно). Тело начинается с `user = await get_user_from_cookie(request, db, settings)` (читает субъекта по первичному ключу — это и фиксирует канон `ORIGIN_CHECK_BOUNDARY`, `common.py:736-747`: «СВЕРКА ИСТОЧНИКА — ПОСЛЕ ПРАВ И ДО ЧТЕНИЯ ЦЕЛЕВОЙ СТРОКИ»). Точные места до правки: `schedules_create` — после блока `if not user: return await respond(request, redirect="/login")` (`:1023-1025`), до `id_in_column(ad_id)` и до `_ownership_verdict`; `schedules_update` — после `:1247-1249`, до `id_in_column(schedule_id)`; `schedules_toggle` — после `:1507-1509`, до `await request.form()` (`:1514`). Образец места — `schedules_delete` (`:1697`, гард `:1713`). Правило `guard_placement_offences` (`test_write_path_invariants.py:356-388`) проверяет только, что обращение к гарду стоит в теле POST-обработчика маршрута, а не ПОЗИЦИЮ в теле — позицию сегодня не принуждает никто (см. усиление в Q2).

### Q6. Швы «ничего не изменилось» (D-07)

| Побочный эффект | Шов в репозитории | Заметка |
|---|---|---|
| Письмо не отправлено | фикстура `mail` — `patch("app.pages.auth.send_password_reset_email" / "send_verification_email" / "send_registration_attempt_email", new_callable=AsyncMock)`, `test_settings.smtp_host = "smtp.test"`; утверждение `.assert_not_called()` `[VERIFIED: tests/test_pages/test_send_code_parity.py:124-139]` | ⚠️ без `smtp_host` тест вакуумен (Pitfall 2). Фикстура локальна в файле — новый модуль заводит свою копию. Фоновая задача завершается внутри `await client.post(...)` (ASGITransport), как и в паритетных тестах. |
| Кодовая запись не создана / не погашена | `select(EmailVerificationCode).where(email, purpose)` — помощник `_records` (`test_send_code_parity.py:92-99`); для `verify` — `attempts` не вырос, `verified_at is None` | посев живого кода — `_seed_code`/`_seed_recovery_code` (`test_auth_transport.py:432`, `:1463-1477`) |
| Нет cookie сессии | `_no_session_cookie_at_all(response)` (`test_auth_transport.py:1495-1499`) — «ни одного заголовка `set-cookie` с cookie сессии»; плюс контрольный GET защищённой страницы без cookie в клиенте | для `/login` — правильные учётные данные + `Sec-Fetch-Site: cross-site` → 403, пустое тело, нет `Set-Cookie` |
| Пароль не изменился | `select(User.password_hash).where(User.email == …)` до/после (`test_auth_transport.py:1823-1830`) и/или вход старым паролем | клиент и приложение делят ОДНУ сессию `db_session` (`conftest.py:62`) — перед чтением после запроса `db_session.expire_all()` |
| Строка расписания не изменилась | посев `_seed_ad`/`_seed_account`/`_seed_schedule`, фикстуры `owner`/`authed_client`, `_schedules(db_session)` с `expire_all()` (`tests/test_pages/test_schedule_ownership.py:33-98`); сравнивать поля и `is_active`, `next_run_at` | для `toggle` — состояние ДО и ПОСЛЕ при `cross-site` |
| Чужой источник у образцов | `{"Sec-Fetch-Site": "cross-site"}` (`test_admin_panel.py:2853`, `:2882-2918`), `{"Origin": "https://evil.example"}` (`test_impersonation.py:2027`, `test_billing_payment_errors.py:70`), оба заголовка (`test_history_retry.py:291`) | HTTP-теста чужого источника для `schedules_delete` в суите НЕТ (его держит только AST-гейт) — образец для расписаний — админский |

**Свой источник и без заголовков (обязательные контроли, иначе гард «отказывать всегда» остался бы зелёным):** `{"Sec-Fetch-Site": "same-origin"}` и/или `{"Origin": "http://test"}` (базовый адрес клиента — `http://test`, `conftest.py:65`), с `HX-Request: true` и без; образец «ГРАНИЦА СВЕРХУ» — `test_the_destructive_admin_actions_still_work_from_the_own_page` (`test_admin_panel.py:2921-2950`); запрос без заголовков уже проходит весь остальной корпус, но одно явное утверждение «без заголовков проходит» стоит в новом модуле (критерий 1).

### Q7. Реестр запретов и гейты записей

- Реестр: `.planning/milestones/v2.1-phases/15-uprochnenie-i-svodnyy-obhod-47-form/15-prohibitions-registry.yaml` `[VERIFIED: scripts/prohibitions_census.py:97-105]`; вселенная переписи — `.planning/phases/*/[0-9]*-PLAN.md` плюс архивы `ARCHIVED_PHASES_DIRS` (`:98-101`).
- Что краснеет от новых PLAN-файлов: `tests/test_planning/test_plan_prohibitions_census.py` — биекция «перепись ↔ реестр» (растущая половина). Перепись — элементы блока `must_haves.prohibitions` в шапке каждого плана; тождество строки — путь плана + индекс в блоке.
- Действие оркестратора при коммите планов (не планов): `uv run python scripts/prohibitions_census.py --seed-registry` (идемпотентен по тождествам, не двигает записанные поля, новые строки получают засеянные значения), затем `uv run python scripts/prohibitions_census.py --check` (код 0; сейчас «реестр: 1019 строк, биекция с переписью — согласие» `[VERIFIED: замер]`), затем `uv run pytest tests/test_planning/test_plan_prohibitions_census.py -q`. Шапку реестра руками НЕ править — она принадлежит скрипту (`--seed-registry` перезапишет, ручная летопись краснит правило идемпотентности засева).
- Строки запретов планов этой фазы классифицирует Фаза 23 (ROADMAP: «биекция … засевает строки запретов каждого нового плана», CENS-01…04), поэтому планы 21 только заводят блоки `prohibitions`, не классифицируют.
- `tests/test_planning/test_state_progress_matches_roadmap.py`: `test_the_machine_readable_progress_is_derived_from_the_roadmap`, `test_the_prose_plan_counts_agree_with_the_marks` — краснеют, если счёт планов в `STATE.md` (`progress.total_plans` / `completed_plans`) разошёлся с отметками плана в `ROADMAP.md`. Сейчас `total_plans: 0`, у Фазы 21 `**Plans**: TBD`. Оркестратор после планирования: дописать СПИСОК планов в ROADMAP руками (верб аннотации при «TBD» молчит — MEMORY.md) и свести `progress` в STATE; на исполнении — тот же шаг при каждой отметке плана.
- `test_requirement_completion_follows_verification.py`: требования ORIG-01/02, RESET-01/02 нельзя отмечать выполненными до вердикта верификации фазы; число строк требований объявлено — фаза его не двигает.
- `test_executed_plans_kept_their_scope.py` судит коммиты планов фаз 10/15 — к Фазе 21 отношения не имеет.
- Угрозы: идентификаторы `T-21-NN` не повторяются между планами фазы (гейт уникальности ID угроз gsd-core 1.16 — MEMORY.md).

### Q8. Нарезка на планы и волны

`workflow.tdd_mode: true` `[VERIFIED: .planning/config.json]`; планы — `type: tdd` (гейт TDD меряет только на `type: tdd`, MEMORY.md). RED-улика — текст падения конкретного утверждения (например `ПЕРЕЧЕНЬ СОБСТВЕННЫХ ВЫХОДОВ РАЗОШЁЛСЯ…` или «чужой источник получил 302 вместо 403»), а не код возврата; для `pytest` годится `--junitxml`.

**Горячие точки (редактировать в одной волне может только один план):** `app/pages/auth.py`; `tests/test_pages/test_htmx_gates.py`; `tests/test_pages/test_origin_guard_on_destructive_routes.py` (числа); `tests/test_pages/test_htmx_post_pairs.py` (число 302 и арранжировщики).

| Волна | План | Тип | Файлы (продукт / тесты) | Закрывает |
|---|---|---|---|---|
| 1 | **21-01** — токен восстановления одноразовый | tdd | `app/services/auth_service.py`; `app/pages/auth.py` (ТОЛЬКО тела `forgot_password_verify` и `forgot_password_reset`); `tests/test_pages/test_auth_transport.py` (помощник + переписанное правило + летопись), `tests/test_pages/test_htmx_post_pairs.py` (арранжировщик `:1378`), `tests/test_services/test_auth_token.py` или `test_auth_service.py` (свойства отпечатка), новый `tests/test_pages/test_reset_token_single_use.py` | RESET-01, RESET-02 |
| 1 | **21-02** — сверка источника на расписаниях | tdd | `app/pages/schedules.py` (3 строки); `tests/test_pages/test_htmx_gates.py` (`DECISION_OWNER_D01_F21` + 3 записи + `DECLARED` 15 → 18); `tests/test_pages/test_origin_guard_on_destructive_routes.py` (`ORIGIN_GUARD_CALL_SITES_MEASURED` 15 → 18; реестр вселенных); новый гейт-модуль `test_origin_guard_on_form_routes.py` (вселенная расписаний 3 + контроли); новый поведенческий тест расписаний | ORIG-02 (+ основа ORIG-01) |
| 2 | **21-03** — сверка источника на экранах авторизации | tdd | `app/pages/auth.py` (9 строк, первые в теле); `app/pages/common.py` (датированная летопись докстринга); `tests/test_pages/test_htmx_gates.py` (+9 записей, `DECLARED` 18 → 27); `test_origin_guard_on_destructive_routes.py` (числа 18 → 27, вселенные 13 → 23); тот же гейт-модуль (вселенная авторизации 10 + первая-инструкция-тела + контроли); новый поведенческий тест авторизации | ORIG-01 |

Зависимости: 21-03 зависит от 21-01 (те же файлы `auth.py` — обработчики восстановления, ближайшие строки правок) и от 21-02 (состояние решения, гейт-модуль, числа). 21-01 ∥ 21-02: наборы файлов не пересекаются, при условии что 21-02 не вводит литералов `== 302` (иначе `PAIRED_302_ASSERTIONS_DECLARED` в `test_htmx_post_pairs.py` — конфликт с 21-01). Если контекста исполнителя не хватает, 21-03 делится: 21-03a — гард + гейты + числа, 21-03b (волна 3) — матрица поведенческих тестов по девяти обработчикам.

Каждый диспатч называет сквозные гейты поимённо (D-08) и предупреждает: исполнители отключают `tests/test_planning/`; цепочка «тест → коммит» только через `&&`; `graphify update .` после правок кода.

## Common Pitfalls

### Pitfall 1: суита не видит сверки источника по построению
**What goes wrong:** тест, отправляющий POST без заголовков, зелен и без гарда, и с гардом. Красный тест «чужой источник → 403» невозможен без явных заголовков.
**Why it happens:** `is_same_origin` пропускает запрос без `Origin` и `Sec-Fetch-Site`, а клиент httpx их не шлёт (`app/pages/common.py:885-892`; `conftest.py:59-66`).
**How to avoid:** каждый тест ORIG ставит `Sec-Fetch-Site: cross-site` и/или чужой `Origin` (чужой хост — `evil.example`), и у каждого обработчика есть контроли «свой источник» и «без заголовков».
**Warning signs:** тест чужого источника проходит на дереве БЕЗ гарда — значит, он вакуумен.

### Pitfall 2: проверка «письмо не ушло» вакуумна при пустом `smtp_host`
**What goes wrong:** `_deliver_email` при `settings.smtp_host == ""` пишет `smtp_not_configured` и возвращается, не вызывая отправителя (`app/pages/auth.py:206-209`); `test_settings.smtp_host=""` по умолчанию (`conftest.py:36`).
**How to avoid:** фикстура `mail` с `smtp_host = "smtp.test"` и подменой ВСЕХ трёх отправителей `app.pages.auth`; красная проверка на дереве без гарда — вызов отправителя ровно один раз при `cross-site` на `send-code` для известного адреса.

### Pitfall 3: `exp` у JWT — целые секунды, и повтор в ту же секунду побайтово идентичен
**What goes wrong:** тест RESET-02 «короткий пароль не продлевает токен» сравнивает `exp` двух токенов; старый код чеканил новый токен с `exp = now + 30 мин`, но два токена, выпущенные в ту же секунду, совпадают ПОБАЙТНО — тест позеленеет на сломанном коде нерегулярно.
**How to avoid:** входящий токен для этого правила выковать с коротким сроком — `create_verification_token(email, secret, verified=True, purpose="password_reset", expires_minutes=5, fingerprint=…)` — и утверждать, что токен в ответе РАВЕН входящему (старый код выдал бы 30-минутный, `exp` отличается на ~25 минут → красный). Остальные правила (RESET-01, сквозной поток) идут настоящим потоком `send-code → verify → reset` и от формулы отпечатка не зависят.

### Pitfall 4: помощники «подтверждённый токен» без отпечатка
**What goes wrong:** любой тест, который кует подтверждённый токен восстановления вручную, после D-02 получает «Ссылка устарела» (замер: 3 красных теста). Токен без `pwf` для пользователя, которого нет, по-прежнему даёт «Пользователь не найден.» — порядок проверок.
**How to avoid:** получать токен настоящим `verify` (чёрный ящик, формула отпечатка не импортируется — идиома файла `test_send_code_parity.py:26-27`: «ТЕКСТЫ ВЫПИСАНЫ БУКВАЛЬНО, А НЕ ИМПОРТИРОВАНЫ»); формулу отпечатка закрепляют отдельные юнит-свойства (не равен хешу, не содержит его фрагмента, меняется при смене хеша, зависит от секрета, регистрационный токен не несёт `pwf`).

### Pitfall 5: число литералов 302 и `PAIRED_302_ASSERTIONS_DECLARED`
**What goes wrong:** новое утверждение `status_code == 302` на POST к литеральному адресу переведённого обработчика (`/login`, `/schedules/…`, `/forgot-password/reset`) молча сдвигает число 193 (`test_htmx_post_pairs.py:3556`); адрес, собранный выражением, краснит правило пар поимённо (`:2803-2806`).
**How to avoid:** утверждать исход, а не литерал; иначе число ставит ЕДИНСТВЕННЫЙ план волны прогоном покрасневшего правила.

### Pitfall 6: «зелёное» ложится на один шаг раньше красного
**What goes wrong:** `pytest …; git commit` коммитит и при красном (MEMORY.md); добавление 12 гардов делает красными 7 гейтов, и план обязан довести их до зелёного В ТОМ ЖЕ коммите.
**How to avoid:** `&&`; порядок задач плана — красный тест → строки гарда → числа и записи реестра → зелёный прогон гейтов.

### Pitfall 7: докстринг `is_same_origin` перестаёт быть правдой, а гейта на него нет
**What goes wrong:** абзацы «ОСТАЛЬНЫЕ ДВАДЦАТЬ ТРИ серверного рубежа НЕ несут… вход, регистрация и восстановление пароля… создание, правка и тумблер расписания» (`app/pages/common.py:858-864`) после фазы утверждают обратное. Ни один тест докстринг не читает (`grep` по `tests/` пуст) — молчаливое устаревание.
**How to avoid:** датированная летопись по идиоме проекта D-30/D-32 (прежняя редакция называется, а не стирается) в плане 21-03; логика функции не меняется.

### Pitfall 8: `Origin: null` и `Referrer-Policy`
**What goes wrong:** по спецификации Fetch нативная форма-POST под `Referrer-Policy: no-referrer` шлёт `Origin: null`; `urlsplit("null").hostname is None`, и `is_same_origin` такой запрос отвергает (`app/pages/common.py:888-891`, правило `test_a_hostless_origin_is_not_the_same_origin_as_a_hostless_request`). Сегодня заголовка политики в проекте нет (`grep -ri referrer app nginx` пуст), а `Sec-Fetch-Site` современных браузеров решает один и стоит выше. `[ASSUMED]` (A2) — поведение браузеров из спецификации, не из этой сессии.
**How to avoid:** не добавлять `Referrer-Policy: no-referrer` без пересмотра гарда; ручной обход «вход в реальном браузере с JS и без» после выката — пункт приёмки.

### Pitfall 9: гонка двух одновременных повторов
Описана в Pattern 3; закрытие — `with_for_update()`; без него «ровно один раз» верно для последовательных повторов, а не для двух запросов в одно мгновение.

### Pitfall 10: токены, выпущенные до выката
Окно ≤ 30 минут (D-02): находящиеся посреди восстановления получат «Ссылка устарела» и пройдут шаги заново. Принятая цена; в сводке плана и в приёмке названа прямо.

## Code Examples

### Обработчик авторизации с гардом (форма, которую принимают все гейты)
```python
# Source: образец app/pages/auth.py:805-818 (stop_impersonation) — ТОЛЬКО две строки; комментарий-канон
# ссылается на ORIGIN_CHECK_BOUNDARY, не копирует его (идиома плана 10-32)
async def login_submit(request: Request, email: str = Form(...), password: str = Form(...),
                       db: AsyncSession = Depends(get_db), settings: Settings = Depends(get_settings)):
    """…докстринг…"""
    if not is_same_origin(request):
        return Response(status_code=403)
    result = await db.execute(select(User).where(User.email == email))
    ...
```

### Обработчик расписания с гардом
```python
# Source: образец app/pages/schedules.py:1697-1713 (schedules_delete) — после прав, до чтения целевой строки
user = await get_user_from_cookie(request, db, settings)
if not user:
    return await respond(request, redirect="/login")

if not is_same_origin(request):
    return Response(status_code=403)

schedule_usable = id_in_column(schedule_id)   # …прежнее тело
```

### `forgot_password_reset` после правки (набросок порядка)
```python
# Source: набросок; порядок проверен на копии B
payload = decode_verification_token(token, settings.secret_key)
if not payload or not payload.get("verified") or payload.get("purpose") != "password_reset":
    ...  # прежний экран «Ссылка устарела…»
email = payload["email"]

result = await db.execute(select(User).where(User.email == email).with_for_update())
user = result.scalar_one_or_none()
if not user:
    ...  # прежний «Пользователь не найден.»

if not password_fingerprint_matches(
    payload.get(RESET_FINGERPRINT_CLAIM), user.password_hash, settings.secret_key
):
    ...  # ТОТ ЖЕ экран «Ссылка устарела. Начните сброс пароля заново.» (respond_screen)

if len(password) < 6:
    ...  # 422, токен — ВХОДЯЩИЙ `token`, не create_verification_token(...)

user.password_hash = hash_password(password)
await db.commit()
```

### Негативный контроль гейта на боевом исходнике (форма админского гейта)
```python
# Source: tests/test_pages/test_admin_panel.py:2825-2848 (образец)
block = re.compile(
    r"[ \t]*if not " + ORIGIN_GUARD + r"\(request\):\n"
    r"(?:[ \t]*#.*\n)*"
    r"[ \t]*return Response\(status_code=403\)\n"
)
stripped, removed = block.subn("", original)
assert removed == GUARD_BLOCKS_IN_MODULE   # auth.py: 10, schedules.py: 4
assert gate_missing(stripped) == UNIVERSE   # auth.py: 10 имён, schedules.py: 3 (без delete)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Подтверждённый токен восстановления без привязки; короткий пароль чеканит свежий | Токен несёт отпечаток текущего хеша; короткий пароль отдаёт входящий | Фаза 21 (D-02, D-04) | Повтор и параллельные токены гаснут после смены пароля; окно восстановления считается от подтверждения кода |
| Сверка источника на 15 POST (удаления, админка, оплата, повтор, загрузка, номер) | + 12 (вход, регистрация, восстановление, три формы расписаний) | Фаза 21 (D-01) | В суите машинно закрыты 27 из 38 POST-обработчиков страничного слоя |
| `samesite="lax"` как единственный рубеж на входе/регистрации/расписаниях | + серверная сверка источника как второй рубеж | Фаза 21 | Закрывается login-CSRF и подделка форм расписаний |

**Deprecated/outdated:** утверждения докстринга `is_same_origin` о «двадцати трёх не несущих» (Pitfall 7); строка `PROJECT.md:166` про «гасит `verified_at`» — обновляется при закрытии фазы, не планами (D-02).

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | RFC 2104 §5 допускает усечение HMAC до длины не короче половины выхода хеша и не короче 80 бит; 128 бит — достаточно | Pattern 2 | Низкий: длина — на усмотрение планировщика (CONTEXT), 128 бит с запасом выше любого порога |
| A2 | Нативная форма-POST под `Referrer-Policy: no-referrer` шлёт `Origin: null` (Fetch Standard); современные браузеры шлют `Sec-Fetch-Site` и он решает один | Pitfall 8 | Низкий: сегодня политики в проекте нет; риск только при будущем добавлении заголовка |
| A3 | Умолчание изоляции боевой СУБД — Read Committed (проект его не переопределяет; сам тип СУБД в боевом контуре — PostgreSQL по `CLAUDE.md`, фактическая настройка сервера не проверялась), поэтому цитата документации о `SELECT FOR UPDATE` применима к бою; на живой PostgreSQL это не гонялось | Pattern 3 | Низкий–средний: без блокировки два одновременных повтора теоретически оба меняют пароль; на SQLite тестами это не доказать |
| A4 | Выкат сопровождается ручным обходом входа в реальном браузере (с JS и без) — пункт приёмки владельца | Pitfall 8 | Низкий: процессный, не кодовый |
| A5 | Именование новых файлов тестов (`test_origin_guard_on_form_routes.py`, …) и констант (`RESET_FINGERPRINT_CLAIM = "pwf"`) — предложение разведки, не требование | Structure | Нулевой: на усмотрение планировщика |

## Open Questions (RESOLVED)

Все три развилки закрыты рекомендациями разведки, без решения владельца (оркестратор `/gsd-plan-phase 21`, 2026-11-24: заголовок помечен `(RESOLVED)`, по существу ничего не менялось).

1. **Включать ли новый гейт в границу вселенных (`GATE_UNIVERSE_HANDLERS_MEASURED` 10 → 23)?**
   - What we know: число называет «маршруты внутри вселенной гейта полноты»; новый гейт — третья вселенная; без включения число перестаёт называть границу.
   - What's unclear: вкус проекта — заводить определение вселенных в старом файле (импорт без цикла) или лениво импортировать новый.
   - Recommendation: РЕШЕНО разведкой — включить, определение вселенных держать в старом файле рядом с `ADMIN_MODULE`. Владельца не спрашивать.
2. **`with_for_update()` на выборке пользователя в `forgot_password_reset`.**
   - What we know: закрывает гонку двух параллельных повторов; на SQLite не рисуется; прецедент в `payment_service.py:908`.
   - What's unclear: нужна ли она в рамках «срабатывает ровно один раз» (D-02 о ней молчит).
   - Recommendation: РЕШЕНО разведкой — включить (одна опция на существующей выборке), назвать не прогнанной на живой PostgreSQL (A3). Владельца не спрашивать.
3. **Нужны ли пара «токен уже использован» в `POST_PAIR_CASES`?**
   - What we know: ответ идентичен «устаревшей ссылке» (уже есть случай с токеном `"x"`); новый случай двигает `POST_PAIR_CASES_DECLARED` 81.
   - Recommendation: РЕШЕНО — не добавлять; правила RESET-01/02 живут в новом модуле, а реестр пар остаётся прежним.

Вопросов, которые обязан решить владелец, нет: оба решения владельца (D-01, D-02) закрывают ветвления, а остальное — усмотрение.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python (проектный `.venv`) | тесты, замеры | ✓ | 3.12.13 | — |
| `uv` | `uv run pytest` | ✓ | 0.12.1 | — |
| `just` | `just test` | ✓ | 1.45.0 | `uv run pytest tests/` |
| pytest / pytest-asyncio / httpx | тесты | ✓ | 9.0.2 / 1.3.0 / в `.venv` | — |
| `graphify` CLI | ориентация по коду | ✓ | граф `graphify-out/graph.json` есть (может отставать от дерева — `graphify update .`) | `grep` после graphify |
| PostgreSQL / Redis | в тестах не нужны (SQLite in-memory) | — | — | — |

**Missing dependencies with no fallback:** нет.
**Missing dependencies with fallback:** нет. Живая PostgreSQL для прогона `FOR UPDATE` в среде разведки недоступна — A3 (основание — документация PostgreSQL).

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 9.0.2 + pytest-asyncio 1.3.0, httpx `AsyncClient(ASGITransport)` |
| Config file | нет отдельного `pytest.ini`; `tests/conftest.py` (`pytest_configure` `:485`), тесты помечены `@pytest.mark.asyncio` |
| Quick run command | `uv run pytest tests/test_pages/test_origin_guard_on_form_routes.py tests/test_pages/test_origin_guard_on_destructive_routes.py -q` |
| Full suite command | `just test` (`uv run pytest tests/ -v`, ≈46 мин, таймаут 5400 с — только оркестратор) |

Время гейтов на HEAD (замер, 2026-11-24): `test_htmx_gates.py` 84 теста ≈ 33 с; `test_write_path_invariants.py` 13 ≈ 17 с; `test_origin_guard_on_destructive_routes.py` 12 ≈ 3 с; `test_send_code_parity.py` 15 ≈ 11 с; `test_auth_transport.py` 40 ≈ 21 с; `test_htmx_post_pairs.py` 89 ≈ 71 с. Все шесть вместе — ≈ 3 мин.

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ORIG-01 | на каждом из 9 POST авторизации чужой источник → пустой 403, нет `Set-Cookie`, письмо не ушло, кодовая запись не создана/не погашена, пароль не изменён; свой источник (с htmx и без) и «без заголовков» проходят | integration | `uv run pytest tests/test_pages/test_origin_guard_auth_behaviour.py -q` | ❌ Wave 0 (новый) |
| ORIG-01 | AST-правило перечисляет POST `auth.py` (вселенная 10) и краснеет на подложенном обработчике без сверки; антивакуум; первая инструкция тела; вырезание блоков гарда из боевого `auth.py` краснит 10 имён | unit (AST) | `uv run pytest tests/test_pages/test_origin_guard_on_form_routes.py -q` | ❌ Wave 0 (новый) |
| ORIG-01/02 | числа вызовов гарда и реестр собственных выходов сходятся с деревом | gate | `uv run pytest tests/test_pages/test_origin_guard_on_destructive_routes.py tests/test_pages/test_write_path_invariants.py tests/test_pages/test_htmx_gates.py -q` | ✅ (правка чисел/записей) |
| ORIG-02 | на `/schedules/new`, `/schedules/{id}/edit`, `/schedules/{id}/toggle` чужой источник → пустой 403, строка расписания (поля, `is_active`, `next_run_at`) не изменилась; своя форма работает с JS и без | integration | `uv run pytest tests/test_pages/test_origin_guard_schedule_behaviour.py -q` | ❌ Wave 0 (новый) |
| ORIG-02 | вселенная расписаний 3 (без `/delete`) в новом гейте | unit (AST) | `uv run pytest tests/test_pages/test_origin_guard_on_form_routes.py -q` | ❌ Wave 0 |
| RESET-01 | повтор того же подтверждённого токена после успешной смены → «Ссылка устарела», пароль второй раз не меняется (вход первым новым паролем работает, вторым — нет); параллельный токен того же адреса мёртв; токен без `pwf` отвергнут | integration | `uv run pytest tests/test_pages/test_reset_token_single_use.py -q` | ❌ Wave 0 (новый) |
| RESET-01 | свойства отпечатка: не равен хешу и не содержит его фрагмента; меняется со сменой хеша; зависит от секрета; нагрузка регистрационного токена без `pwf`; параметр выпуска именованный-только | unit | `uv run pytest tests/test_services/test_auth_token.py -q` | ✅ файл есть (добавить тесты) |
| RESET-02 | повторные короткие пароли → тот же токен (строка равна входящей, `exp` не вырос — токен с `expires_minutes=5`), 422 и прежний текст | integration | `uv run pytest tests/test_pages/test_reset_token_single_use.py -q` | ❌ Wave 0 |
| RESET-02 | переписанное правило Фазы 14: два независимых восстановления, оба транспорта, 302/204+`HX-Redirect`, нет cookie, исход на экране входа; летопись дополнена | integration | `uv run pytest tests/test_pages/test_auth_transport.py::test_a_new_password_leaves_for_the_login_by_a_full_load_with_the_notice tests/test_pages/test_auth_transport.py::test_a_short_new_password_answers_422_without_echo_on_both_transports -q` | ✅ (переписать) |

### Sampling Rate
- **Per task commit:** точечный файл(ы) задачи (`≈ 1–20 с`) через `&&`-цепочку с коммитом.
- **Per wave merge:** шесть сквозных гейтов — `uv run pytest tests/test_pages/test_origin_guard_on_destructive_routes.py tests/test_pages/test_write_path_invariants.py tests/test_pages/test_htmx_gates.py tests/test_pages/test_htmx_post_pairs.py tests/test_pages/test_send_code_parity.py tests/test_pages/test_auth_transport.py tests/test_pages/test_schedule_invariants.py tests/test_pages/test_impersonation.py tests/test_pages/test_impersonation_gate.py tests/test_pages/test_password_reset.py -q` (≈ 4–5 мин).
- **Phase gate:** полная суита (`just test`, таймаут 5400 с) и `tests/test_planning/` зелёные — до `/gsd-verify-work`; прогоны полной суиты и `tests/test_planning/` — делает оркестратор.

### Wave 0 Gaps
- [ ] `tests/test_pages/test_origin_guard_on_form_routes.py` — ORIG-01/02, AST-гейт, вселенные 10 и 3, контроли
- [ ] `tests/test_pages/test_origin_guard_auth_behaviour.py` — ORIG-01, поведение
- [ ] `tests/test_pages/test_origin_guard_schedule_behaviour.py` — ORIG-02, поведение
- [ ] `tests/test_pages/test_reset_token_single_use.py` — RESET-01, RESET-02
- [ ] Новые файлы НЕ вводят литералов `status_code == 302` на литеральных адресах переведённых обработчиков (Pitfall 5)
- Установка фреймворка не требуется.

## Security Domain

`security_enforcement` включён (`workflow.security_enforcement: true`, `security_asvs_level: 1`, `security_block_on: high`) `[VERIFIED: .planning/config.json]`.

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication (V2.5 — восстановление учётных данных) | yes | одноразовый, привязанный к состоянию пароля токен (D-02); срок 30 минут не продлевается (D-04); код восстановления из `secrets` уже закрыт Фазой 6 |
| V3 Session Management | no | cookie сессии не меняется (набор атрибутов `_session_cookie_attrs`); завершение прочих сессий после смены пароля — Deferred |
| V4 Access Control (V4.2.2 — защита изменяющих запросов от межсайтовой подделки) | yes | серверная сверка источника `is_same_origin` на 12 новых POST; номер требования взят из докстринга гарда `[VERIFIED: app/pages/common.py:751-758]` («ASVS L1 (V4.2.2) требует защиты изменяющих состояние запросов от межсайтовой подделки») |
| V5 Input Validation | yes | токен — подписанный JWT (подпись и `exp` проверяет `jose`), `purpose` и `verified` проверяются, `pwf` — строка, сверяемая в постоянное время |
| V6 Cryptography | yes | HMAC-SHA256 штатным `hmac`, ключ — существующий `secret_key`, доменная метка; свою криптографию не писать |

(Расшифровки V2.5/V3/V5/V6 за пределами V4.2.2 — `[ASSUMED]`: сняты по памяти об ASVS 4.0, не из текста стандарта в этой сессии.)

### Known Threat Patterns for FastAPI cookie-session + htmx

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Межсайтовая форма на вход/регистрацию/восстановление (login-CSRF, отправка кода на чужой адрес, смена пароля) — CR-01 | Tampering / Spoofing | `is_same_origin` первой инструкцией; голый 403 |
| Различение учётки по отказу сверки | Information Disclosure | сверка стоит ДО обращения к БД; ответ не зависит от адреса (D-03; quick 261124-ei9) |
| Воспроизведение и самообновление токена восстановления — CR-02, T-14-21 | Elevation of Privilege | отпечаток пароля; тот же входящий токен на коротком пароле; сверка в постоянное время |
| Чтение хеша пароля из полезной нагрузки JWT | Information Disclosure | в токен идёт только HMAC-производное, хеш не идёт |
| Гонка двух параллельных повторов токена | Tampering | `SELECT … FOR UPDATE` на пользователе (A3) |
| Токены, выпущенные до выката | — | принятая цена окна ≤ 30 мин (D-02) |
| Принятый риск T-14-21 | — | эта фаза снимает принятие (CONTEXT canonical refs) |

## Sources

### Primary (HIGH confidence)
- Код репозитория, прочитанный в этой сессии (`Read`/`sed`): `app/pages/auth.py`, `app/pages/schedules.py`, `app/pages/common.py:690-892`, `app/services/auth_service.py`, `app/routes/auth.py:25-85`, `app/dependencies.py:22-26,238-386`, `app/templates/includes/htmx_config.html:184-198`, `app/templates/includes/htmx_error_banner.html:306-330`, `app/templates/auth_base.html`, `nginx/nginx.conf.template`, `docker-compose.prod.yml`.
- Тесты и гейты, прочитанные в этой сессии: `tests/test_pages/test_origin_guard_on_destructive_routes.py` (целиком), `test_write_path_invariants.py:90-530`, `test_htmx_gates.py:3575-3675,4740-5920`, `test_htmx_post_pairs.py:1280-1480,2270-2330,2536-2548,2780-2930,3470-3600`, `test_auth_transport.py:1455-1914`, `test_password_reset.py:100-232`, `test_send_code_parity.py:1-150,360-400`, `test_admin_panel.py:2700-2960`, `test_impersonation.py:2010-2091`, `test_schedule_invariants.py:434-583`, `test_schedule_ownership.py:28-127`, `tests/conftest.py:20-140,273-316`, `tests/test_services/test_auth_service.py:25-80`.
- Замеры на копиях дерева (`git archive HEAD`, интерпретатор боевого `.venv`): A — 12 гардов (7 красных, 350 зелёных в 11 файлах); B — отпечаток (3 красных, 490 зелёных в 14 файлах); C — см. «Замер полного набора»; `graphify query` (карта потребителей `is_same_origin`, `forgot_password_reset`).
- `.planning/ROADMAP.md` §Phase 21, §Phase 23; `.planning/REQUIREMENTS.md`; `.planning/STATE.md` §Blockers/Concerns; `scripts/prohibitions_census.py` (`--check` прогнан); `.planning/config.json`.

### Secondary (MEDIUM confidence)
- Документация PostgreSQL, «Transaction Isolation», раздел Read Committed (`https://www.postgresql.org/docs/current/transaction-iso.html`, получена WebFetch в этой сессии) — семантика `SELECT … FOR UPDATE`.
- MEMORY.md владельца проекта (описания предыдущих проходов гейтов и ловушек оркестратора).

### Tertiary (LOW confidence)
- Знание о спецификации Fetch (`Origin: null` под `no-referrer`) и о формулировках ASVS 4.0 — без проверки в этой сессии (A2, раздел Security Domain).

## Замер полного набора (копия C: 12 гардов + отпечаток, без правки тестов)

`[VERIFIED: замер, копия C = A + B, тесты не правились]` Все прочие тестовые файлы, которые обращаются к затронутым маршрутам (отбор — `grep` по `tests/` на `"/login"`, `/register/`, `forgot-password`, `/schedules/`, `impersonation/stop`; 40 файлов из `tests/test_pages`, `tests/test_routes`, `tests/test_templates` и `tests/test_schedules_out_of_domain_resume.py`, кроме уже прогнанных в A и B и кроме `tests/test_planning/`) дали **`1596 passed`, ноль красных** за 18 мин 51 с. Среди них — `test_responsive_markup`, `test_editor_schedules`, `test_schedule_ownership`, `test_registration`, `test_blocked_user`, `test_profile`, `test_billing_section`, `test_access_gate`, `test_degradation_pairs`, `test_form_inventory`, `test_markup_literal_inventory`.

Итого на неправленных тестах от продуктового кода фазы краснеют ровно **10 тестов в 5 файлах** (7 + 3 из таблиц Q3): три гейта числа/реестра от 12 гардов и три теста от отпечатка. Это и есть полный список правок существующих тестов. Прогоны A и B — в таблицах Q3 с именами; полный прогон `just test` и `tests/test_planning/` делает оркестратор (в этой сессии не гонялись: полная суита ≈ 46 мин, а `tests/test_planning/` читает `.planning/`, которого нет в копиях).

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — только stdlib и уже установленные зависимости, версии сняты `uv pip list`.
- Architecture: HIGH — места правок, порядок проверок и красные наборы измерены на копиях A и B.
- Pitfalls: HIGH для пунктов 1–7 (воспроизведены или прочитаны), MEDIUM для 8–9 (спецификация/боевая СУБД не проверены).

**Research date:** 2026-11-24
**Valid until:** 2026-12-24 (внутри вехи v2.3; числа гейтов — `ORIGIN_GUARD_CALL_SITES_MEASURED = 15`, `OWN_RESPONSE_EXITS_DECLARED = 15`, `PAIRED_302_ASSERTIONS_DECLARED = 193`, `GATE_UNIVERSE_HANDLERS_MEASURED = 10` — актуальны на `HEAD` 960029e4 и устареют, если фаза 22 тронёт те же гейты раньше)
