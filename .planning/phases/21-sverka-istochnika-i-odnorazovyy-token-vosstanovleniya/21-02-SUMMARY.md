---
phase: 21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya
plan: 02
subsystem: auth
tags: [csrf, origin-check, fastapi, schedules, ast-gate, pytest]

requires:
  - phase: 10-rychag-components-modal-html
    provides: "is_same_origin, ORIGIN_CHECK_BOUNDARY, schedules_delete as the guard pattern (WR-06 debt)"
  - phase: 11-massovyy-perevod-razdelov-pisma
    provides: "response layer and the OWN_RESPONSE_EXITS registry (D-08 precedent)"
provides:
  - "origin check in schedules_create, schedules_update, schedules_toggle (bare 403 on a foreign origin)"
  - "DECISION_OWNER_D01_F21 and LIFTING_CONDITION_OWN_RESPONSE_F21 for all twelve new own exits of the phase"
  - "third completeness gate for mutating forms (tests/test_pages/test_origin_guard_on_form_routes.py) with FORM_ROUTE_UNIVERSES registry"
  - "behaviour matrix for ORIG-02 (origin x transport x handler)"
affects: [21-03, 21-04, 21-verification]

plan_head_before: e11b00bb1ac063fca5b8d2768c974cac059fede2
plan_head_after: eabbacd8e6e68fd43ea92a7749d422f9b013806f

actuals:
  tokens: 11800
  tasks: 3
  commits: 5

tech-stack:
  added: []
  patterns:
    - "tree-reading completeness gate with a name registry in both directions, a declared number and negative controls (third universe)"
    - "guard placement rule: guard-after-rights-block vs guard-as-first-statement, proven by synthetic controls"

key-files:
  created:
    - tests/test_pages/test_origin_guard_on_form_routes.py
    - tests/test_pages/test_origin_guard_schedule_behaviour.py
  modified:
    - app/pages/schedules.py
    - app/pages/common.py
    - tests/test_pages/test_htmx_gates.py
    - tests/test_pages/test_origin_guard_on_destructive_routes.py

key-decisions:
  - "D-01 (owner): bare 403 on the three schedule forms, own state DECISION_OWNER_D01_F21, not an extension of D-08 / D-01 Phase 14"
  - "Registry of form universes (FORM_ROUTE_UNIVERSES) lives in the old destructive-routes file so the boundary union sees it without an import cycle; ownership exemptions not extended"
  - "Numbers set by running the reddened rule: OWN_RESPONSE_EXITS_DECLARED 15 -> 18, ORIGIN_GUARD_CALL_SITES_MEASURED 15 -> 18, GATE_UNIVERSE_HANDLERS_MEASURED 10 -> 13"

patterns-established:
  - "Origin check placement for schedules: statement right after the `if not user:` block, before any read (canon ORIGIN_CHECK_BOUNDARY, now machine-enforced)"

requirements-completed: []  # ORIG-02 deliberately stays Pending until the phase verification passes (orchestrator rule)

coverage:
  - id: D1
    description: "A cross-site or foreign-Origin POST to /schedules/{id}/toggle, /schedules/{id}/edit and /schedules/new gets an empty 403 on both transports and changes no row and no row count"
    requirement: ORIG-02
    verification:
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_schedule_behaviour.py#test_tracer_a_cross_site_toggle_is_refused_and_the_schedule_stays"
        status: pass
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_schedule_behaviour.py#test_a_cross_origin_schedule_change_is_refused_and_changes_nothing"
        status: pass
    human_judgment: false
  - id: D2
    description: "Own origin (with and without htmx) and a request without origin headers still toggle, edit and create schedules (boundary D-01 not moved)"
    requirement: ORIG-02
    verification:
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_schedule_behaviour.py#test_the_own_page_still_changes_schedules_on_both_transports"
        status: pass
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_schedule_behaviour.py#test_a_schedule_change_without_origin_headers_still_passes"
        status: pass
    human_judgment: false
  - id: D3
    description: "Owner-decision state DECISION_OWNER_D01_F21 and three OWN_RESPONSE_EXITS entries declared (15 -> 18), D08/D01_F14 counts unchanged"
    requirement: ORIG-02
    verification:
      - kind: unit
        ref: "tests/test_pages/test_htmx_gates.py#test_every_own_response_exit_of_a_converted_handler_is_declared"
        status: pass
      - kind: unit
        ref: "tests/test_pages/test_htmx_gates.py#test_the_number_of_own_response_exits_is_declared"
        status: pass
    human_judgment: false
  - id: D4
    description: "Third completeness gate: form universe by name and number, guard call per form, guard placement, synthetic / live-strip / empty-measure controls"
    requirement: ORIG-02
    verification:
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_on_form_routes.py#test_every_form_route_checks_the_origin"
        status: pass
      - kind: unit
        ref: "tests/test_pages/test_origin_guard_on_form_routes.py#test_the_origin_guard_stands_where_its_module_puts_it"
        status: pass
    human_judgment: false

duration: 85min
completed: 2026-11-24
status: complete
---

# Phase 21 Plan 02: Origin check on schedule forms (ORIG-02) Summary

**Create, edit and toggle of a schedule now refuse a foreign origin with a bare 403 (owner decision D-01, own state `DECISION_OWNER_D01_F21`), guarded by a third tree-reading completeness gate with a declared form universe and a placement rule.**

## Performance

- **Duration:** about 85 min (wall time includes queueing on the shared pytest lock)
- **Started:** 2026-11-24T18:40:00Z
- **Completed:** 2026-11-24T20:05:00Z
- **Tasks:** 3 (tracer, matrix, gate)
- **Files modified:** 6 (2 created)

## Accomplishments

- `schedules_create`, `schedules_update`, `schedules_toggle` call `is_same_origin` right after the `if not user:` block and before any read of the ad, account, target row or form body; the refusal is `Response(status_code=403)` with an empty body.
- One owner-decision state `DECISION_OWNER_D01_F21` plus `LIFTING_CONDITION_OWN_RESPONSE_F21` created for all twelve new own exits of the phase (three registered here, nine left for plans 21-03 and 21-04); `OWN_RESPONSE_EXITS_DECLARED` 15 -> 18; the `DECISION_OWNER_D08` (13) and `DECISION_OWNER_D01_F14` (1) entry counts did not grow.
- Third completeness gate `tests/test_pages/test_origin_guard_on_form_routes.py`: universe `FORM_ROUTES_DECLARED = 3` plus a name registry in both directions, guard call per form, and a placement rule that knows both placement forms (after the rights block for schedules, first statement for auth, registered by 21-04).
- Behaviour matrix (28 cases): cross-site and foreign-Origin refused on create, update and toggle on both transports with row and row count untouched; own origin and header-less requests still pass.
- Dated Phase 21 paragraph added to the `is_same_origin` docstring (logic and `ORIGIN_CHECK_BOUNDARY` unchanged).

## Task Commits

1. **Task 1 (tracer): cross-site toggle** - RED `5cea4c6e` (test), GREEN `44a1c5f6` (feat)
2. **Task 2: create and update + full matrix** - RED `bc979227` (test), GREEN `0d3f586f` (feat)
3. **Task 3: third completeness gate, form universe, docstring** - `eabbacd8` (test; reinforcing rules, no RED state)

**Plan metadata:** committed after this file (docs: complete plan)

## TDD

### RED evidence

- **Task 1:** `uv run pytest tests/test_pages/test_origin_guard_schedule_behaviour.py --junitxml=.gsd/tdd-evidence/21-02/red-1.xml` -> `FAILED ...::test_tracer_a_cross_site_toggle_is_refused_and_the_schedule_stays` (1 failed). Assertion text: `межсайтовый тумблер переключил расписание: код 302 вместо 403`. `gsd_run check tdd-red-evidence` -> `RED_EVIDENCE_OK` (junit format, reason `target_test_failed`). Semantic assessment: the target ran and failed on the planned assertion for the planned reason (HEAD toggles on a cross-site POST).
- **Task 2:** same module, junit `red-2.xml`: 8 failed / 20 passed — exactly the cross-origin `create` and `update` cases (4 each; codes 302 and 204 instead of 403), literal `межсайтовый запрос изменил расписание`; `toggle` cases green after task 1. `RED_EVIDENCE_OK` for target `...changes_nothing[create-cross-site-plain]`. Semantic assessment: planned assertion, planned reason.
- **Task 3:** reinforcing rules over already-correct code (plan: "закрепляющие правила без красного состояния"); teeth proven by the controls below instead of a RED state.

### GREEN / REFACTOR

GREEN: the three `if not is_same_origin(request): return Response(status_code=403)` blocks plus registry entries and numbers. No REFACTOR commit.

## Numbers set by running the reddened rule (verbatim)

- **16** (`OWN_RESPONSE_EXITS_DECLARED`): `НАЙДЕН ЗАМЕРОМ, НО НЕ ОБЪЯВЛЕН: app/pages/schedules.py::schedules_toggle (вид Response(status_code=403))`, then `собственных выходов переведённых обработчиков объявлено 16, а число говорит 15`.
- **16** (`ORIGIN_GUARD_CALL_SITES_MEASURED`): `ЧИСЛО МЕСТ ВЫЗОВА ГАРДА РАЗОШЛОСЬ С ДЕРЕВОМ — замерено: POST-обработчиков 38 (объявлено 38), зовут гард 16 (объявлено 15), внутри вселенных обоих гейтов 10 (объявлено 10)`.
- **18:** `НАЙДЕН ЗАМЕРОМ, НО НЕ ОБЪЯВЛЕН: ...::schedules_create` and `...::schedules_update`, then `объявлено 18, а число говорит 16`; guard sites `зовут гард 18 (объявлено 16)`.
- **13** (`GATE_UNIVERSE_HANDLERS_MEASURED`): `внутри вселенных обоих гейтов 13 (объявлено 10)`; the "calls the guard but outside the universes" difference is now 18 - 13 = 5 (confirmed by the measure). `PAGE_POST_HANDLERS_MEASURED` stayed 38.

## Reddened rules (matches the seven expected from RESEARCH Q3)

After the first guard line exactly seven rules went red, as predicted:
`test_the_boundary_of_both_gate_universes_is_declared_by_number` (destructive-routes file); `test_the_origin_guard_is_called_only_inside_post_route_handlers`, `test_control_a_guard_on_a_read_route_or_in_a_middleware_is_named`, `test_every_origin_guard_site_answers_the_refusal_of_the_existing_consumers`, `test_control_a_refusal_with_a_body_is_named` (write-path-invariants; they read `ORIGIN_GUARD_CALL_SITES_MEASURED`, no edit in that file); `test_every_own_response_exit_of_a_converted_handler_is_declared` and `test_control_a_shortened_own_response_list_reddens_the_completeness_rule` (htmx-gates). Nothing else reddened.

## Negative controls (all five refused as planned; mutations not committed)

1. `if True:` instead of the condition in `schedules_toggle` -> 5 failures: all four own-origin toggle cases and the header-less toggle case.
2. Guard line removed from `schedules_update` (behaviour) -> the four cross-origin `update` cases fail.
3. Guard line removed from `schedules_update` (tree rules) -> `test_every_form_route_checks_the_origin` names `schedules.py::schedules_update`, the placement rule names it too, and the boundary number reddens (`зовут гард 17 (объявлено 18)`).
4. Toggle guard moved below `await request.form()` -> only `test_the_origin_guard_stands_where_its_module_puts_it` fails, naming `schedules.py::schedules_toggle`.
5. A ghost name added to `FORM_ROUTE_HANDLERS` -> `ОБЪЯВЛЕНО, НО НЕ НАЙДЕНО в schedules.py: ['schedules_ghost']`.

## Verification (all gates named by the plan, run under the shared pytest lock)

- Task verifies: behaviour + destructive-routes + write-path-invariants + htmx-gates: 137 passed; editor/ownership/schedule-invariants/post-pairs: 252 passed; form-routes + destructive + write-path + admin-panel: 162 passed.
- End of plan: `test_htmx_post_pairs`, `test_htmx_gates`, `test_write_path_invariants`, `test_origin_guard_on_destructive_routes`, `test_origin_guard_on_form_routes`, `test_origin_guard_schedule_behaviour`, `test_schedule_invariants` (10-55#9), `test_send_code_parity`, `test_impersonation`, `test_impersonation_gate`: 324 passed. `-k degrades_without_htmx` over `tests/test_pages`: 8 passed. `test_editor_schedules`, `test_schedule_ownership`, `test_admin_panel` and all of `tests/test_templates/`: 693 passed. `tests/test_planning/` and the full suite were not run (orchestrator gate); `graphify update .` skipped by instruction.
- Declared numbers of `test_htmx_post_pairs.py` (81, 193) did not move; no new test compares a status with 302; no `ignore_check_constraints` in the new files.

## Decisions Made

- Followed D-01: bare 403, own state, D08 and D01_F14 untouched; second ownership exemption not created (the new registry lives beside `ADMIN_MODULE`).
- The comment above each guard line references `ORIGIN_CHECK_BOUNDARY` instead of restating it (idiom of plan 10-32).

## Deviations from Plan

None - plan executed exactly as written. No file outside `files_modified` was touched; the sibling-owned `test_htmx_post_pairs.py` needed no edit.

Two housekeeping notes, not deviations: (1) a first-draft chronicle line for 16 -> 18 contained a typo and a stray self-correction ("шестой и седьмой... нет") that I fixed before the GREEN commit, so it never reached history; (2) the RED evidence record was built from the pytest JUnit XML through a helper script kept outside the repo, and validated with `gsd_run check tdd-red-evidence`.

## Issues Encountered

None. Wall time was dominated by waiting for the shared pytest lock behind sibling worktrees.

## Known Stubs

None.

## Threat Flags

None - no new network surface, auth path or schema change beyond the planned `T-21-08`..`T-21-11` mitigations.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `DECISION_OWNER_D01_F21`, `LIFTING_CONDITION_OWN_RESPONSE_F21`, `_OWN_RESPONSE_F21_SCHEDULE_FORM` and the form-route gate are in place: plans 21-03 and 21-04 attach their nine auth exits to the state, add the `"auth.py"` key to `FORM_ROUTE_UNIVERSES`, and move `FORM_ROUTES_DECLARED` 3 -> 13, `ORIGIN_GUARD_CALL_SITES_MEASURED` 18 -> 23 -> 27, `GATE_UNIVERSE_HANDLERS_MEASURED` 13 -> 23, `OWN_RESPONSE_EXITS_DECLARED` 18 -> 23 -> 27.
- ORIG-02 stays `Pending` in REQUIREMENTS.md until phase verification passes. STATE.md and ROADMAP.md are left to the orchestrator.

---
*Phase: 21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya*
*Completed: 2026-11-24*

## Self-Check: PASSED
