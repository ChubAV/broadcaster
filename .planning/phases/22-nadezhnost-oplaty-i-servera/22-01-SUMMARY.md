---
phase: 22-nadezhnost-oplaty-i-servera
plan: 01
subsystem: payments
tags: [yookassa, decimal, structlog, fastapi, pytest, tdd]

requires:
  - phase: 05-billing
    provides: "create_payment subscription order (sweep, reserve, SDK), webhook D-29, ban on startup price validation (05-28, 05-34)"
provides:
  - "MIN_PLAUSIBLE_PRICE = Decimal(\"100.00\") code constant (D-02)"
  - "subscription_price_is_plausible(price) with strict ASCII form _PRICE_FORMAT"
  - "ImplausiblePriceError (own type, not a PaymentCreationError) raised first in the subscription branch of create_payment"
  - "journal event subscription_price_implausible (user_id, price, floor)"
  - "POST /billing/subscribe maps the refusal to the existing PAYMENT_DISABLED code"
affects: [22-02 (builds on the same create_payment), phase-23 prohibitions]

actuals:
  tokens: 6068
  tasks: 3
  commits: 5
plan_head_before: 64841b9286c9c90c597331df68a7e340182bcd40
plan_head_after: 2906487a

tech-stack:
  added: []
  patterns:
    - "Price refusal is a service-level first statement of the subscription branch, before sweep, reserve and SDK"
    - "Tree-based (ast) rules for what a module must not reference, reachability from handle_webhook by names"
    - "Journal asserted by patching the module logger, never caplog"

key-files:
  created:
    - tests/test_pages/test_billing_price_floor.py
    - tests/test_services/test_price_floor_is_code_constant.py
  modified:
    - app/services/payment_service.py
    - app/pages/billing.py
    - tests/test_config.py
    - tests/test_services/test_payment_service.py

key-decisions:
  - "Refusal uses the existing PAYMENT_DISABLED code; registry, reason-code set and notices surface untouched"
  - "Check lives in the service (create_payment), not the handler, so any future caller gets it"
  - "Threshold is a code constant; no Settings field, no history-derived value (D-02 owner rejected both)"
  - "Strict ASCII regex [0-9]+(\\.[0-9]{1,2})? before Decimal; is_finite() kept as defence in depth"

patterns-established:
  - "ImplausiblePriceError mirrors PendingIntentCapError: own type, fixed message, nothing on screen but a registry code"

requirements-completed: [PAY-04]

coverage:
  - id: D1
    description: "Price 0.05 at POST /billing/subscribe is refused with PAYMENT_DISABLED before the SDK and before a reserve; journal carries subscription_price_implausible with price and floor"
    requirement: PAY-04
    verification:
      - kind: integration
        ref: "tests/test_pages/test_billing_price_floor.py#test_tracer_an_implausible_price_takes_no_money"
        status: pass
    human_judgment: false
  - id: D2
    description: "Every implausible price (below 100.00, zero, negative, NaN, Infinity, unreadable, empty) and every strange spelling (spaces, foreign digits, exponent, underscore, sign, 100.000, comma) is refused; 100.00, 100, 100.5, 3000.00 pass"
    requirement: PAY-04
    verification:
      - kind: integration
        ref: "tests/test_pages/test_billing_price_floor.py#test_every_implausible_price_is_refused_before_the_sdk"
        status: pass
      - kind: integration
        ref: "tests/test_pages/test_billing_price_floor.py#test_a_strange_spelling_of_a_price_is_refused_too"
        status: pass
      - kind: integration
        ref: "tests/test_pages/test_billing_price_floor.py#test_the_floor_and_a_real_price_still_take_money"
        status: pass
    human_judgment: false
  - id: D3
    description: "A refusal leaves a stale 30h intent of the same person pending (check precedes the sweep) and is its own error type with the admin wording on the page"
    requirement: PAY-04
    verification:
      - kind: integration
        ref: "tests/test_pages/test_billing_price_floor.py#test_the_refusal_leaves_a_stale_intent_of_the_person_untouched"
        status: pass
      - kind: integration
        ref: "tests/test_pages/test_billing_price_floor.py#test_the_refusal_is_its_own_type_and_names_the_admin"
        status: pass
    human_judgment: false
  - id: D4
    description: "Floor is a code constant citing D-02, not a setting; config keeps a single price number; webhook never consults the floor; the check lives only in create_payment"
    requirement: PAY-04
    verification:
      - kind: unit
        ref: "tests/test_services/test_price_floor_is_code_constant.py"
        status: pass
    human_judgment: false
  - id: D5
    description: "Webhook for a 0.05 subscription payment still credits the month; the app starts and /health answers 200 with any price"
    requirement: PAY-04
    verification:
      - kind: unit
        ref: "tests/test_services/test_payment_service.py#test_a_webhook_for_an_implausible_amount_still_credits_the_month"
        status: pass
      - kind: integration
        ref: "tests/test_config.py#test_the_app_starts_with_an_implausible_price"
        status: pass
    human_judgment: false

duration: 27min
completed: 2026-11-25
status: complete
---

# Phase 22 Plan 01: Implausible subscription price refused before money moves Summary

**`create_payment` refuses a subscription price below the code constant 100.00 (or unreadable, non-finite, or not plain ASCII) as its first statement, logs `subscription_price_implausible`, and the billing page shows the existing PAYMENT_DISABLED words; webhook, startup and config are untouched.**

## Performance

- **Duration:** 27 min
- **Started:** 2026-11-25T08:15:00Z
- **Completed:** 2026-11-25T08:42:12Z
- **Tasks:** 3 (tracer, strict parsing and boundary, pins)
- **Files modified:** 6 (2 product, 4 tests; 2 of them new)

## Accomplishments

- A typo such as `SUBSCRIPTION_PRICE=0.05` no longer sells a month for five kopecks: POST `/billing/subscribe` redirects to `/billing?notice=payment_disabled`, the SDK is never called, no `payments` row appears, and the journal has exactly one `error` record with `user_id`, `price="0.05"`, `floor="100.00"`.
- The check is the first statement of the subscription branch, so a refusal neither sweeps (and so does not commit over) other intents, nor takes the `uq_payments_open_subscription_intent` slot, nor leaves a payment at YooKassa without a row.
- The price is accepted only as ASCII `[0-9]+(\.[0-9]{1,2})?`, then compared as `Decimal` (no float, no rounding), strictly: `"99.99"` is refused, `"100.00"`, `"100"`, `"100.5"`, `"3000.00"` pass.
- The phase 5 prohibitions are pinned: no startup validation (`Settings` builds and `/health` answers 200 for `0.05`, `abc`, `-5`), the webhook credits a month for any amount (D-29), the floor is not a setting (D-02).

## Task Commits

1. **Task 1: tracer, price 0.05 refused end to end**
   - RED `ac733529` test(22-01)
   - GREEN `4c383c56` feat(22-01)
2. **Task 2: strict ASCII form and threshold boundary**
   - RED `94b5a520` test(22-01)
   - GREEN `a7054f81` feat(22-01)
3. **Task 3: pins for D-02 and the phase 5 prohibitions** - `2906487a` test(22-01) (all seven rules green at first run, so no RED and no feat; negative controls below)

**Plan metadata:** committed with this SUMMARY (docs: complete plan). STATE.md and ROADMAP.md are left to the orchestrator.

## TDD Gate Compliance

RED then GREEN present for tasks 1 and 2 (`test(22-01)` precedes `feat(22-01)` in ancestry); task 3 is pin-only (`test(22-01)`). No `refactor(22-01)` commit: nothing to clean up.

**RED evidence (`gsd_run check tdd-red-evidence`, junit format, both `RED_EVIDENCE_OK`, reason `target_test_failed`):**

- Task 1: target `test_tracer_an_implausible_price_takes_no_money`; `FAILED tests/test_pages/test_billing_price_floor.py::test_tracer_an_implausible_price_takes_no_money`, `1 failed`, `AssertionError: SDK вызван при неправдоподобной цене`, `assert 1 == 0` (create_mock.call_count). Semantic assessment: the target ran and failed on the planned assertion (the SDK was called at price 0.05), not on an import, fixture or setup fault.
- Task 2: target `test_a_strange_spelling_of_a_price_is_refused_too[1e3]` (parametrized id, since the classifier refuses a bare parametrized name); 7 failed / 19 passed. Failing ids: space-padded `" 100 "`, fullwidth `１００`, Arabic-Indic `١٠٠`, `1e3`, `100_0`, `+100`, `100.000`; each with the literal «странное написание цены принято». `3000,00` was already refused by `Decimal` (green). Semantic assessment: the failures are exactly the spellings `Decimal` accepts (RESEARCH Q-G), on the planned assertion. The pinned rules (every implausible price, floor and real prices, stale intent, own type) were green in the same RED commit, as the plan expects. Evidence files are under `.gsd/tdd-evidence/22-01/` (self-ignored, removed with the worktree), so this entry is the durable record.

## Negative controls (mutation of the product, run with `-k <rule> --tb=line`, reverted and never committed)

Task 2 (four):

1. Strict `>=` changed to `>`: `test_the_floor_and_a_real_price_still_take_money[100.00]` and `[100]` failed (`assert 0 == 1`).
2. Check moved under `_expire_stale_intents`: `test_the_refusal_leaves_a_stale_intent_of_the_person_untouched` failed («уборка прошла раньше проверки цены»).
3. `is_finite()` removed: **stayed green** (see deviation 1); with the regex also removed, `test_every_implausible_price_is_refused_before_the_sdk[Infinity]` failed (SDK called) and `[NaN]` failed (comparison raises, no `location`).
4. `ImplausiblePriceError` made a subclass of `PaymentCreationError`: `test_the_refusal_is_its_own_type_and_names_the_admin` failed (`assert True is False`).

Task 3 (five):

1. Field `subscription_price_floor` added to `Settings`: `test_the_floor_is_not_a_setting` failed (`порог заведён настройкой: ['subscription_price_floor']`).
2. Validator on `subscription_price` rejecting values below 100: `test_the_app_starts_with_an_implausible_price` failed for `0.05`, `abc`, `-5` (`ValidationError`).
3. Price check inserted in `handle_webhook` on the row amount: `test_the_webhook_never_asks_the_price_floor` failed (`путь вебхука handle_webhook судит цену`) and `test_a_webhook_for_an_implausible_amount_still_credits_the_month` failed (`assert False is True`).
4. `D-02` renamed in the constant's comment: `test_the_floor_is_a_code_constant_of_one_hundred_roubles` failed («нет ссылки на решение D-02»).
5. Check name imported into `app/pages/billing.py`: `test_the_plausibility_check_lives_only_in_create_payment` failed (`app/pages/billing.py знает проверку цены`).

After the controls `git diff --stat HEAD -- app/` was empty.

## Accepted boundaries

- **`"300.00"` is not caught (D-02, accepted by the owner, threat T-22-06).** A comma shifted by one place stays above the floor; the floor changes only by a code edit.
- **YooKassa amount formats other than `"3000.00"` were not checked against the real API (RESEARCH A2).** The regex therefore also admits the short `"100"` and `"100.5"`; the suite mocks the SDK and validates no amount format.

## Files Created/Modified

- `app/services/payment_service.py` - `MIN_PLAUSIBLE_PRICE`, `_PRICE_FORMAT`, `subscription_price_is_plausible`, `ImplausiblePriceError`, first-statement check and journal event in the subscription branch, dated paragraph in the `create_payment` docstring
- `app/pages/billing.py` - import and `except ImplausiblePriceError` before `except PendingIntentCapError` mapping to `notices.PAYMENT_DISABLED`; dated docstring line
- `tests/test_pages/test_billing_price_floor.py` - new: the six PAY-04 rules through the real POST
- `tests/test_services/test_price_floor_is_code_constant.py` - new: five tree-based pins
- `tests/test_config.py` - `test_the_app_starts_with_an_implausible_price`
- `tests/test_services/test_payment_service.py` - `test_a_webhook_for_an_implausible_amount_still_credits_the_month`

## Decisions Made

- Refusal reuses `PAYMENT_DISABLED`: the sibling `PAYMENT_FAILED` would advise retrying, which is the wrong action for a typo only an admin can fix.
- The check is in the service rather than the handler (RESEARCH Q-F) so a future caller inherits it.
- The webhook, startup and config are deliberately not changed (D-29 of phase 5; `05-28-PLAN.md`, `05-34-PLAN.md`; D-02).

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug in plan expectation] Negative control 3 of task 2 (remove `is_finite()`) does not redden anything**
- **Found during:** Task 2 (negative controls)
- **Issue:** The plan expects removing `is_finite()` to redden the `"Infinity"` case. Once the strict ASCII regex precedes `Decimal`, `"Infinity"` and `"NaN"` are refused by the form check, so `is_finite()` is unreachable defence in depth and its removal alone is invisible to any test.
- **Fix:** Kept `is_finite()` (cheap, makes the function safe on its own if the regex is ever loosened) and recorded the control as: `is_finite()` alone removed, green by design; `is_finite()` and the regex both removed, red on `Infinity` (accepted) and `NaN` (comparison raises). No product change.
- **Files modified:** none
- **Verification:** both mutated runs recorded above; tree restored.
- **Committed in:** n/a (documentation only)

**2. [Rule 3 - Blocking] Stale-intent test hit `DetachedInstanceError` after `db_session.expire_all()`**
- **Found during:** Task 2 (first run of the new tests)
- **Issue:** The plan's `expire_all()` before reading rows expired `user.id`, and the shared helper `_rows` (which `expunge_all()`s) then failed with `DetachedInstanceError`, unrelated to the product.
- **Fix:** Dropped `expire_all()` in that one service-level test; `_rows` already reads from the database after `expunge_all()`.
- **Files modified:** `tests/test_pages/test_billing_price_floor.py`
- **Verification:** the test ran green at GREEN and was shown to redden under mutation 2.
- **Committed in:** `94b5a520` (RED commit; fixed before it was made)

---

**Total deviations:** 2 (1 plan expectation corrected, 1 test-helper interaction). **Impact on plan:** none on the product; both are test-side or documentation facts.

## Issues Encountered

- The classifier refuses a bare parametrized test name (`no_target_test_failure`); the RED record uses the full id `test_a_strange_spelling_of_a_price_is_refused_too[1e3]`.
- The sandbox refused some compound shell commands (heredoc appends, `sed ... a\`); they were split or done with the Edit tool.

## Known Stubs

None.

## Threat Flags

None. The plan's register T-22-01 to T-22-05 is mitigated as specified (T-22-06 accepted); no new endpoint, auth path or schema was added.

## User Setup Required

None - no external service configuration required.

## Gates run (all green, from inside the worktree under the shared pytest lock)

- Task verifies: price floor + payment errors + intent cap + payment service (74 passed); post pairs + gates + billing section (233 passed); the same set after task 2 (66 passed); pins + config + payment service + intent cap (62 passed).
- End of plan: `test_htmx_post_pairs`, `test_htmx_gates`, `test_billing_payment_errors`, `test_billing_section`, `test_schedule_invariants`, `test_notices_surface`, `tests/test_templates` (693 passed; `POST_PAIR_CASES_DECLARED = 81` and `PAIRED_302_ASSERTIONS_DECLARED = 193` unchanged); `-k degrades_without_htmx` (8 passed); `tests/test_services` + `test_billing_webhook_proxy_headers` + `test_config` (713 passed).
- Not run, by instruction: `just test`, `tests/test_planning/`, `graphify update .` (the orchestrator owns all three). PAY-04 stays `Pending` in REQUIREMENTS.md until phase verification.

## Next Phase Readiness

- Plan 22-02 (PAY-03) can build on `create_payment`: the `ImplausiblePriceError` check is the first statement of the subscription branch, before `_expire_stale_intents`.
- Open for the orchestrator: move todo `plan-price-credibility-bound` to completed at phase close; seed the four prohibitions (all `flagged-unverified`) into the census registry.

---
*Phase: 22-nadezhnost-oplaty-i-servera*
*Completed: 2026-11-25*

## Self-Check: PASSED

- FOUND: app/services/payment_service.py, app/pages/billing.py, tests/test_pages/test_billing_price_floor.py, tests/test_services/test_price_floor_is_code_constant.py, tests/test_config.py, tests/test_services/test_payment_service.py
- FOUND commits: ac733529, 4c383c56, 94b5a520, a7054f81, 2906487a
