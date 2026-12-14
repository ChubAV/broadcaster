---
phase: 22-nadezhnost-oplaty-i-servera
plan: "02"
subsystem: billing
tags: [yookassa, timeout, asyncio]
requirements-completed: [PAY-03]
key-files:
  created:
    - tests/test_pages/test_billing_pay_timeout.py
    - tests/test_services/test_payment_create_timeout.py
    - tests/test_services/test_yookassa_http_timeout.py
  modified:
    - app/services/payment_service.py
completed: 2026-12-13
---

# Phase 22 Plan 02 Summary

Payment creation runs in an eight-thread YooKassa pool with a 15-second request deadline. A timeout expires the reservation, records the idempotency key and returns the existing payment failure notice. Cancellation expires the reservation before propagating. The SDK session sets connection and read timeouts of 5 and 10 seconds per attempt. It keeps SDK retries and honors an explicit HTTP timeout.

The owner-approved late-payment behavior is covered by a service test. A result returned after the request deadline cannot attach a remote ID to the expired reservation. A webhook for that unknown ID grants no subscription.

## Task Commits

1. **Task 1: Event-loop tracer and reservation deadline** - `cd4bf2ad` (test), `139844bb` (feat)
2. **Task 2: Cancellation and reservation outcome** - `f001d979` (test), `7d5204e3` (feat), `b24dc209` (review fix)
3. **Task 3: SDK HTTP deadlines** - `b732f6cb` (test), `6470dd6d` (feat)

## Verification

**RED_EVIDENCE_OK**. Restoring the synchronous SDK call failed the health and unrelated billing page checks. The cancellation test observed a pending reservation before the fix. The adapter test captured a missing timeout on the original SDK session.

The cancellation, intent and billing error suite passed 48 tests. The final SDK, payment and page suite passed 46 tests. Additional controls detected use of the default pool, a generic timeout event, a late ID attached to the reservation, removal of the adapter or its retry policy, and overriding an explicit timeout.

Resumed the original Wave 2 worktree and kept its tracer commits.

The review fix checks that subscription amounts fit the payment column and waits for reservation expiry to commit before unwinding a cancelled request. The regression test cancels the request during that commit and checks the result with a separate session. The user-facing deadline is 15 seconds. The SDK's per-attempt timeouts still govern the detached network call.
