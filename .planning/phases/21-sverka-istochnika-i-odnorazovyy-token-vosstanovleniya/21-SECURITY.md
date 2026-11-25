---
phase: "21"
slug: "sverka-istochnika-i-odnorazovyy-token-vosstanovleniya"
status: verified
# threats_open = count of OPEN threats at or above workflow.security_block_on severity (the blocking gate)
threats_open: 0
asvs_level: 1
created: "2026-11-25"
---

# Phase 21 — Security

> Per-phase security contract: threat register, accepted risks, and audit trail.

Реестр собран из блоков `<threat_model>` планов 21-01…21-04 (составлен на этапе плана) и разделов `## Threat Flags` четырёх сводок; все четыре сводки заявили «None» — новых сетевых точек, путей авторизации и схем нет. Уровень ASVS 1, порог блокировки `high`: сверка мер — по коду и тестам на уровне grep, аудитор не порождался (короткий путь `/gsd-secure-phase`: `threats_open: 0`, реестр плановый, ASVS 1). `T-21-SC` повторяется во всех четырёх планах как одна и та же угроза и записан один раз; номерные угрозы `T-21-01…T-21-20` идут без пропусков — 20 номерных плюс `T-21-SC`.

Область кода — `app/services/auth_service.py` (`password_fingerprint`, `password_fingerprint_matches`, именованный-только `fingerprint` у `create_verification_token`), `app/pages/auth.py` (девять сверок источника, отпечаток и `with_for_update()` в `forgot_password_reset`), `app/pages/schedules.py` (три сверки), `app/pages/common.py` (канон `ORIGIN_CHECK_BOUNDARY`). Сверка `is_same_origin(request)` — 14 вхождений в `auth.py` + `schedules.py` (12 новых фазы и прежние разрушительные маршруты); `hmac.compare_digest` — `auth_service.py:190`; `.with_for_update()` — `auth.py:1325`. Все 20 тестов-улик, названных в реестрах планов, существуют; модули фазы (`test_reset_token_single_use`, `test_origin_guard_on_form_routes`, `test_origin_guard_auth_behaviour`, `test_origin_guard_schedule_behaviour`, `test_auth_service`, `test_send_code_parity`) прогнаны на `2928015b`: 165 passed. `pyproject.toml` / `uv.lock` фазой не менялись. Ручные остатки (`T-21-05` — блокировка на живом PostgreSQL; `T-21-20` / A4 — обход в реальном браузере) закрыты приёмкой `21-UAT.md` 2026-11-25 (тесты 1 и 2, `status: complete`).

---

## Trust Boundaries

| Boundary | Description | Data Crossing |
|----------|-------------|---------------|
| браузер → `POST /forgot-password/reset` | токен — недоверенный ввод из скрытого поля формы; подпись и `exp` проверяет `jose` | подтверждённый токен восстановления, новый пароль |
| JWT-нагрузка → кто угодно | средний сегмент токена читается без ключа (base64url) | адрес, `purpose`, `verified`, отпечаток `pwf` (HMAC, не хеш) |
| два параллельных запроса → строка `users` | гонка повтора одного токена | `password_hash` |
| сторонний сайт → `POST /schedules/*` | браузер прикладывает cookie сессии к межсайтовой форме сам (`samesite="lax"` — единственный рубеж до фазы) | состояние расписаний |
| сторонний сайт → `POST /login`, `/register/*`, `/forgot-password/*` | формы до входа; браузер жертвы выполнит переход и примет `Set-Cookie` | учётные данные, коды, письма, cookie сессии |
| заголовки `Origin` / `Sec-Fetch-Site` → `is_same_origin` | выставляет браузер; клиент без обоих проходит по объявленной границе D-01 | признак своего источника |
| ответ на отказ → наблюдатель | код и тело ответа не должны различать учётки | факт существования учётки |
| исходник `app/pages/` → гейты суиты | полнота сверки держится разбором дерева | — |

---

## Threat Register

| Threat ID | Category | Component | Severity | Disposition | Mitigation | Status |
|-----------|----------|-----------|----------|-------------|------------|--------|
| T-21-01 | Elevation of Privilege (повтор подтверждённого токена после смены пароля — CR-02) | `forgot_password_reset` | high | mitigate | отпечаток `pwf` сверяется после чтения пользователя (`password_fingerprint_matches`); `test_tracer_a_used_reset_token_is_refused_and_the_password_stays`, `test_a_used_reset_token_is_refused_on_the_htmx_transport_too`, `test_a_token_from_a_parallel_recovery_dies_with_the_password_change` (`tests/test_pages/test_reset_token_single_use.py`); снимает принятие T-14-21 | closed |
| T-21-02 | Elevation of Privilege (самопродление окна коротким паролем — CR-02) | ветка короткого пароля `forgot_password_reset` | high | mitigate | на экран отдаётся входящий `token` (D-04); `test_a_short_password_returns_the_same_token_and_never_extends_the_window` | closed |
| T-21-03 | Information Disclosure (хеш пароля в читаемой нагрузке JWT) | `create_verification_token`, `password_fingerprint` | high | mitigate | HMAC-SHA256 на `secret_key` с доменной меткой, 32 hex-знака; `test_the_fingerprint_hides_the_password_hash` (`tests/test_services/test_auth_service.py`) | closed |
| T-21-04 | Information Disclosure (сравнение отпечатка по времени) | `password_fingerprint_matches` | medium | mitigate | `hmac.compare_digest` по байтам (`auth_service.py:190`), нестроковый claim → `False`; `test_a_malformed_fingerprint_claim_never_matches_and_never_raises` | closed |
| T-21-05 | Tampering (два одновременных повтора одного токена) | выборка пользователя в `forgot_password_reset` | medium | mitigate | `.with_for_update()` (`auth.py:1325`) + `test_the_reset_reads_the_user_under_a_row_lock`; остаток (живой PostgreSQL) закрыт `21-UAT.md` тест 1: 20/20 и 10/10 раундов — ровно один 302, контроль без блокировки 9/10 двойных смен | closed |
| T-21-06 | Denial of Service (токены, выпущенные до выката, отклоняются) | переход на выпуск с `pwf` | low | accept | AR-21-01 | closed |
| T-21-07 | Information Disclosure (различение учёток на шаге подтверждения) | `forgot_password_verify` | medium | mitigate | чтение `select(User.password_hash)` на месте прежнего вопроса — один запрос для обоих исходов; `tests/test_pages/test_send_code_parity.py` | closed |
| T-21-08 | Tampering (межсайтовое создание, правка, переключение расписания — WR-06 Фазы 10) | `schedules_create`, `schedules_update`, `schedules_toggle` | high | mitigate | `is_same_origin` сразу после прав, голый 403; `test_tracer_a_cross_site_toggle_is_refused_and_the_schedule_stays`, `test_a_cross_origin_schedule_change_is_refused_and_changes_nothing` | closed |
| T-21-09 | Information Disclosure (отказ по источнику как признак существования строки) | место сверки в трёх обработчиках расписаний | medium | mitigate | сверка до чтения строк (канон `ORIGIN_CHECK_BOUNDARY`); `test_the_origin_guard_stands_where_its_module_puts_it` | closed |
| T-21-10 | Spoofing (не-браузерный клиент без `Origin` и `Sec-Fetch-Site` проходит) | граница `is_same_origin` | low | accept | AR-21-02; граница закреплена `test_a_schedule_change_without_origin_headers_still_passes` | closed |
| T-21-11 | Tampering (новый изменяющий POST формы без сверки) | `tests/test_pages/test_origin_guard_on_form_routes.py` | medium | mitigate | вселенная разбором дерева с числом и реестром, синтетический и боевой отрицательные контроли; `test_every_form_route_checks_the_origin` | closed |
| T-21-12 | Spoofing (login-CSRF — CR-01 Фазы 14) | `login_submit` | high | mitigate | сверка первой инструкцией, голый 403 без `Set-Cookie`; `test_tracer_a_cross_site_login_gets_a_bare_403_and_no_session`, `test_a_cross_origin_login_is_refused_on_both_transports`; боевой браузер — `21-UAT.md` тест 2 («пустая страница с кодом 403») | closed |
| T-21-13 | Tampering (межсайтовые шаги регистрации — CR-01) | `register_send_code`, `register_verify`, `register_resend_code`, `register_complete` | high | mitigate | сверка первой инструкцией; `test_a_cross_origin_registration_step_is_refused_and_changes_nothing` | closed |
| T-21-14 | Information Disclosure (отказ по источнику как признак учётки) | место сверки на регистрации | medium | mitigate | сверка до любого обращения к базе; `test_a_cross_origin_send_code_answers_a_known_and_a_new_address_alike` | closed |
| T-21-15 | Spoofing (клиент без `Origin` и `Sec-Fetch-Site` проходит) | граница `is_same_origin` | low | accept | AR-21-02; граница закреплена `test_the_own_page_and_a_headerless_client_still_pass_every_registration_step` | closed |
| T-21-16 | Elevation of Privilege (межсайтовая смена пароля утёкшим токеном — CR-01) | `forgot_password_reset` | high | mitigate | сверка первой инструкцией, до разбора токена; `test_a_cross_origin_recovery_step_is_refused_and_changes_nothing`, `test_a_cross_origin_refusal_does_not_spend_the_reset_token` | closed |
| T-21-17 | Denial of Service / Tampering (межсайтовая рассылка кодов восстановления, трата попыток) | `forgot_password_send_code`, `forgot_password_verify`, `forgot_password_resend_code` | medium | mitigate | сверка первой инструкцией; `test_a_cross_origin_recovery_step_is_refused_and_changes_nothing` (запись кода, попытки, вызовы `send_password_reset_email`) | closed |
| T-21-18 | Information Disclosure (отказ по источнику как признак учётки на восстановлении) | место сверки на восстановлении | medium | mitigate | сверка до вопроса об учётке; `test_a_cross_origin_recovery_send_code_answers_a_known_and_an_unknown_address_alike` | closed |
| T-21-19 | Tampering (новый изменяющий POST авторизации без сверки) | `tests/test_pages/test_origin_guard_on_form_routes.py` | high | mitigate | вселенная «все POST `auth.py`» с числом и реестром; `test_control_an_unguarded_handler_appended_to_the_live_auth_module_is_named`; проба верификатора (снятая сверка → красный гейт) | closed |
| T-21-20 | Spoofing (`Origin: null` под будущим `Referrer-Policy: no-referrer`; клиент без заголовков) | граница `is_same_origin` | low | accept | AR-21-03; ручной обход A4 выполнен — `21-UAT.md` тест 2 | closed |
| T-21-SC | Tampering | npm/pip/cargo installs (21-01…21-04) | high | mitigate | установок нет — только stdlib `hmac`, `hashlib` (21-RESEARCH §Package Legitimacy Audit); `pyproject.toml` / `uv.lock` фазой не менялись | closed |

*Status: open · closed · open — below high threshold (non-blocking)*
*Severity: critical > high > medium > low — only open threats at or above workflow.security_block_on count toward threats_open*
*Disposition: mitigate (implementation required) · accept (documented risk) · transfer (third-party)*

---

## Accepted Risks Log

| Risk ID | Threat Ref | Rationale | Accepted By | Date |
|---------|------------|-----------|-------------|------|
| AR-21-01 | T-21-06 | токены восстановления, выпущенные до выката (без `pwf`), отклоняются; окно ≤ 30 минут у тех, кто был посреди восстановления — начинают заново | владелец, D-02 (`21-CONTEXT.md`) — цена отказа от миграции | 2026-11-24 |
| AR-21-02 | T-21-10, T-21-15 | клиент без `Origin` и `Sec-Fetch-Site` проходит: браузер, способный отправить межсайтовую форму, шлёт `Origin` на POST; отказ по отсутствию обоих не добавил бы защиты; граница описана в докстринге `is_same_origin` и закреплена правилами «без заголовков проходит» | владелец, D-01 (`21-CONTEXT.md`); планы 21-02, 21-03 | 2026-11-24 |
| AR-21-03 | T-21-20 | `Origin: null` под будущей `Referrer-Policy: no-referrer` — заголовка политики в проекте нет, `Sec-Fetch-Site` современных браузеров решает один (RESEARCH A2, Pitfall 8); ручной обход входа в реальном браузере выполнен владельцем 2026-11-25 (`21-UAT.md` тест 2) | план 21-04 (диспозиция `accept` реестра плана), приёмка A4 — владелец | 2026-11-25 |

*Accepted risks do not resurface in future audit runs.*

---

## Security Audit Trail

| Audit Date | Threats Total | Closed | Open | Run By |
|------------|---------------|--------|------|--------|
| 2026-11-25 | 21 | 21 | 0 | `/gsd-secure-phase 21` (L1 grep по `auth_service.py`, `auth.py`, `schedules.py`, `common.py`; 20 тестов-улик на месте, модули фазы 165 passed на `2928015b`; остатки T-21-05 и T-21-20 закрыты `21-UAT.md`; аудитор не порождался — короткий путь ASVS 1) |

---

## Sign-Off

- [x] All threats have a disposition (mitigate / accept / transfer)
- [x] Accepted risks documented in Accepted Risks Log
- [x] `threats_open: 0` confirmed
- [x] `status: verified` set in frontmatter

**Approval:** verified 2026-11-25
