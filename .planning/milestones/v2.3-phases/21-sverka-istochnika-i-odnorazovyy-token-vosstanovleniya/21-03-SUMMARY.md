---
phase: 21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya
plan: 03
subsystem: auth
tags: [csrf, origin-check, login-csrf, registration, fastapi, ast-gate, pytest, tdd]

requires:
  - phase: 21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya
    provides: "plan 21-02: DECISION_OWNER_D01_F21, LIFTING_CONDITION_OWN_RESPONSE_F21, FORM_ROUTE_UNIVERSES and guard_placement_complaints"
provides:
  - "origin check as the FIRST statement of login_submit, register_send_code, register_verify, register_resend_code, register_complete (bare 403 on a foreign origin)"
  - "five OWN_RESPONSE_EXITS entries under DECISION_OWNER_D01_F21 with the shared _OWN_RESPONSE_F21_AUTH_SCREEN rationale"
  - "behaviour matrix for ORIG-01 on login and registration (tests/test_pages/test_origin_guard_auth_behaviour.py, 49 cases)"
affects: [21-04, 21-verification]

plan_head_before: 07db6200f81337979b07c42b9ba1844900ba0c22
plan_head_after: 18ce095eebe85c308fb43938d6140473b02c2c4b

actuals:
  tokens: 10500
  tasks: 2
  commits: 6

tech-stack:
  added: []
  patterns:
    - "guard-as-first-statement placement for pre-login forms: refusal before any DB read so it cannot reveal whether an account exists"
    - "RED evidence from pytest JUnit XML wrapped in a camelCase JSON record, validated with gsd check tdd-red-evidence"

key-files:
  created:
    - tests/test_pages/test_origin_guard_auth_behaviour.py
  modified:
    - app/pages/auth.py
    - app/pages/common.py
    - tests/test_pages/test_htmx_gates.py
    - tests/test_pages/test_origin_guard_on_destructive_routes.py

key-decisions:
  - "D-01 (owner): bare 403 on login and the four registration steps, own state DECISION_OWNER_D01_F21"
  - "D-03: guard is the first body statement, above select(User), _address_has_account and decode_verification_token (verified by guard_placement_complaints)"
  - "Numbers set by running the reddened rules: OWN_RESPONSE_EXITS_DECLARED 18 -> 19 -> 23, ORIGIN_GUARD_CALL_SITES_MEASURED 18 -> 19 -> 23; GATE_UNIVERSE_HANDLERS_MEASURED stays 13"

patterns-established:
  - "Foreign-origin test: explicit Sec-Fetch-Site / Origin headers, complete form, smtp_host set and all three auth senders patched"

requirements-completed: []  # ORIG-01 deliberately stays Pending until the phase verification passes (orchestrator rule); plan 21-04 closes the remaining four steps

coverage:
  - id: D1
    description: "A cross-site or foreign-Origin POST /login gets an empty 403 on both transports and issues no session cookie; own origin and a header-less client still log in, wrong password stays 422"
    requirement: ORIG-01
    verification:
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_auth_behaviour.py#test_tracer_a_cross_site_login_gets_a_bare_403_and_no_session"
        status: pass
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_auth_behaviour.py#test_a_cross_origin_login_is_refused_on_both_transports"
        status: pass
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_auth_behaviour.py#test_the_own_page_and_a_headerless_client_still_log_in"
        status: pass
    human_judgment: false
  - id: D2
    description: "A foreign-origin POST to /register/send-code, /register/verify, /register/resend-code and /register/complete gets an empty 403 and sends no mail, creates or burns no code record, creates no user and sets no cookie; send-code answers a known and a new address alike"
    requirement: ORIG-01
    verification:
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_auth_behaviour.py#test_a_cross_origin_registration_step_is_refused_and_changes_nothing"
        status: pass
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_auth_behaviour.py#test_a_cross_origin_send_code_answers_a_known_and_a_new_address_alike"
        status: pass
    human_judgment: false
  - id: D3
    description: "Own origin (with and without htmx) and a header-less client still pass every registration step (boundary D-01 not moved)"
    requirement: ORIG-01
    verification:
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_auth_behaviour.py#test_the_own_page_and_a_headerless_client_still_pass_every_registration_step"
        status: pass
    human_judgment: false
  - id: D4
    description: "Five exits declared under DECISION_OWNER_D01_F21 (18 -> 23) and call-site count 18 -> 23, set by running the reddened rules; guard is the first statement of all five bodies"
    requirement: ORIG-01
    verification:
      - kind: unit
        ref: "tests/test_pages/test_htmx_gates.py#test_every_own_response_exit_of_a_converted_handler_is_declared"
        status: pass
      - kind: unit
        ref: "tests/test_pages/test_htmx_gates.py#test_the_number_of_own_response_exits_is_declared"
        status: pass
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_on_destructive_routes.py#test_the_boundary_of_both_gate_universes_is_declared_by_number"
        status: pass
    human_judgment: false

duration: 130min
completed: 2026-11-24
status: complete
---

# Phase 21 Plan 03: Origin check on login and registration (ORIG-01, first five of nine) Summary

**Login and the four registration steps now answer a foreign origin with a bare 403 as their first body statement, before any database read, with five exits declared under the owner decision `DECISION_OWNER_D01_F21` and a 49-case behaviour matrix proving no side effect on refusal.**

## Performance

- **Duration:** about 130 min (wall time includes queueing on the shared pytest lock and the long end-of-plan gate runs)
- **Started:** 2026-11-24T20:08:00Z
- **Completed:** 2026-11-24T21:10:00Z
- **Tasks:** 2 (tracer + registration steps), TDD
- **Files modified:** 5 (1 created)

## Accomplishments

- `login_submit`, `register_send_code`, `register_verify`, `register_resend_code`, `register_complete` start with `if not is_same_origin(request): return Response(status_code=403)`, above `select(User)`, `_address_has_account` and `decode_verification_token`, so the refusal cannot reveal whether an account exists (quick 261124-ei9 is not undone).
- Five `OWN_RESPONSE_EXITS` entries in state `DECISION_OWNER_D01_F21` with the shared `_OWN_RESPONSE_F21_AUTH_SCREEN` rationale and a per-handler tail naming the abuse each guard stops; `OWN_RESPONSE_EXITS_DECLARED` 18 -> 23 and `ORIGIN_GUARD_CALL_SITES_MEASURED` 18 -> 23; `GATE_UNIVERSE_HANDLERS_MEASURED` stays 13 (the auth universe is plan 21-04's).
- Behaviour module `tests/test_pages/test_origin_guard_auth_behaviour.py` (49 cases): foreign origin refused on login (2 origins x 2 transports) and on every registration step (4 x 2 x 2) with empty body and no side effect (no mail from any of three senders, no code record, no attempt spent, no `verified_at`, no user, no cookie); send-code answers a known and a new address identically; own origin (both headers, both transports) and a header-less client still pass (6 login cases, 20 registration cases).
- Dated Phase 21 paragraph of the `is_same_origin` docstring extended with the plan 21-03 sentence (logic and `ORIGIN_CHECK_BOUNDARY` untouched).

## Task Commits

1. **Task 1 (tracer): cross-site login** - RED `4b0435db` (test), GREEN `ea0a3504` (feat), reinforcing `956e3a78` (test)
2. **Task 2: four registration steps** - RED `094a940a` (test), GREEN `b92fef2b` (feat), reinforcing `18ce095e` (test)

**Plan metadata:** committed after this file (docs: complete plan)

## TDD

### RED evidence

- **Task 1:** `uv run pytest tests/test_pages/test_origin_guard_auth_behaviour.py -q -p no:randomly --junitxml=.gsd/tdd-evidence/21-03/red-1.xml` -> `FAILED ...::test_tracer_a_cross_site_login_gets_a_bare_403_and_no_session` (1 failed). Assertion text: `межсайтовая форма входа выдала сессию: код 302 вместо 403`. `gsd check tdd-red-evidence` -> `RED_EVIDENCE_OK` (format junit, reason `target_test_failed`). Semantic assessment: the target ran and failed on the planned assertion for the planned reason (HEAD logs in on a cross-site POST).
- **Task 2:** same module, junit `red-2.xml`: 16 failed / 11 passed - exactly the 16 cross-origin step cases (codes 200, 302 and 204 instead of 403), literal `межсайтовый шаг регистрации изменил состояние`; the 11 login cases stayed green after task 1. `RED_EVIDENCE_OK` for target `test_a_cross_origin_registration_step_is_refused_and_changes_nothing[complete-cross-site-plain]`. Semantic assessment: planned assertion, planned reason.
- The evidence records are ignored files under `.gsd/tdd-evidence/21-03/` (removed with the worktree); this entry is the durable record. The record was built from the pytest JUnit XML by a helper script kept outside the repo.

### GREEN / REFACTOR

GREEN: the five guard blocks plus registry entries and numbers (task 1: one handler and number 19; task 2: four handlers and number 23). Both GREEN commits are `feat(21-03)`. No REFACTOR commit.

Task 1 GREEN also contains no test changes beyond registry/number files; task 2 GREEN commit includes one test fix (`db_session.expire_all()` moved before reading code records - a `MissingGreenlet` in my own RED test, not a code bug).

## Numbers set by running the reddened rules (verbatim)

- **19** (`ORIGIN_GUARD_CALL_SITES_MEASURED`): `ЧИСЛО МЕСТ ВЫЗОВА ГАРДА РАЗОШЛОСЬ С ДЕРЕВОМ — замерено: POST-обработчиков 38 (объявлено 38), зовут гард 19 (объявлено 18), внутри вселенных обоих гейтов 13 (объявлено 13)`.
- **19** (`OWN_RESPONSE_EXITS_DECLARED`): `НАЙДЕН ЗАМЕРОМ, НО НЕ ОБЪЯВЛЕН: app/pages/auth.py::login_submit (вид Response(status_code=403))`, then `собственных выходов переведённых обработчиков объявлено 19, а число говорит 18`.
- **23** (`ORIGIN_GUARD_CALL_SITES_MEASURED`): `ЧИСЛО МЕСТ ВЫЗОВА ГАРДА РАЗОШЛОСЬ С ДЕРЕВОМ — замерено: POST-обработчиков 38 (объявлено 38), зовут гард 23 (объявлено 19), внутри вселенных обоих гейтов 13 (объявлено 13)`.
- **23** (`OWN_RESPONSE_EXITS_DECLARED`): `собственных выходов переведённых обработчиков объявлено 23, а число говорит 19`.

## Reddened rules (match the seven expected from RESEARCH Q3 and plan 21-02)

After the first guard line exactly seven rules went red: `test_the_boundary_of_both_gate_universes_is_declared_by_number` (destructive-routes file); `test_the_origin_guard_is_called_only_inside_post_route_handlers`, `test_control_a_guard_on_a_read_route_or_in_a_middleware_is_named`, `test_every_origin_guard_site_answers_the_refusal_of_the_existing_consumers`, `test_control_a_refusal_with_a_body_is_named` (write-path-invariants; they read `ORIGIN_GUARD_CALL_SITES_MEASURED`, no edit in that file); `test_every_own_response_exit_of_a_converted_handler_is_declared` and `test_control_a_shortened_own_response_list_reddens_the_completeness_rule` (htmx-gates). Nothing else reddened.

## Negative controls (all three refused as planned; mutations not committed, tree verified clean afterwards)

1. `if True:` instead of the condition in `login_submit` -> 7 failures: the tracer and all six own-origin/header-less login cases (`test_the_own_page_and_a_headerless_client_still_log_in`).
2. `if True:` in `register_verify` -> 5 failures: all five own-origin/header-less `verify` cases of `test_the_own_page_and_a_headerless_client_still_pass_every_registration_step`.
3. Guard in `register_send_code` moved below `_address_has_account` -> the one-off placement check printed `['auth.py::register_send_code: сверка источника не первая инструкция тела (ожидалось: первая инструкция тела после докстринга)']` and exited 1.

## One-off placement check (final tree)

`guard_placement_complaints('auth.py', ..., PLACEMENT_FIRST_STATEMENT, universes={'auth.py': FORM_UNIVERSE_ALL_POST})` returned exactly four complaints, for `forgot_password_send_code`, `forgot_password_verify`, `forgot_password_resend_code` and `forgot_password_reset`; no complaint names `login_submit`, `register_*` or `stop_impersonation` (exit 0). The four recovery steps are plan 21-04's.

## Verification (all gates named by the plan, run under the shared pytest lock)

- Task 1 verifies: behaviour + destructive-routes + write-path-invariants + htmx-gates: 120 passed; auth-transport + blocked-user + cookie-flags: 68 passed.
- Task 2 verifies: behaviour + destructive-routes + form-routes + write-path + htmx-gates: 165 passed (behaviour module collects 49 tests, above the 40 floor); send-code-parity + auth-transport + registration + htmx-post-pairs: 150 passed.
- End of plan: `test_htmx_post_pairs`, `test_htmx_gates`, `test_write_path_invariants`, `test_origin_guard_on_destructive_routes`, `test_origin_guard_on_form_routes`, `test_schedule_invariants` (10-55#9), `test_send_code_parity`, `test_impersonation`, `test_impersonation_gate`, `test_auth_transport`, plus the two behaviour modules and `test_reset_token_single_use`: 419 passed. `-k degrades_without_htmx` over `tests/test_pages`: 8 passed. `test_registration`, `test_blocked_user`, `tests/test_routes`: 367 passed. All of `tests/test_templates/`: 415 passed. `tests/test_planning/` and the full suite were not run (orchestrator gate); `graphify update .` skipped by instruction.
- Declared numbers of `test_htmx_post_pairs.py` (81, 193) did not move; no new test compares a status with 302 (`grep -cE "status_code ={2} 302"` = 0); no `ignore_check_constraints` in the new file.

## Decisions Made

- Followed D-01 (bare 403, own state `DECISION_OWNER_D01_F21`; `DECISION_OWNER_D08` and `DECISION_OWNER_D01_F14` untouched) and D-03 (guard first, before any database read).
- The comment above each guard line references `ORIGIN_CHECK_BOUNDARY` and quick 261124-ei9 instead of restating them; it sits above the `if`, so the `GUARD_BLOCK` pattern of the form-route gate is unaffected.

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug in own test] Known-address case registered the user through the API**
- **Found during:** Task 2 (reinforcing rule `test_a_cross_origin_send_code_answers_a_known_and_a_new_address_alike`)
- **Issue:** with the `mail` fixture `smtp_host` is set, and `/api/auth/register` then answers 400 (it wants e-mail confirmation), so `_register` could not create the "known" account.
- **Fix:** the account is created with the ORM helper `_make_user` from `test_send_code_parity.py` (same idiom the sibling module uses); a comment names the reason.
- **Files modified:** `tests/test_pages/test_origin_guard_auth_behaviour.py`
- **Committed in:** `18ce095e`

**2. [Rule 1 - Bug in own test] Lazy attribute load after session reuse**
- **Found during:** Task 2 GREEN run (4 `verify` cases failed with `MissingGreenlet`)
- **Issue:** the code record was read before `db_session.expire_all()`, so reading `attempts` triggered a lazy load.
- **Fix:** `db_session.expire_all()` moved before the `_records` call.
- **Files modified:** `tests/test_pages/test_origin_guard_auth_behaviour.py`
- **Committed in:** `b92fef2b`

---

**Total deviations:** 2 auto-fixed (both Rule 1, defects in tests written by this plan, not in production code)
**Impact on plan:** None on scope; no file outside `files_modified` was touched.

Note (not a deviation): the plan text names the "plan commit ledger" file under `.git`; the worktree sandbox refused the compound command that writes it, so `plan_head_before` is the base SHA given in the dispatch (`07db6200...`), which equals the HEAD at the first commit.

## Issues Encountered

None beyond the two test fixes above. Wall time was dominated by waiting for the shared pytest lock and by the ~4 min end-of-plan gate run.

## Known Stubs

None.

## Threat Flags

None - no new network surface, auth path or schema change beyond the planned mitigations (T-21-12, T-21-13, T-21-14 mitigated; T-21-15 accepted, boundary pinned by the own-origin/header-less rules).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Plan 21-04 attaches the four recovery steps to `DECISION_OWNER_D01_F21` (`OWN_RESPONSE_EXITS_DECLARED` 23 -> 27), adds the `"auth.py"` key to `FORM_ROUTE_UNIVERSES` with `PLACEMENT_FIRST_STATEMENT`, moves `FORM_ROUTES_DECLARED` 3 -> 13, `ORIGIN_GUARD_CALL_SITES_MEASURED` 23 -> 27 and `GATE_UNIVERSE_HANDLERS_MEASURED` 13 -> 23, and extends this behaviour module with its six recovery rules. `_arrange_step`, `_post_step` and the `mail` fixture here are reusable templates.
- ORIG-01 stays `Pending` in REQUIREMENTS.md until phase verification passes. STATE.md and ROADMAP.md are left to the orchestrator.

---
*Phase: 21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya*
*Completed: 2026-11-24*

## Self-Check: PASSED

- Created file exists: `tests/test_pages/test_origin_guard_auth_behaviour.py`.
- Commits `4b0435db`, `ea0a3504`, `956e3a78`, `094a940a`, `b92fef2b`, `18ce095e` are ancestors of HEAD.
- TDD gate: `test(21-03)` RED commits precede the `feat(21-03)` GREEN commits for both tasks.
