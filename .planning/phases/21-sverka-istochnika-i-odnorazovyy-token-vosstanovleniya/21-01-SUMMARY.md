---
phase: 21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya
plan: 01
subsystem: auth
tags: [jwt, hmac, password-reset, htmx, tdd]

requires:
  - phase: 14-avtorizatsiya-na-htmx
    provides: forgot_password_verify / forgot_password_reset on the response layer, the CR-02 rule and its chronicle
provides:
  - password_fingerprint / password_fingerprint_matches / RESET_FINGERPRINT_CLAIM in auth_service
  - keyword-only create_verification_token(..., fingerprint=None)
  - verified reset token bound to the current password hash (single use, parallel tokens die)
  - short-password refusal returns the incoming token (window no longer extends)
affects: [21-04 origin check on the recovery handlers, 21-03, phase verification of RESET-01 / RESET-02]

estimate_note: "plan estimate 78000 tokens, confidence low (uncalibrated)"
actuals:
  tokens: 9122
  tasks: 3
  commits: 5
plan_head_before: e11b00bb1ac063fca5b8d2768c974cac059fede2
plan_head_after: 5c42be5c6471c57170f2d996ff34cca2fa2450da

tech-stack:
  added: []
  patterns:
    - "claim fingerprint = first 32 hex of HMAC-SHA256(secret_key, label + password_hash); constant-time compare over bytes"
    - "token binding without a schema change: the fingerprint moves when the bcrypt hash moves"

key-files:
  created:
    - tests/test_pages/test_reset_token_single_use.py
  modified:
    - app/services/auth_service.py
    - app/pages/auth.py
    - tests/test_pages/test_auth_transport.py
    - tests/test_pages/test_htmx_post_pairs.py
    - tests/test_services/test_auth_service.py

key-decisions:
  - "D-02: the verified recovery token carries claim pwf, an HMAC fingerprint of the password hash, never the hash or a slice of it"
  - "D-02 (QD-7): forgot_password_verify learns the account with ONE select(User.password_hash) in place of the old existence query, so both outcomes keep the same query count"
  - "D-04: the short-password refusal hands back the incoming token; the window is counted from the code confirmation"
  - "D-05: the Phase 14 rule is rewritten to two independent recoveries; its CR-02 chronicle stays verbatim and is extended"
  - "with_for_update on the user row in forgot_password_reset, pinned by an AST rule (SQLite does not render it)"

patterns-established:
  - "_recovered_token test helper: an acceptable verified token comes only from the real send-code -> verify flow"

requirements-completed: [RESET-01, RESET-02]

coverage:
  - id: D1
    description: "A verified reset token fires once: replay after a successful change shows the stale-link screen on both transports and the hash does not move"
    requirement: RESET-01
    verification:
      - kind: integration
        ref: "tests/test_pages/test_reset_token_single_use.py#test_tracer_a_used_reset_token_is_refused_and_the_password_stays"
        status: pass
      - kind: integration
        ref: "tests/test_pages/test_reset_token_single_use.py#test_a_used_reset_token_is_refused_on_the_htmx_transport_too"
        status: pass
    human_judgment: false
  - id: D2
    description: "Parallel-issued tokens of the same address and tokens issued before the rollout (no pwf) are refused and change nothing"
    requirement: RESET-01
    verification:
      - kind: integration
        ref: "tests/test_pages/test_reset_token_single_use.py#test_a_token_from_a_parallel_recovery_dies_with_the_password_change"
        status: pass
      - kind: integration
        ref: "tests/test_pages/test_reset_token_single_use.py#test_a_verified_token_without_a_fingerprint_is_refused_and_changes_nothing"
        status: pass
    human_judgment: false
  - id: D3
    description: "Fingerprint properties: HMAC on the secret, hash not readable from the payload, keyword-only parameter, malformed claim never raises"
    requirement: RESET-01
    verification:
      - kind: unit
        ref: "tests/test_services/test_auth_service.py (five fingerprint rules)"
        status: pass
    human_judgment: false
  - id: D4
    description: "Short-password refusal returns the incoming token, exp unchanged, text and 422 unchanged"
    requirement: RESET-02
    verification:
      - kind: integration
        ref: "tests/test_pages/test_reset_token_single_use.py#test_a_short_password_returns_the_same_token_and_never_extends_the_window"
        status: pass
    human_judgment: false
  - id: D5
    description: "Row lock on the user lookup of forgot_password_reset; the outcome of two truly concurrent replays on PostgreSQL is not exercised"
    requirement: RESET-01
    verification:
      - kind: unit
        ref: "tests/test_pages/test_reset_token_single_use.py#test_the_reset_reads_the_user_under_a_row_lock"
        status: pass
    human_judgment: true
    rationale: "SQLite does not render FOR UPDATE; the concurrent-replay outcome lives in the manual line of 21-VALIDATION.md (RESEARCH A3)"

duration: 62min
completed: 2026-11-24
status: complete
---

# Phase 21 Plan 01: Single-use recovery token and a fixed recovery window Summary

**The verified password-recovery token now carries an HMAC fingerprint of the current password hash (claim `pwf`), so a replay after a successful change, a parallel-issued token and a pre-rollout token all get the existing "Ссылка устарела" screen, and the short-password refusal returns the incoming token instead of minting a fresh one. No migration.**

## Performance

- **Duration:** ~62 min (wall clock, includes waits on the shared pytest lock)
- **Started:** 2026-11-24T18:44:12Z
- **Tasks:** 3 (one tracer, two auto; all `tdd="true"`)
- **Files modified:** 6 (1 created)

## Accomplishments

- RESET-01: `forgot_password_verify` issues the verified token with `fingerprint=password_fingerprint(stored_hash, settings.secret_key)`; `forgot_password_reset` locks the user row and compares the claim in constant time after the user lookup and before the length check.
- RESET-02: the short-password branch hands back the incoming `token`; two refusals in a row (bare, then htmx) leave the string and its `exp` untouched, and the same token still changes the password afterwards.
- The Phase 14 rule is rewritten to two independent recoveries (two addresses, two tokens, each issued by the real code check). The CR-02 chronicle "КОГДА CR-02 БУДУТ ЧИНИТЬ…" stays verbatim and gains a "ПОЧИНКА СОСТОЯЛАСЬ" paragraph with the verbatim failure text.
- Three rules that forged a fingerprintless token (`test_a_short_new_password_answers_422...`, the Phase 14 rule, `_arrange_forgot_reset_success`) now take their token from the real flow; `POST_PAIR_CASES_DECLARED = 81` and `PAIRED_302_ASSERTIONS_DECLARED = 193` did not move.

## Task Commits

1. **Task 1 (tracer): RESET-01 end to end** - RED `c728d290` (test), GREEN `0ae6a27b` (feat)
2. **Task 2: RESET-02 window** - RED `ad7d6004` (test), GREEN `3e4fa648` (feat)
3. **Task 3: edges and fingerprint properties** - `5c42be5c` (test; every rule was green on the product code of tasks 1-2, so no GREEN commit was needed)

**Plan metadata:** the `docs(21-01)` commit that adds this SUMMARY (hash in the orchestrator merge).

## TDD (RED / GREEN / REFACTOR)

### RED, task 1 (tracer)
- Command: `uv run pytest tests/test_pages/test_reset_token_single_use.py --junitxml=.gsd/tdd-evidence/21-01/red-1.xml`; `1 failed`.
- Failing line: `FAILED tests/test_pages/test_reset_token_single_use.py::test_tracer_a_used_reset_token_is_refused_and_the_password_stays`; JUnit message `AssertionError: повтор подтверждённого токена принят: ... assert (302 == 200)`.
- `gsd_run check tdd-red-evidence` -> **`RED_EVIDENCE_OK`** (`target_test_failed`, format `junit`).
- Semantic assessment: the target executed and failed on the planned assertion for the intended reason: on HEAD the replay of a used verified token answered 302 (accepted) instead of 200 with the stale-link text. The `_recovered_token` helper was green on HEAD (it only reads the real verify screen).

### GREEN, task 1
`feat(21-01)` `0ae6a27b`: fingerprint functions and keyword-only parameter, verify issues the fingerprinted token, reset locks the row and refuses a mismatch; the three forging rules moved to the real flow. Verify commands green (57 passed; 104 passed).

### RED, task 2
- Command: `uv run pytest tests/test_pages/test_reset_token_single_use.py --junitxml=.gsd/tdd-evidence/21-01/red-2.xml`; `1 failed, 1 passed`.
- Failing line: `FAILED ...::test_a_short_password_returns_the_same_token_and_never_extends_the_window`; message `AssertionError: короткий пароль выпустил новый токен (без htmx): скрытое поле несёт не тот токен, что прислан`.
- `gsd_run check tdd-red-evidence` -> **`RED_EVIDENCE_OK`**.
- Semantic assessment: failed on the planned assertion. The decoded refusal token showed `exp` ~25 minutes later AND no `pwf` claim: the old branch also minted a token that the new fingerprint check would itself have refused.

### GREEN, task 2
`feat(21-01)` `3e4fa648`: the branch passes the incoming `token`; docstrings carry the generation marks (D-04). 49 passed.

### Task 3 (pinning rules, no RED state)
Six negative controls by product mutation (temporary edit, `-k <rule> --tb=line`, edit reverted with `git checkout -- <file>`, `git diff --stat HEAD -- app/` empty afterwards):

| # | Mutation | Rule that reddened | Failure line |
|---|----------|--------------------|--------------|
| 1 | removed `.with_for_update()` | `test_the_reset_reads_the_user_under_a_row_lock` | `AssertionError: выборка пользователя в forgot_password_reset не берёт блокировку строки...` |
| 2 | `claim is None` -> `True` | `test_a_verified_token_without_a_fingerprint_is_refused_and_changes_nothing`; `test_a_malformed_fingerprint_claim_...[none]` | `AssertionError: токен без отпечатка принят (без htmx)`; `assert True is False` |
| 3 | fingerprint taken from a constant, not the hash | `test_a_token_from_a_parallel_recovery_dies_with_the_password_change`; `test_the_fingerprint_moves_with_a_new_salt_and_with_the_secret` | `токен параллельного восстановления пережил смену пароля`; `смена пароля (новая соль) не сдвинула отпечаток` |
| 4 | first 32 characters of the hash itself | `test_the_fingerprint_hides_the_password_hash` | `AssertionError: отпечаток — не 32 hex-знака` (the format check trips first: a bcrypt hash is not hex) |
| 5 | plain `sha256`, no key | `test_the_fingerprint_moves_with_a_new_salt_and_with_the_secret` | `AssertionError: отпечаток не зависит от секрета — вычислим без ключа` |
| 6 | `claim.encode` with no type check | `test_a_malformed_fingerprint_claim_...[none/int/list/dict]` | `AttributeError: 'NoneType' object has no attribute 'encode'` (and int, list, dict) |

### REFACTOR
None: no commit.

### TDD Gate Compliance
`test(21-01)` commits: 3; `feat(21-01)` commits: 2; each feat descends from its own RED commit. No violation.

## Phase 14 rule: verbatim failure text

On the product code of this plan, the OLD `test_a_new_password_leaves_for_the_login_by_a_full_load_with_the_notice` failed with:

```
AssertionError: новый пароль без htmx ответил 200 вместо прежнего 302
assert 200 == 302
```

Note for the next reader: it reddened on the FIRST POST, not the second, as the chronicle predicted. The old rule's input was a forged token without the fingerprint, which the fixed handler no longer accepts at all. Replaying the same real token a second time would redden it by the very point of the fix. The chronicle (kept verbatim) now carries this paragraph. The rule was repaired (two addresses, two real tokens), not weakened: it keeps exactly two `status_code == 302` comparisons (bare reset and login).

## Files Created/Modified

- `app/services/auth_service.py` - `RESET_FINGERPRINT_CLAIM`, `password_fingerprint`, `password_fingerprint_matches`, keyword-only `fingerprint` on `create_verification_token`.
- `app/pages/auth.py` - `forgot_password_verify` (one `select(User.password_hash)` query, fingerprinted token); `forgot_password_reset` (row lock, fingerprint check after the user and before the length, incoming token on the short password).
- `tests/test_pages/test_reset_token_single_use.py` - new: six RESET-01 / RESET-02 rules.
- `tests/test_pages/test_auth_transport.py` - `_recovered_token` helper, rewritten Phase 14 rule, short-password rule on the real flow.
- `tests/test_pages/test_htmx_post_pairs.py` - `_arrange_forgot_reset_success` through the real code check.
- `tests/test_services/test_auth_service.py` - five fingerprint rules.

## Decisions Made

See `key-decisions` above. Accepted cost (D-02, T-21-06): tokens issued before the rollout carry no `pwf` and are refused; the window is at most 30 minutes for people who were mid-recovery at the deploy.

## Deviations from Plan

### Auto-fixed Issues

None needing a rule. Small notes:

1. **Docstring wording kept the greps true.** The plan's acceptance greps count `hmac.compare_digest` (=1) and `with_for_update()` inside `forgot_password_reset` (=1); the docstrings describe both in words so the counts stay exact.
2. **Task 3 negative control 4** reddens `test_the_fingerprint_hides_the_password_hash` on its hex-format assertion, not on the substring loop (a bcrypt slice is not hex). The substring loop still guards a form-compatible leak; it has no separate mutation proving it alone.

**Total deviations:** 0 rule-based. **Impact:** none. Plan executed as written; no file outside `files_modified` was edited.

## Issues Encountered

- The plan expected the Phase 14 rule to redden on its second POST; it reddened on the first (see above).
- The shared pytest lock made some runs wait; no code impact.

## Gates run (end of plan, by name)

| Gate | Result |
|------|--------|
| `test_htmx_post_pairs`, `test_htmx_gates`, `test_write_path_invariants`, `test_origin_guard_on_destructive_routes`, `test_schedule_invariants`, `test_send_code_parity`, `test_impersonation`, `test_impersonation_gate`, `test_password_reset` | 296 passed |
| `tests/test_pages -k degrades_without_htmx` | 8 passed |
| `tests/test_routes tests/test_services tests/test_templates` | 1447 passed (all of `tests/test_templates/` included) |
| `tests/test_planning/`, full suite | not run (orchestrator gate, per instructions) |
| `graphify update .` | not run (orchestrator runs it on the main checkout after merge) |

## User Setup Required

None - no external service configuration required.

## Known Stubs

None.

## Threat Flags

None: no new endpoint, auth path or schema; the fingerprint tightens an existing trust boundary (T-21-01...T-21-05 mitigated, T-21-06 accepted).

## Open verification (manual)

T-21-05 / RESEARCH A3: two truly concurrent replays of one token on a live PostgreSQL were not run. The row lock is pinned by the AST rule only; the manual line stays in `21-VALIDATION.md`.

## Next Phase Readiness

- Plan 21-04 can put the origin check on `forgot_password_reset` over this code. `forgot_password_verify` and `forgot_password_reset` keep their order (dependency -> body).
- RESET-01 / RESET-02 stay `Pending` in REQUIREMENTS.md until the phase verification passes (not marked complete here, per the orchestrator).

## Self-Check: PASSED

- Created file present: `tests/test_pages/test_reset_token_single_use.py`.
- Commits present on this branch: `c728d290`, `0ae6a27b`, `ad7d6004`, `3e4fa648`, `5c42be5c` (`commits: 5` measured with `git rev-list --count e11b00bb..HEAD`).
- All task acceptance greps re-run after the last task (pwf constant 1, compare_digest 1, fingerprint issue 1, matches 1, single hash query 1, stale-link text 4, row lock 1, two `_recovered_token` calls in the Phase 14 rule, two 302 comparisons there, chronicle 1, "Фаза 21" 2, arranger 1, 193 declared, no 302 in the new module, no alembic/models change).

---
*Phase: 21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya*
*Completed: 2026-11-24*
