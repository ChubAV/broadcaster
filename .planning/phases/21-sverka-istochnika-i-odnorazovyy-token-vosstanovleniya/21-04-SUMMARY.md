---
phase: 21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya
plan: 04
subsystem: auth
tags: [csrf, origin-check, password-recovery, fastapi, ast-gate, pytest, tdd]

requires:
  - phase: 21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya
    provides: "21-01 password fingerprint and row-locked reset; 21-02 DECISION_OWNER_D01_F21, FORM_ROUTE_UNIVERSES and the form-route gate; 21-03 origin check on login and registration"
provides:
  - "origin check as the FIRST statement of forgot_password_send_code, forgot_password_verify, forgot_password_resend_code, forgot_password_reset (bare 403 on a foreign origin, above the token parse and the password fingerprint)"
  - "four OWN_RESPONSE_EXITS entries under DECISION_OWNER_D01_F21 (OWN_RESPONSE_EXITS_DECLARED 23 -> 27)"
  - "authentication universe (all ten POST of app/pages/auth.py, stop_impersonation included, no exemption by name) in the form-route gate: FORM_ROUTES_DECLARED 3 -> 13, GATE_UNIVERSE_HANDLERS_MEASURED 13 -> 23, ORIGIN_GUARD_CALL_SITES_MEASURED 23 -> 27"
  - "control that an unguarded POST appended to the LIVE auth.py source is named (roadmap criterion 2)"
affects: [21-verification]

plan_head_before: 442bae3fd203f9809cd566ed666744d34f3c8256
plan_head_after: 3765bf737e3a98a35ecd4b929cb96c0d34ce36ef

actuals:
  tokens: 12600
  tasks: 3
  commits: 8

tech-stack:
  added: []
  patterns:
    - "guard-as-first-statement on all recovery steps: refusal before token parse, account lookup, code attempt or mail, so it cannot reveal whether an address has an account and cannot spend the reset token"
    - "universe registry in both directions plus a live-source control: a handler appended to the real module text must be named by the tree rule"

key-files:
  created: []
  modified:
    - app/pages/auth.py
    - app/pages/common.py
    - tests/test_pages/test_htmx_gates.py
    - tests/test_pages/test_origin_guard_on_destructive_routes.py
    - tests/test_pages/test_origin_guard_on_form_routes.py
    - tests/test_pages/test_origin_guard_auth_behaviour.py

key-decisions:
  - "D-01 (owner): bare 403 on the four recovery steps, own state DECISION_OWNER_D01_F21 (all twelve new own exits of the phase are now registered)"
  - "D-03: guard is the first body statement; the order dependency -> check is kept by the signature (forbid_when_impersonating runs before the body), proven by behaviour"
  - "D-06 / roadmap criterion 2: the authentication universe is every POST of the module, stop_impersonation included, with no exemption by name"
  - "Numbers set by running the reddened rules: OWN_RESPONSE_EXITS_DECLARED 23 -> 24 -> 27, ORIGIN_GUARD_CALL_SITES_MEASURED 23 -> 24 -> 27, GATE_UNIVERSE_HANDLERS_MEASURED 13 -> 23, FORM_ROUTES_DECLARED 3 -> 13; PAGE_POST_HANDLERS_MEASURED stays 38"

patterns-established:
  - "Recovery-step test: user created through the ORM (_make_user) because the mail fixture sets smtp_host and /api/auth/register then wants e-mail confirmation; reset token only from a real verify (_recovered_token)"

requirements-completed: []  # ORIG-01 deliberately stays Pending until the phase verification passes (orchestrator rule); requirements mark-complete was not run

coverage:
  - id: D1
    description: "A cross-site or foreign-Origin POST to /forgot-password/send-code gets an empty 403 on both transports, creates no code record and sends no mail, identically for a known and an unknown address; own origin still passes"
    requirement: ORIG-01
    verification:
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_auth_behaviour.py#test_tracer_a_cross_site_recovery_request_sends_nothing"
        status: pass
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_auth_behaviour.py#test_a_cross_origin_recovery_send_code_answers_a_known_and_an_unknown_address_alike"
        status: pass
    human_judgment: false
  - id: D2
    description: "A foreign-origin POST to /forgot-password/verify, /resend-code and /reset gets an empty 403: no attempt spent, no verified_at, no token on screen, no second code record, no mail, password hash unchanged"
    requirement: ORIG-01
    verification:
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_auth_behaviour.py#test_a_cross_origin_recovery_step_is_refused_and_changes_nothing"
        status: pass
    human_judgment: false
  - id: D3
    description: "A foreign-origin refusal does not spend the reset token: the same token changes the password from the own origin and the new password logs in"
    requirement: ORIG-01
    verification:
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_auth_behaviour.py#test_a_cross_origin_refusal_does_not_spend_the_reset_token"
        status: pass
    human_judgment: false
  - id: D4
    description: "Own origin (both headers, both transports) and a header-less client still pass all four recovery steps; under another identity the dependency answers before the origin check"
    requirement: ORIG-01
    verification:
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_auth_behaviour.py#test_the_own_page_and_a_headerless_client_still_pass_every_recovery_step"
        status: pass
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_auth_behaviour.py#test_under_another_identity_the_dependency_answers_before_the_origin_check"
        status: pass
    human_judgment: false
  - id: D5
    description: "All ten POST of app/pages/auth.py are in the form-route gate; an unguarded handler appended to the live source is named; the guard is the first statement everywhere; numbers and registries are declared"
    requirement: ORIG-01
    verification:
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_on_form_routes.py#test_control_an_unguarded_handler_appended_to_the_live_auth_module_is_named"
        status: pass
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_on_form_routes.py#test_the_origin_guard_stands_where_its_module_puts_it"
        status: pass
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_on_destructive_routes.py#test_the_boundary_of_both_gate_universes_is_declared_by_number"
        status: pass
    human_judgment: false
  - id: D6
    description: "Manual walkthrough of login and recovery in a real browser after rollout (Origin: null under a future Referrer-Policy: no-referrer, header-less clients) - owner acceptance A4"
    requirement: ORIG-01
    verification: []
    human_judgment: true
    rationale: "Real-browser header behaviour behind the production proxy cannot be asserted by the in-memory test client; threat T-21-20 is accepted and left to owner acceptance"

duration: 35min
completed: 2026-11-24
status: complete
---

# Phase 21 Plan 04: Origin check on password recovery and the authentication universe (ORIG-01, last four of nine) Summary

**The four password-recovery steps now answer a foreign origin with a bare 403 as their first body statement, above the token parse and the password fingerprint (a refusal never spends the reset token), and all ten POST handlers of `app/pages/auth.py` form a registered universe whose guard placement the tree rule enforces, proven on the live source by an appended unguarded handler.**

## Performance

- **Duration:** about 35 min (wall time includes queueing on the shared pytest lock and the long end-of-plan gate runs)
- **Started:** 2026-11-24T21:26:28Z
- **Completed:** 2026-11-24T22:05:00Z
- **Tasks:** 3 (tracer, three remaining recovery steps, authentication universe), TDD
- **Files modified:** 6 (none created)

## Accomplishments

- `forgot_password_send_code`, `forgot_password_verify`, `forgot_password_resend_code`, `forgot_password_reset` start with `if not is_same_origin(request): return Response(status_code=403)` with a comment naming the canon, D-01/D-03 and the registry state. `forbid_when_impersonating` stays in all four signatures and answers first (dependencies run before the body).
- A foreign origin changes nothing: no code record, no mail, no spent attempt, no `verified_at`, no token on screen, password hash unchanged; the answer is identical for a known and an unknown address (guard is above `_address_has_account`).
- The check on `forgot_password_reset` sits above the token parse and therefore above the 21-01 fingerprint and row lock; the same token then changes the password from the own origin.
- Four `OWN_RESPONSE_EXITS` entries under `DECISION_OWNER_D01_F21` (all twelve new exits of the phase registered); `OWN_RESPONSE_EXITS_DECLARED` 23 -> 27.
- `FORM_ROUTE_UNIVERSES["auth.py"] = FORM_UNIVERSE_ALL_POST` (ten names, `stop_impersonation` included, no exemption), `FORM_ROUTE_HANDLERS`, `FORM_ROUTE_GUARD_PLACEMENT["auth.py"] = PLACEMENT_FIRST_STATEMENT`; new control `test_control_an_unguarded_handler_appended_to_the_live_auth_module_is_named`.
- Dated generation notes (old paragraphs kept) in the `is_same_origin` docstring and in the boundary-rule docstring and chronicle; `is_same_origin` logic and `ORIGIN_CHECK_BOUNDARY` untouched.

## Task Commits

1. **Task 1 (tracer): cross-site recovery code request** - RED `d5918d6d` (test), GREEN `5aff1534` (feat), reinforcing `c9f4c0a8` (test)
2. **Task 2: verify, resend-code, reset** - RED `18849ebb` (test), GREEN `703ca7df` (feat), reinforcing `b165a1c9` (test)
3. **Task 3: authentication universe in the form-route gate** - `23d4e59c` (test; registry, numbers, live-source control, boundary notes), `3765bf73` (docs; `is_same_origin` docstring)

**Plan metadata:** committed after this file (docs: complete plan)

## TDD

### RED evidence

- **Task 1:** `uv run pytest tests/test_pages/test_origin_guard_auth_behaviour.py -q -p no:randomly --junitxml=.gsd/tdd-evidence/21-04/red-1.xml` -> `FAILED ...::test_tracer_a_cross_site_recovery_request_sends_nothing` (1 failed, 49 passed). Assertion text: `межсайтовый запрос кода восстановления отправил письмо: код 200 вместо 403`. `gsd check tdd-red-evidence` -> `RED_EVIDENCE_OK` (format junit, reason `target_test_failed`). Semantic assessment: the target ran and failed on the planned assertion for the planned reason (HEAD answers 200 and sends the mail on a cross-site POST).
- **Task 2:** same module, junit `red-2.xml`: 12 failed / 54 passed, exactly the 12 cases of `test_a_cross_origin_recovery_step_is_refused_and_changes_nothing` (verify/resend-code answered 200, reset answered 302 plain and 204 htmx instead of 403), literal `межсайтовый шаг восстановления изменил состояние`. `RED_EVIDENCE_OK` for target `...changes_nothing[reset-cross-site-plain]`. Semantic assessment: planned assertion, planned reason (user and code are seeded, forms are complete, so the framework did not refuse earlier).
- **Task 3:** the form-route and boundary rules reddened on registering the module (`FORM_ROUTE_UNIVERSES["auth.py"]`) and their complaints set the numbers; this is a recount of declarations over already-correct code, committed as `test(21-04)` (the plan allows this: only numbers move). Teeth are proven by the three mutation controls below instead of a separate RED test.
- The evidence records are ignored files under `.gsd/tdd-evidence/21-04/` (removed with the worktree); this entry is the durable record. The record was built from the pytest JUnit XML by a helper script kept outside the repo.

### GREEN / REFACTOR

GREEN: the four guard blocks plus registry entries and numbers (task 1: one handler, number 24; task 2: three handlers, number 27). Both GREEN commits are `feat(21-04)`. No REFACTOR commit.

## Numbers set by running the reddened rules (verbatim)

- **24** (`ORIGIN_GUARD_CALL_SITES_MEASURED`): `ЧИСЛО МЕСТ ВЫЗОВА ГАРДА РАЗОШЛОСЬ С ДЕРЕВОМ — замерено: POST-обработчиков 38 (объявлено 38), зовут гард 24 (объявлено 23), внутри вселенных обоих гейтов 13 (объявлено 13)`.
- **24** (`OWN_RESPONSE_EXITS_DECLARED`): `НАЙДЕН ЗАМЕРОМ, НО НЕ ОБЪЯВЛЕН: app/pages/auth.py::forgot_password_send_code (вид Response(status_code=403))`, then `собственных выходов переведённых обработчиков объявлено 24, а число говорит 23`.
- **27** (`ORIGIN_GUARD_CALL_SITES_MEASURED`): `ЧИСЛО МЕСТ ВЫЗОВА ГАРДА РАЗОШЛОСЬ С ДЕРЕВОМ — замерено: POST-обработчиков 38 (объявлено 38), зовут гард 27 (объявлено 24), внутри вселенных обоих гейтов 13 (объявлено 13)`.
- **27** (`OWN_RESPONSE_EXITS_DECLARED`): `НАЙДЕН ЗАМЕРОМ, НО НЕ ОБЪЯВЛЕН:` for `forgot_password_resend_code`, `forgot_password_reset`, `forgot_password_verify`, then `собственных выходов переведённых обработчиков объявлено 27, а число говорит 24`.
- **23** (`GATE_UNIVERSE_HANDLERS_MEASURED`): `ЧИСЛО МАРШРУТОВ ВНУТРИ ВСЕЛЕННЫХ ОБОИХ ГЕЙТОВ РАЗОШЛОСЬ С ДЕРЕВОМ — замерено: POST-обработчиков 38 (объявлено 38), зовут гард 27 (объявлено 27), внутри вселенных обоих гейтов 23 (объявлено 13)`.
- **13** (`FORM_ROUTES_DECLARED`): `ЧИСЛО ИЗМЕНЯЮЩИХ ФОРМ РАЗОШЛОСЬ С ДЕРЕВОМ: найдено 13, объявлено 3`, together with `НАЙДЕНО, НО НЕ ОБЪЯВЛЕНО в auth.py` (the ten names) and `КЛЮЧИ ТРЁХ РЕЕСТРОВ РАЗОШЛИСЬ: вселенные ['auth.py', 'schedules.py'], имена ['schedules.py'], размещение ['schedules.py']`; `test_control_stripping_the_guard_from_a_live_module_names_its_whole_universe` raised `KeyError: 'auth.py'` until the name registry knew the module.
- `PAGE_POST_HANDLERS_MEASURED` stayed 38.

## Reddened rules

After the first recovery guard line exactly the seven rules named in the plan went red (RESEARCH Q3): `test_the_boundary_of_both_gate_universes_is_declared_by_number`; `test_the_origin_guard_is_called_only_inside_post_route_handlers`, `test_control_a_guard_on_a_read_route_or_in_a_middleware_is_named`, `test_every_origin_guard_site_answers_the_refusal_of_the_existing_consumers`, `test_control_a_refusal_with_a_body_is_named` (write-path-invariants, no edit in that file); `test_every_own_response_exit_of_a_converted_handler_is_declared`, `test_control_a_shortened_own_response_list_reddens_the_completeness_rule` (htmx-gates). The same seven again after the three-handler GREEN step. On registering the module in task 3 exactly three went red, as planned: the form-route universe rule, the live-strip control (KeyError) and the boundary rule.

## Negative controls (all six refused as planned; mutations not committed, tree verified clean afterwards)

1. Task 1: guard moved below the account question and the code-record write (a refusal after the record is written, for a known address only) -> 5 failures: the tracer and all four cases of `test_a_cross_origin_recovery_send_code_answers_a_known_and_an_unknown_address_alike` (code record exists for the known address, answers differ).
2. Task 2: `if True:` instead of the condition in `forgot_password_verify` -> 15 failures: all five own-origin/header-less `verify` cases, the reset own-origin cases and `test_a_cross_origin_refusal_does_not_spend_the_reset_token` and the four foreign-origin `reset` cases (all of these arrange the token through a real `verify`, which the mutation refuses).
3. Task 2: guard in `forgot_password_reset` moved below the fingerprint check -> the whole behaviour module stays GREEN (88 passed, the token is still not spent), and the one-off placement check printed `['auth.py::forgot_password_reset: сверка источника не первая инструкция тела (ожидалось: первая инструкция тела после докстринга)']` and exited 1. Recorded as planned: only the tree reading catches this move; since task 3 it is a permanent rule.
4. Task 3: guard in `forgot_password_reset` moved below the token parse -> `test_the_origin_guard_stands_where_its_module_puts_it` names `auth.py::forgot_password_reset`.
5. Task 3: guard of `stop_impersonation` disabled (`if False:`) -> `test_every_form_route_checks_the_origin` names `auth.py::stop_impersonation` (before this plan that removal reddened nothing but a number).
6. Task 3: `"auth.py"` removed from `FORM_ROUTE_GUARD_PLACEMENT` -> `КЛЮЧИ ТРЁХ РЕЕСТРОВ РАЗОШЛИСЬ: вселенные ['auth.py', 'schedules.py'], имена ['auth.py', 'schedules.py'], размещение ['schedules.py']`.

## Measure: who calls the guard (final tree, `ast` over `app/pages/`)

POST handlers of the page layer: 38. Call the guard: 27. Inside the gate universes: 23 (`covered - guarded` is empty). Call the guard but sit outside every universe (4): `account_groups.py::account_phone_save`, `ads.py::ads_images_upload`, `billing.py::subscribe_to_plan`, `history.py::history_retry`. `stop_impersonation` left this list: it is now in the authentication universe.

Without the guard (11, classes not named by the owner for this phase): `account_groups.py::account_groups_toggle`, `accounts.py::accounts_connect_max_start`, `accounts.py::accounts_connect_tg_user_qr_status`, `accounts.py::accounts_connect_tg_user_refresh_qr`, `accounts.py::accounts_connect_tg_user_start_qr`, `accounts.py::accounts_connect_tg_user_verify_2fa`, `accounts.py::accounts_retry_sync`, `accounts.py::accounts_sync_groups`, `ads.py::ads_create`, `ads.py::ads_update`, `profile.py::profile_post`.

## Verification (every gate the plan names, run under the shared pytest lock)

- Task 1 verifies: behaviour + destructive-routes + write-path-invariants + htmx-gates: 159 passed; send-code-parity + password-reset + impersonation-gate: 37 passed.
- Task 2 verifies: the same four modules: 175 passed; auth-transport + reset-token-single-use + password-reset + send-code-parity + impersonation + htmx-post-pairs: 203 passed; the placement one-off over the final `auth.py`: `[]`, exit 0.
- Task 3 verify: form-routes + destructive-routes + write-path-invariants + admin-panel + htmx-gates: 247 passed.
- End of plan: `test_htmx_post_pairs`, `test_htmx_gates`, `test_write_path_invariants`, `test_origin_guard_on_destructive_routes`, `test_origin_guard_on_form_routes`, `test_schedule_invariants` (10-55#9), `test_send_code_parity`, `test_impersonation`, `test_impersonation_gate`, `test_auth_transport`, `test_password_reset`: 344 passed. `-k degrades_without_htmx` over `tests/test_pages`: 8 passed. `test_origin_guard_auth_behaviour`, `test_origin_guard_schedule_behaviour`, `test_reset_token_single_use`, `test_admin_panel` and all of `tests/test_routes`: 593 passed. All of `tests/test_templates/`: 415 passed.
- `tests/test_planning/` and the full suite were not run (orchestrator gate); `graphify update .` skipped by instruction.
- Declared numbers of `test_htmx_post_pairs.py` (81, 193) did not move; no new test compares a status with 302 (`grep -cE "status_code ={2} 302"` = 0); no `ignore_check_constraints` in any touched file; new tests POST to literal addresses.

## Decisions Made

- Followed D-01 (bare 403, own state `DECISION_OWNER_D01_F21`), D-03 (guard first, dependency before it by signature) and D-06 (all ten POST, no exemption by name, `stop_impersonation` inside).
- The comment above each guard line references `ORIGIN_CHECK_BOUNDARY` and quick 261124-ei9 instead of restating them; it sits above the `if`, so the `GUARD_BLOCK` pattern of the form-route gate is unaffected.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug in own text] Chronicle line miscounted the guard sites of `auth.py`**
- **Found during:** Task 2 (writing the 24 -> 27 chronicle entry)
- **Issue:** the 23 -> 24 chronicle entry committed in task 1 (`5aff1534`) said "ШЕСТЬ" guard calls in `auth.py`; counted from the tree they are seven after task 1 and ten after task 2 (one per POST handler). The existing 21-03 line says "ПЯТЬ" for the state after registration, where the tree has six (login, four registration steps, `stop_impersonation`).
- **Fix:** task 2 corrected my 24 entry to СЕМЬ and wrote the 24 -> 27 entry with ДЕСЯТЬ, naming the 21-03 miscount; the 21-03 line itself was left untouched (history is not rewritten, and the number it supports, 23, is right).
- **Files modified:** `tests/test_pages/test_origin_guard_on_destructive_routes.py`
- **Committed in:** `703ca7df` (the wrong word lived in `5aff1534`)

**2. [Plan text vs tree] Task 3 is a recount over correct code, not a RED/GREEN pair**
- **Found during:** Task 3
- **Issue:** the plan allows either shape "по факту покраснения". Registering the module reddened only declarations (numbers, registries), with the guards already in place.
- **Fix:** one `test(21-04)` commit with the complaints quoted in the chronicles, plus a `docs(21-04)` commit for the `common.py` docstring; teeth are shown by controls 4-6.
- **Committed in:** `23d4e59c`, `3765bf73`

---

**Total deviations:** 2 (one Rule 1 correction of my own draft, one structural note); no change outside `files_modified`.
**Impact on plan:** none on scope or behaviour.

Note (not a deviation): `_arrange_recovery_step` creates the user through `_make_user` (ORM) instead of the API, because the `mail` fixture sets `smtp_host` and the API then asks for e-mail confirmation (same finding as in plan 21-03).

## Issues Encountered

None beyond the miscount above. Wall time was dominated by waiting for the shared pytest lock and by the ~3.5 min end-of-plan gate run.

## Known Stubs

None.

## Threat Flags

None - no new network surface, auth path or schema change beyond the planned mitigations (T-21-16, T-21-17, T-21-18, T-21-19 mitigated; T-21-20 accepted, boundary pinned by the own-origin/header-less rules; ready for owner acceptance A4).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- All nine mutating authentication steps (login, four registration steps, four recovery steps) plus the return from impersonation carry the origin check as their first statement and are held by the tree rule; the phase has no further plan.
- ORIG-01 (and ORIG-02, RESET-01, RESET-02) stay `Pending` in REQUIREMENTS.md until phase verification passes. STATE.md and ROADMAP.md are left to the orchestrator.
- Owner acceptance A4 (real-browser walkthrough of login and recovery after rollout) is not covered by automation.

---
*Phase: 21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya*
*Completed: 2026-11-24*

## Self-Check: PASSED

- Modified files exist: `app/pages/auth.py`, `app/pages/common.py`, `tests/test_pages/test_origin_guard_auth_behaviour.py`, `tests/test_pages/test_origin_guard_on_form_routes.py` (and the two other test files).
- The eight commits `d5918d6d`, `5aff1534`, `c9f4c0a8`, `18849ebb`, `703ca7df`, `b165a1c9`, `23d4e59c`, `3765bf73` are on this branch between `plan_head_before` and `plan_head_after` (`git rev-list --count` = 8).
- TDD gate: `test(21-04)` RED commits (`d5918d6d`, `18849ebb`) precede the `feat(21-04)` GREEN commits (`5aff1534`, `703ca7df`) for both tasks.
- Acceptance greps: `is_same_origin(request)` in `app/pages/auth.py` = 10; `Depends(forbid_when_impersonating)` = 4; `План 21-04` in `app/pages/common.py` = 1; `ОСТАЛЬНЫЕ ДВАДЦАТЬ ТРИ` = 1.
