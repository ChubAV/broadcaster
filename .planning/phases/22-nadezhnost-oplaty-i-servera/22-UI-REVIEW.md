# Phase 22 — UI Review

**Audited:** 2026-12-13  
**Baseline:** Abstract standards and Phase 22 context / plans; no UI-SPEC.md exists.  
**Scope:** Static repository evidence for billing failures, worker restart, and account sync. No template or static asset changed in `af9f29e4..HEAD`.  
**Screenshots:** Not captured — backend/deployment scope; the requested review is static repository evidence.  
**Interaction captures:** off (workflow.ui_interaction_capture is false)

---

## Pillar Scores

| Pillar | Score | Key Finding |
|--------|-------|-------------|
| 1. Copywriting | 2/4 | Payment refusals reuse clear existing notices; unavailable worker during direct group sync is rendered as a generic internal error. |
| 2. Visuals | N/A | No changed frontend markup and no screenshots; visual hierarchy cannot be assessed for this backend/deployment phase. |
| 3. Color | N/A | No changed frontend or design contract to compare. |
| 4. Typography | N/A | No changed frontend or screenshots to assess. |
| 5. Spacing | N/A | No changed frontend or screenshots to assess. |
| 6. Experience Design | 3/4 | Failure and redirect paths preserve existing HTMX/non-HTMX response conventions; the worker outage distinction is lost in the account sync notice. |

**Overall:** Not scored / 24; four visual pillars are not applicable to this phase.

---

## Top 3 Priority Fixes

1. **Name worker unavailability in the direct group-sync failure summary** — the account records `UNEXPECTED_FAILURE_MESSAGE` for every unexpected exception, including `WorkerUnavailable` (`app/pages/accounts.py:1396-1423`, `app/application/accounts/group_resync.py:93-95`), so the user sees “internal error” rather than a worker outage. Add a dedicated sanitized message for `WorkerUnavailable`, while keeping exception details in logs.
2. **No additional frontend fix is evidenced in this phase.** Billing and admin restart use established notice codes and copy; no changed template or static asset warrants a visual change.
3. **Owner rollout remains the live interaction check.** Confirm the worker-unavailable paths against a real Celery executor during rollout; this audit used repository/test evidence only and does not make a live availability claim.

---

## Detailed Findings

### Pillar 1: Copywriting (2/4)

- **WARNING — generic group-sync outage copy.** When worker control raises, `accounts_sync_groups` enters the broad exception handler and records “Синхронизация не удалась из-за внутренней ошибки — повторите попытку” on the account (`app/pages/accounts.py:1396-1423`; `app/application/accounts/group_resync.py:93-95`). This is safe from leaking internal details, but it does not name the worker outage or guide the user toward the actual recovery path.
- Billing failure copy is well differentiated and reuses the closed notice registry: `PAYMENT_DISABLED` says “Оплата сейчас недоступна — обратитесь к администратору”, while transient creation failure says to retry (`app/pages/billing.py:360-380`; `app/pages/notices.py:199-208`). The implausible-price path correctly avoids telling the user to retry.
- Admin restart failures also preserve the existing `WORKER_RESTART_FAILED` notice rather than exposing exception text (`app/pages/admin.py:959-973`).

### Pillar 2: Visuals (N/A)

- No frontend template or static asset changed in `af9f29e4..HEAD`; screenshots were not captured under the static-only scope. There is no visual evidence to score hierarchy, focus, or icon labeling.

### Pillar 3: Color (N/A)

- No changed frontend color usage or UI-SPEC exists. A color distribution or contrast score would be unsupported by this phase’s evidence.

### Pillar 4: Typography (N/A)

- No changed frontend typography or screenshot evidence exists for this phase.

### Pillar 5: Spacing (N/A)

- No changed frontend spacing or screenshot evidence exists for this phase.

### Pillar 6: Experience Design (3/4)

- **WARNING — user-facing sync failure loses the actionable cause.** The handler safely records the outage on the account and returns to the existing group page, but the account notice is generic (see Pillar 1). The repo test verifies a failure is recorded, existing groups remain intact, and the in-flight claim is released (`tests/test_pages/test_connect_workers_via_celery.py:482-509`).
- Billing price and timeout paths return through the existing `respond()` contract, which supports the regular redirect and HTMX response shape; the price-floor integration tests verify the existing disabled-payment notice destination, and the HTMX POST pair gate already covers that code (`tests/test_pages/test_billing_price_floor.py:45,88`; `tests/test_pages/test_htmx_post_pairs.py:1897`).
- Admin restart failure returns to the same worker page with the existing named notice; tests cover executor timeout, log reason, and safe notice destination (`app/pages/admin.py:959-973`; `tests/test_pages/test_admin_panel.py:946-1008`).
- Retry sync with an unavailable worker still sets `syncing` and queues the existing sync task, as before; this is intentionally not a synchronous failure response (`app/pages/accounts.py:1168-1191`; `tests/test_pages/test_connect_workers_via_celery.py:533-551`). Live executor behavior remains part of owner rollout validation.
- The supplied full-suite evidence is 6,588 passed and 2 skipped. This report did not rerun tests or conduct production checks.

---

## Files Audited

- `.planning/phases/22-nadezhnost-oplaty-i-servera/22-CONTEXT.md`
- `.planning/phases/22-nadezhnost-oplaty-i-servera/22-01-PLAN.md` through `22-06-PLAN.md`
- `.planning/phases/22-nadezhnost-oplaty-i-servera/22-01-SUMMARY.md` through `22-06-SUMMARY.md`
- `app/pages/billing.py`
- `app/pages/notices.py`
- `app/pages/accounts.py`
- `app/pages/admin.py`
- `app/application/accounts/group_resync.py`
- `app/templates/admin/workers.html`
- `tests/test_pages/test_billing_price_floor.py`
- `tests/test_pages/test_billing_pay_timeout.py`
- `tests/test_pages/test_admin_panel.py`
- `tests/test_pages/test_connect_workers_via_celery.py`
- `tests/test_pages/test_htmx_post_pairs.py`
- `tests/test_routes/test_sync_groups.py`
