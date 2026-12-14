---
phase: 21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya
verified: 2026-12-14T04:15:09Z
status: passed
score: 5/5 must-haves verified
covered_files: [
  ".planning/milestones/v2.3-phases/21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-01-PLAN.md",
  ".planning/milestones/v2.3-phases/21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-01-SUMMARY.md",
  ".planning/milestones/v2.3-phases/21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-02-PLAN.md",
  ".planning/milestones/v2.3-phases/21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-02-SUMMARY.md",
  ".planning/milestones/v2.3-phases/21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-03-PLAN.md",
  ".planning/milestones/v2.3-phases/21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-03-SUMMARY.md",
  ".planning/milestones/v2.3-phases/21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-04-PLAN.md",
  ".planning/milestones/v2.3-phases/21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-04-SUMMARY.md",
  ".planning/milestones/v2.3-phases/21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya/21-UAT.md",
  "app/pages/auth.py",
  "app/pages/common.py",
  "app/pages/schedules.py",
  "app/services/auth_service.py",
  "tests/test_pages/test_auth_transport.py",
  "tests/test_pages/test_htmx_gates.py",
  "tests/test_pages/test_htmx_post_pairs.py",
  "tests/test_pages/test_origin_guard_auth_behaviour.py",
  "tests/test_pages/test_origin_guard_on_destructive_routes.py",
  "tests/test_pages/test_origin_guard_on_form_routes.py",
  "tests/test_pages/test_origin_guard_schedule_behaviour.py",
  "tests/test_pages/test_reset_token_single_use.py",
  "tests/test_services/test_auth_service.py"
]
covered_digest: "v4:sha256:85f980f53906dc4f7f81694c2e73b4f6fb067bb93c9aa11bf0c4f97a0ffeffa9"
behavior_unverified: 0
overrides_applied: 0
requirements:
  ORIG-01: verified
  ORIG-02: verified
  RESET-01: verified
  RESET-02: verified
---

# Фаза 21: Верификационный отчёт (сверка источника и одноразовый токен восстановления)

**Цель фазы:** запрос с чужого сайта не может от имени пользователя ни войти, ни зарегистрироваться, ни сменить пароль, ни создать, изменить или переключить расписание, а подтверждённый токен восстановления срабатывает ровно один раз — долг безопасности v2.1 (CR-01, CR-02 Фазы 14; WR-06 Фазы 10) закрыт.
**Проверено повторно:** 2026-12-14 на коммите `fbf271c2`
**Статус:** `passed`. Подтверждены 5 критериев дорожной карты и оба пункта приёмки.

Отчёт устарел после изменения `tests/test_pages/test_htmx_post_pairs.py` в фазе 22. Дифф добавляет заглушки адреса воркера в тесты синхронизации групп. Проверки авторизации, восстановления и расписаний сохранены. При повторном запуске все 375 тестов девяти модулей прошли. GSD подтвердил 17 из 17 артефактов и 10 из 10 объявленных связей четырёх планов. Исходная проверка от 2026-11-24 приведена ниже.

## Достижение цели

### Наблюдаемые истины (контракт ROADMAP)

| # | Истина | Статус | Доказательство |
|---|--------|--------|----------------|
| 1 | Чужой источник на любой из девяти изменяющих POST авторизации получает голый 403 и ничего не меняет; свой сайт и клиент без заголовков проходят | ✓ VERIFIED | `app/pages/auth.py`: `if not is_same_origin(request): return Response(status_code=403)` первой инструкцией тела в `login_submit` (378), `register_send_code` (447), `register_verify` (540), `register_resend_code` (642), `register_complete` (744), `forgot_password_send_code` (1005), `forgot_password_verify` (1091), `forgot_password_resend_code` (1201), `forgot_password_reset` (1310) — прочитано глазами по каждому. Поведенческие тесты `test_origin_guard_auth_behaviour.py` параметризованы по шагу × транспорт (htmx/без) × чужой/свой/без заголовков; проверяют, что сессия не выдана, письмо не отправлено, пароль не изменён, токен отказом не потрачен, ответ на известный и неизвестный адрес одинаков |
| 2 | Правило по дереву перечисляет изменяющие POST `auth.py`, краснеет на обработчике без сверки; синтетический обработчик доказывает не-вакуумность | ✓ VERIFIED | `test_origin_guard_on_form_routes.py`: `test_every_form_route_checks_the_origin`, `test_control_a_synthetic_form_route_without_the_guard_is_named`, `test_control_an_unguarded_handler_appended_to_the_live_auth_module_is_named`, `test_control_the_form_route_rules_redden_on_an_empty_measure`. Моя собственная проба: удалил сверку из `forgot_password_reset` в рабочем дереве — гейт покраснел с `изменяющая форма не сверяет источник запроса: auth.py::forgot_password_reset`; файл восстановлен, `git status` чист |
| 3 | Создание, правка и переключение расписания отказывают чужому источнику, расписание не меняется; своя форма работает | ✓ VERIFIED | `app/pages/schedules.py`: guard в `schedules_create` (1035), `schedules_update` (1270), `schedules_toggle` (1543) сразу после проверки пользователя и до границы величины/выборки строки. `test_origin_guard_schedule_behaviour.py` — отказ и «ничего не изменилось» по 3 обработчикам × 2 транспорта × чужие заголовки, плюс свой источник и без заголовков |
| 4 | После успешной смены пароля повтор того же подтверждённого токена отказывает, пароль второй раз не меняется | ✓ VERIFIED | `auth_service.py`: `password_fingerprint` (HMAC-SHA256 на `secret_key` с доменной меткой, 32 hex-знака), `password_fingerprint_matches` (`hmac.compare_digest` по байтам, нестрока → False). `forgot_password_verify` выпускает токен с `fingerprint=` от хеша пароля; `forgot_password_reset` читает пользователя с `.with_for_update()` и сверяет отпечаток до проверки длины. Тесты `test_reset_token_single_use.py` (tracer, htmx, параллельный токен, токен без `pwf`) зелёные. Все остальные выпуски `create_verification_token(... purpose="password_reset")` (1012, 1043, 1246) без `verified=True`, их отвергает обработчик смены |
| 5 | «Короткий пароль» не выдаёт свежий токен с продлённым сроком; правило Фазы 14 переписано, не удалено и не ослаблено | ✓ VERIFIED | Ветка `len(password) < 6` в `forgot_password_reset` возвращает входящий `token`, а не `create_verification_token`; `test_a_short_password_returns_the_same_token_and_never_extends_the_window` зелёный. `test_a_new_password_leaves_for_the_login_by_a_full_load_with_the_notice` (`test_auth_transport.py:1769`) сохранил имя и все утверждения (302/204+`HX-Redirect`, нет cookie, вход новым паролем), но теперь питается двумя токенами, выданными настоящим подтверждением кода (`_recovered_token`) — переигрывание одного токена не возвращено, летопись в докстринге |

**Оценка:** 5/5 истин подтверждено, 0 присутствуют без поведенческой проверки.

### Обязательные артефакты

| Артефакт | Ожидание | Статус | Детали |
|----------|----------|--------|--------|
| `app/services/auth_service.py` | отпечаток, сверка, параметр `fingerprint` именованный-только | ✓ VERIFIED | существует, содержателен, подключён из `app/pages/auth.py` |
| `app/pages/auth.py` | 9 сверок источника + одноразовый токен | ✓ VERIFIED | прочитано; провод от выпуска до сверки цел |
| `app/pages/schedules.py` | 3 сверки источника | ✓ VERIFIED | прочитано |
| `app/pages/common.py` | канон `ORIGIN_CHECK_BOUNDARY`, докстринг `is_same_origin` | ✓ VERIFIED | датированные записи фазы 21 внесены |
| `tests/test_pages/test_origin_guard_on_form_routes.py` | третий гейт полноты (auth + schedules) | ✓ VERIFIED | включая контрольные «красные» тесты |
| `tests/test_pages/test_origin_guard_auth_behaviour.py`, `..._schedule_behaviour.py`, `test_reset_token_single_use.py` | поведенческие доказательства | ✓ VERIFIED | не заглушки, 780/240/316 строк |

### Ключевые связи

| От | К | Через | Статус |
|----|---|-------|--------|
| `forgot_password_verify` | токен с `pwf` | `fingerprint=password_fingerprint(stored_hash, secret_key)` | ✓ WIRED |
| `forgot_password_reset` | отпечаток пользователя | `password_fingerprint_matches(payload.get("pwf"), user.password_hash, …)` | ✓ WIRED |
| 12 изменяющих POST | `is_same_origin` | первая инструкция тела | ✓ WIRED |
| гейт полноты | живое дерево | AST по `auth.py` / `schedules.py` | ✓ WIRED (проба с удалением — красный) |

### Поведенческие проверки

| Поведение | Команда | Результат | Статус |
|-----------|---------|-----------|--------|
| 7 модулей фазы (одиночный запуск, не весь набор) | `pytest test_reset_token_single_use test_origin_guard_on_form_routes test_origin_guard_auth_behaviour test_origin_guard_schedule_behaviour test_origin_guard_on_destructive_routes test_auth_transport test_auth_service -p no:randomly` | 202 passed | ✓ PASS |
| Гейт краснеет на снятой сверке | удаление guard в `forgot_password_reset`, затем гейт | `FAILED test_every_form_route_checks_the_origin` | ✓ PASS (файл восстановлен) |
| Полный набор (замер оркестратора, HEAD `b4c06f96`) | `uv run pytest tests/ -q` | 6457 passed, 3 skipped, 0 failed; позже менялся только `.planning/` | принято на веру оркестратора, не перезапускалось |

### Покрытие требований

| Требование | План | Описание | Статус | Доказательство |
|------------|------|----------|--------|----------------|
| ORIG-01 | 21-03, 21-04 | девять изменяющих POST авторизации + правило по дереву | ✓ SATISFIED | истины 1 и 2 |
| ORIG-02 | 21-02 | три POST расписаний | ✓ SATISFIED | истина 3 |
| RESET-01 | 21-01 | токен срабатывает один раз | ✓ SATISFIED (гонка подтверждена в UAT) | истина 4 |
| RESET-02 | 21-01 | короткий пароль не продлевает окно; правило Ф14 переписано | ✓ SATISFIED | истина 5 |

Все четыре требования отмечены `Complete`. ORIG-02 отражено в 21-02-SUMMARY, ORIG-01 в 21-04-SUMMARY, RESET-01 и RESET-02 в 21-01-SUMMARY.

### Антипаттерны

Добавленные строки `app/` и `tests/` за фазу не содержат `TBD` / `FIXME` / `XXX`. Заглушек нет.

| Находка 21-REVIEW | Серьёзность | Влияние на must-have |
|-------------------|-------------|----------------------|
| IN-01: гейты по дереву не проверяют, что тело блока возвращает 403 | ℹ️ Info | Не подрывает истины: тело в живом коде проверено мной по всем 12 местам, а отказ с 403 закреплён поведенческими тестами по каждому из 9 + 3 маршрутов. Остаётся риск будущей регрессии «guard с `pass`», который поймают только поведенческие тесты — рекомендуется усилить `_is_the_guard_block` |
| IN-02: `forgot_password_verify` дублирует запрос аккаунта | ℹ️ Info | Поведенчески эквивалентно (нужен хеш для отпечатка); риск дрейфа при смене `_address_has_account`. Цель не затрагивает |

Обе записи в `21-REVIEW-DISPOSITION.md` остаются `open`; не переписывались.

### Именованная граница, принятая заранее

Запрос без обоих заголовков `Origin` / `Sec-Fetch-Site` пропускается (контракт критерия 1 требует именно этого, граница выписана в докстринге `is_same_origin`). Это не пробел фазы.

### Приёмка

Оба пункта закрыты владельцем 2026-11-25. [Отчёт приёмки](21-UAT.md)

1. На локальном PostgreSQL 16.16 в 20 из 20 раундов с двумя запросами пароль изменился ровно один раз. В 10 из 10 раундов с пятью запросами победил один запрос.
2. Владелец проверил формы в Chrome и подтвердил пустой 403 для формы с чужого сайта.

### Итог по пробелам

Все пять критериев выполнены. Четыре требования подтверждены автоматическими проверками и результатами приёмки.

_Исходный отчёт: 2026-11-24, Claude (gsd-verifier)._
