---
phase: "22"
slug: "nadezhnost-oplaty-i-servera"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-11-25"
---

# Phase 22 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> Source: `22-RESEARCH.md` §Validation Architecture and §Сквозные гейты и записи. The per-task map is filled in by the planner.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9 + pytest-asyncio, httpx `AsyncClient(ASGITransport)` (one process, one event loop — the production shape of `web`) |
| **Config file** | `pyproject.toml`; `tests/conftest.py` |
| **Quick run command** | `uv run pytest <task target file>::<test> -q` |
| **Full suite command** | `just test` (≈46 min, timeout 5400 s; run by the orchestrator only) |
| **Estimated runtime** | ~20 seconds (task targets); ~300 seconds (wave cross-cutting gates) |

---

## Sampling Rate

- **After every task commit:** Run the task's target test file(s) plus `uv run pytest tests/test_pages/test_htmx_gates.py -q`, chained with `&&` before the commit
- **After every plan wave:** Run the cross-cutting gates named in `22-RESEARCH.md` §Сквозные гейты и записи: `uv run pytest tests/test_pages/test_htmx_post_pairs.py tests/test_pages/test_htmx_gates.py tests/test_pages/test_billing_payment_errors.py tests/test_pages/test_admin_panel.py tests/test_pages/test_confirm_delete_transport.py tests/test_pages/test_connect_phone_capture.py tests/test_routes/test_sync_groups.py tests/test_routes/test_wa_sync_status.py tests/test_whatsapp_routing.py tests/test_messengers tests/test_scripts/test_backfill_account_phones.py tests/test_infra tests/test_routes/test_billing_webhook_proxy_headers.py tests/test_pages/test_https_asset_scheme.py tests/test_migrations/test_deploy_applies_migrations_before_serving.py tests/test_phone_privacy_gate.py tests/test_phone_gates_parity.py tests/test_pages/test_schedule_invariants.py tests/test_templates tests/test_pages/test_notices_surface.py -q`, plus `uv run pytest tests/test_pages -k degrades_without_htmx -q`, plus — after re-seeding with `uv run python scripts/prohibitions_census.py --seed-registry` — `uv run pytest tests/test_planning -q`
- **Before `/gsd-verify-work`:** Full suite (`just test`) and `tests/test_planning/` must be green
- **Max feedback latency:** 300 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| *(filled by the planner — one row per task)* | | | | | | | | | |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

### Requirement → test map (from `22-RESEARCH.md`, RED-on-HEAD measured on a tree copy)

| Requirement / criterion | Behavior | Test (to be created unless marked ✅) | RED today |
|-------------------------|----------|----------------------------------------|-----------|
| PAY-03 / crit. 1 | `/health` answers while the SDK call hangs; timeout → understandable refusal | `tests/test_pages/test_billing_pay_timeout.py::test_health_answers_while_the_sdk_call_hangs` | yes (`/health` 1.33 s at 1.5 s block) |
| PAY-03 / crit. 2 | after timeout the reserve is `expired`, `yookassa_payment_id IS NULL`, next attempt passes | `tests/test_pages/test_billing_pay_timeout.py::test_a_timeout_leaves_an_expired_reserve_and_the_next_attempt_is_free` | yes |
| PAY-03 | own journal event `payment_create_timeout` with `idempotency_key` | `tests/test_services/test_payment_create_timeout.py::test_the_timeout_has_its_own_journal_event` | yes |
| PAY-03 | cancellation mid-call expires the reserve | `tests/test_services/test_payment_create_timeout.py::test_a_cancelled_call_does_not_leave_a_pending_reserve` | yes (`('pending', None)`) |
| PAY-03 | SDK call runs in the dedicated pool | `tests/test_services/test_payment_create_timeout.py::test_the_sdk_call_runs_in_the_dedicated_pool` | yes (`MainThread`) |
| PAY-03 | SDK session carries a default HTTP timeout | `tests/test_services/test_yookassa_http_timeout.py` | yes (`timeout is None`) |
| PAY-03 (owner answer Q1, 2026-11-25) | late success writes nothing; webhook for an unknown id credits nothing | `tests/test_services/test_payment_create_timeout.py::test_a_late_success_writes_nothing_and_an_unknown_webhook_credits_nothing` | characterisation (green) |
| PAY-03 (D-04 fact a) | webhook credits an `expired` row that has an id | ✅ `tests/test_services/test_payment_intent_cap.py::test_a_claim_is_won_on_an_expired_intent` | green |
| PAY-04 / crit. 3 | implausible prices → `PAYMENT_DISABLED`, SDK not called, no `payments` row, `subscription_price_implausible` in journal; controls `100.00`, `3000.00` pass | `tests/test_pages/test_billing_price_floor.py` | yes (8 of 10 base values) |
| PAY-04 / D-29 | webhook for an implausible amount still credits the month | `test_a_webhook_for_an_implausible_amount_still_credits_the_month` | characterisation (green) |
| PAY-04 / D-02 | floor is a code constant, not a setting | `tests/test_services/test_price_floor_is_code_constant.py` | yes |
| PAY-04 (Phase 5 ban) | app starts with price `"0.05"` (no startup validation) | `tests/test_config.py::test_the_app_starts_with_an_implausible_price` | characterisation |
| OPS-01 / crit. 4 | no root-equivalent Docker access in `web` (prod + dev compose), nine spellings red, `celery-worker-default` with socket green | `tests/test_infra/test_web_has_no_docker_access.py` | yes |
| OPS-01 | `create_app` does not import `docker` / container managers | `tests/test_infra/test_web_has_no_docker_access.py::test_the_web_app_does_not_import_the_docker_sdk` | yes |
| OPS-01 / crit. 5 | connecting WA/MAX does not touch Docker from `web`; worker start does not block the loop; dead `celery-worker-default` → named refusal by timeout | `tests/test_pages/test_connect_workers_via_celery.py` | yes |
| OPS-01 / crit. 5 | admin restart via the seam; refusal = words + journal | ✅ `tests/test_pages/test_admin_panel.py -k restart` (rewritten) | red on the move, expected |
| OPS-01 | thin tasks `start_wa_worker` / `start_max_worker` | `tests/test_worker_tasks.py -k start_` | yes |
| OPS-01 / crit. 5 | `just prod-backfill-phones` runs in `celery-worker-default`, still polls and wakes by `--wake` | `tests/test_scripts/test_backfill_account_phones.py` (recipe test rewritten) | red until recipe edit |

---

## Wave 0 Requirements

- [ ] `tests/test_pages/test_billing_pay_timeout.py`, `tests/test_services/test_payment_create_timeout.py`, `tests/test_services/test_yookassa_http_timeout.py` — PAY-03
- [ ] `tests/test_pages/test_billing_price_floor.py`, `tests/test_services/test_price_floor_is_code_constant.py` — PAY-04
- [ ] `tests/test_infra/test_web_has_no_docker_access.py`, `tests/test_pages/test_connect_workers_via_celery.py`, additions to `tests/test_worker_tasks.py` — OPS-01

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Production containers restarted with the new compose; connecting a WA/MAX account on the live stand brings the worker up via `celery-worker-default`; «Воркеры» shows state; `just prod-backfill-phones` works | OPS-01 / crit. 5 | Rollout of `docker-compose.prod.yml` = restart of production containers — the owner's deploy gate; real Docker + Celery end-to-end is not run in the suite | Owner: `just prod-deploy`, then connect a test account, open «Воркеры», run `just prod-backfill-phones` and `just prod-backfill-phones --wake` |
| A real hanging YooKassa connection on the live stand | PAY-03 | The suite uses a hanging fake SDK; a real network hang is not reproducible in CI | Optional, owner's choice at UAT |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 300s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
