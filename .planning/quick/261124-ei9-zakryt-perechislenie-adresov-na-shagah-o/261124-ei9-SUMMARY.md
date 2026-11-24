---
phase: quick-261124-ei9-send-code-enumeration
plan: 01
subsystem: auth
tags: [security, enumeration, background-tasks, email, tdd]
requires: []
provides:
  - "Шаги отправки, повтора и подтверждения кода обоих путей страничной авторизации не различают состояние адреса (статус/текст/экран, минута, время ответа)"
  - "send_registration_attempt_email — письмо владельцу занятого адреса без кода"
affects: [app/pages/auth.py, app/services/email_service.py]
tech-stack:
  added: []
  patterns:
    - "холостая запись EmailVerificationCode для занятого/неизвестного адреса"
    - "доставка писем FastAPI BackgroundTasks после ответа (_deliver_email не пробрасывает исключений)"
    - "страж учётки в подтверждении кода (_address_has_account)"
key-files:
  created:
    - tests/test_pages/test_send_code_parity.py
    - .planning/todos/completed/send-code-status-reveals-account.md
  modified:
    - app/pages/auth.py
    - app/services/email_service.py
    - app/templates/auth/includes/forgot_password_verify_step.html
    - app/templates/auth/includes/register_verify_step.html
    - tests/test_pages/test_auth_transport.py
    - tests/test_pages/test_password_reset.py
    - tests/test_pages/test_registration.py
    - tests/test_pages/test_htmx_post_pairs.py
    - tests/test_pages/test_htmx_gates.py
    - tests/test_services/test_email_service.py
    - .planning/STATE.md
    - .planning/PROJECT.md
decisions:
  - "Доставка — BackgroundTasks, не Celery (решение планировщика; подтверждено сырым ASGI-тестом: последний кадр приходит при заблокированном отправителе)"
  - "Холостая запись кода + страж учётки в подтверждении вместо ветвления по состоянию адреса"
  - "Нейтральные тексты CODE_ALREADY_SENT_TEXT / RESEND_DONE_TEXT общие для обоих путей"
metrics:
  duration: "~55 мин"
  completed: 2026-11-24
status: complete
actuals:
  tokens: 60000
  tasks: 3
  commits: 5
plan_head_before: 9f171bcf192714a4891fee093fe94d76c903c768
plan_head_after: cea5d0886fcc0c646d80cf1a16807542dccc3fc0
---

# Quick 261124-ei9: шаги отправки кода не различают адреса — Summary

Оба шага отправки кода, оба шага повтора и оба шага подтверждения страничной авторизации (регистрация и восстановление пароля) отвечают одинаково для занятого/свободного и известного/неизвестного адреса по всем трём признакам (статус+текст+экран, минута между кодами, время ответа); письма уходят `BackgroundTasks` после ответа, а точный код холостой записи подтверждение не принимает.

## Что сделано

- **Задача 1 (восстановление).** `forgot_password_send_code`, `_resend_code`, `_verify`: учётка спрашивается всегда первой; запись `password_reset` заводится для обоих исходов (для неизвестного — холостая); письмо сброса уходит только известному адресу, фоновой задачей; подтверждение принимает код только при совпадении И существующей учётке. Нейтральная строка экрана кода и нейтральные тексты минуты/нового письма.
- **Задача 2 (регистрация).** Та же форма у `register_send_code`, `_resend_code`, `_verify`. Занятому адресу — новое письмо `send_registration_attempt_email` («Попытка регистрации в Broadcaster», без кода и ссылок), свободному — письмо с кодом. Цена принята и записана в докстринг: при гонке «адрес заняли между отправкой и подтверждением» человек видит неверный код вместо экрана «адрес занят».
- **Задача 3.** `graphify update .` (код 0); todo перенесён в `completed/` с блоком СТАТУС; STATE.md §Pending Todos — «Три открытых»; PROJECT.md — пункт отмечен `[x]`.

Помощники модуля `app/pages/auth.py`: `_address_has_account`, `_code_cooldown_active`, `_deliver_email`; константы `CODE_ALREADY_SENT_TEXT`, `RESEND_DONE_TEXT`; блок-комментарий «ШАГИ ОТПРАВКИ КОДА НЕ РАЗЛИЧАЮТ АДРЕСА» у констант кода. Вызовов `secrets.` по-прежнему 4 (`test_reset_code_source.py` зелёный).

## Коммиты

| Хеш | Тема |
| --- | --- |
| `cd480a0d` | test(261124-ei9): add failing parity rules for the recovery send-code path |
| `1f3bf689` | fix(261124-ei9): equalize the recovery send-code path for known and unknown addresses |
| `8b6368b2` | test(261124-ei9): add failing parity rules for the registration send-code path |
| `8dce31d1` | fix(261124-ei9): equalize the registration send-code path for taken and free addresses |
| `cea5d088` | docs(261124-ei9): close todo send-code-status-reveals-account |

## RED-записи (TDD)

**Задача 1.** Команда: `uv run pytest tests/test_pages/test_send_code_parity.py tests/test_pages/test_auth_transport.py tests/test_pages/test_password_reset.py -q --junitxml=.gsd/tdd-evidence/261124-ei9/red-t1.xml`; 54 теста, 8 упали, `RED_EVIDENCE_OK` (`target_test_failed`). Цель `test_recovery_email_step_answers_known_and_unknown_addresses_alike`.
`semanticAssessment`: цель выполнена и упала на утверждении тела ответа (на экране кода нет нейтральной строки), а не на сборке или фикстуре; рядом упали оракул статуса (422 неизвестному), письмо неизвестному, ожидание SMTP в пути ответа («ответ ждал письма»), страж подтверждения, повтор.

**Задача 2.** Команда: `uv run pytest tests/test_pages/test_send_code_parity.py tests/test_pages/test_auth_transport.py tests/test_pages/test_registration.py tests/test_services/test_email_service.py -q --junitxml=.gsd/tdd-evidence/261124-ei9/red-t2.xml`; 64 теста, 13 упали (6 FAILED + 7 ERROR), `RED_EVIDENCE_OK` (`target_test_failed`). Цель `test_registration_email_step_answers_taken_and_free_addresses_alike`.
`semanticAssessment`: цель не берёт фикстуру `mail` и упала на утверждении статуса занятого адреса (422 вместо 200); ошибки остальных правил — на подмене ещё не существующего `send_registration_attempt_email` — целью улики не служат. Импорт `send_registration_attempt_email` в тесте письма перенесён внутрь функции, чтобы отсутствие имени не роняло сбор всего модуля.

RED-записи лежат в `.gsd/tdd-evidence/261124-ei9/` (в `.gitignore`, вместе с worktree не сохраняются; эта секция — долговечная запись).

## Переписанные правила (поимённо)

- `tests/test_pages/test_auth_transport.py::test_an_unknown_email_keeps_the_address_and_answers_422_on_both_transports` -> `test_an_unknown_email_lands_on_the_code_screen_like_a_known_one_on_both_transports`
- `tests/test_pages/test_auth_transport.py::test_a_taken_email_keeps_the_address_and_answers_422_on_both_transports` -> `test_a_taken_email_lands_on_the_code_screen_like_a_free_one_on_both_transports`
- `tests/test_pages/test_password_reset.py::test_send_code_unknown_email` (теперь 200 и поле `name="code"`)
- `tests/test_pages/test_registration.py::test_send_code_rejects_existing_email` -> `test_send_code_for_an_existing_email_looks_like_a_free_one`

Каждое утверждает НОВОЕ поведение (200, экран кода, прежнего текста отказа нет); 422 ради зелени не возвращался.

Сопутствующие правки правил под новый контракт: константы `NEUTRAL_ALREADY_SENT`/`NEUTRAL_RESEND_DONE` в `test_auth_transport.py` (прежние `CODE_ALREADY_SENT`/`RESEND_DONE` удалены, `TAKEN_EMAIL_ERROR` оставлен); посевы и метки случаев реестра пар (`test_htmx_post_pairs.py`: +2 случая «адрес неизвестен» и «адрес занят», `POST_PAIR_CASES_DECLARED` 79 -> 81, посев верного кода восстановления заводит пользователя); комментарии реестра `test_htmx_gates.py`.

## Результаты прогонов

Команда каждого прогона — в скобках.

- Задача 1, поимённый verify (8 файлов): **284 passed** (`uv run pytest tests/test_pages/test_send_code_parity.py tests/test_pages/test_password_reset.py tests/test_pages/test_auth_transport.py tests/test_pages/test_reset_code_source.py tests/test_pages/test_htmx_post_pairs.py tests/test_pages/test_impersonation.py tests/test_pages/test_htmx_gates.py tests/test_pages/test_prose_names_live_symbols.py -q`) + все grep-гейты задачи 1 (`email не найден`=0, прямых ожиданий отправителя сброса=0, `BackgroundTasks`>=1, старая строка экрана=0).
- Задача 2, поимённый verify (11 файлов): **260 passed** (`uv run pytest tests/test_pages/test_send_code_parity.py tests/test_pages/test_registration.py tests/test_pages/test_password_reset.py tests/test_pages/test_auth_transport.py tests/test_pages/test_reset_code_source.py tests/test_pages/test_htmx_post_pairs.py tests/test_pages/test_trial.py tests/test_pages/test_access_lifecycle.py tests/test_pages/test_htmx_gates.py tests/test_pages/test_prose_names_live_symbols.py tests/test_services/test_email_service.py -q -x`) + все grep-гейты задачи 2 (прямых ожиданий трёх отправителей=0, `Этот email уже зарегистрирован`=1, старые тексты минуты/нового кода=0, старая строка экрана=0, `def send_registration_attempt_email`=1).
- Задача 3, поимённые сквозные гейты: **119 passed** (`uv run pytest tests/test_pages/test_htmx_post_pairs.py tests/test_pages/test_schedule_invariants.py tests/test_pages/test_send_code_parity.py -q`).
- Задача 3, каталожный прогон: **3985 passed, 2 skipped** за 33:46 (`timeout 3600 uv run pytest tests/test_pages/ tests/test_templates/ tests/test_routes/ tests/test_services/ tests/test_planning/ -q`), до правок записей. Каталоги: `tests/test_pages/`, `tests/test_templates/`, `tests/test_routes/`, `tests/test_services/`, `tests/test_planning/`.
- Повтор после правок записей: **337 passed, 2 skipped** (`uv run pytest tests/test_planning/ tests/test_pages/test_htmx_post_pairs.py tests/test_pages/test_schedule_invariants.py tests/test_pages/test_send_code_parity.py -q`) + все grep-гейты задачи 3.
- `graphify update .`: код 0 (33099 узлов, 55096 рёбер); `graphify-out/` в `.gitignore`.
- Полную суиту `just test` (~46 мин) не гонял — её запускает оркестратор после слияния.
- `git diff --name-only 9f171bcf..HEAD` содержит только пути из `files_modified` (плюс перемещение todo); `pyproject.toml` и `uv.lock` не тронуты.

## Deviations from Plan

None - plan executed as written, с двумя уточнениями без изменения смысла:

1. **[Rule 3 - блокирующее] Правила, сеявшие код без пользователя для проверки «верного кода» восстановления** (`test_a_right_recovery_code_opens_the_new_password_screen`, посев `_arrange_forgot_verify_right_code`) покраснели от стража учётки (QD-7) — они проверяли принятие кода для адреса без учётки. Переписаны: пользователи заводятся. Это прямое следствие QD-7, не регрессия.
2. **[Rule 3] Импорт `send_registration_attempt_email` в тесте письма вынесен внутрь тела теста** на RED-этапе, чтобы отсутствие имени не обрушило сбор модуля (иначе `build_failure`/`INVALID_RED` для всего прогона).

## Auth gates

Нет.

## Known Stubs

Нет. Холостая запись кода — намеренный механизм (не заглушка), задокументирована в блоке у констант кода.

## Threat Flags

Новой поверхности сверх `<threat_model>` плана нет: письмо о попытке регистрации уходит на уже заданный в запросе адрес (ограничено той же минутой на адрес, T-QUICK-EI9-09), кода и токенов в нём нет.

## Self-Check: PASSED

- FOUND: tests/test_pages/test_send_code_parity.py, .planning/todos/completed/send-code-status-reveals-account.md, app/pages/auth.py, app/services/email_service.py
- FOUND коммиты в истории ветки: cd480a0d, 1f3bf689, 8b6368b2, 8dce31d1, cea5d088
