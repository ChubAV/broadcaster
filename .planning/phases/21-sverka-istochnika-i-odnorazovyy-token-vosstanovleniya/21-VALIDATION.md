---
phase: "21"
slug: "sverka-istochnika-i-odnorazovyy-token-vosstanovleniya"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: draft
nyquist_compliant: false
wave_0_complete: false
created: "2026-11-24"
---

# Phase 21 — Validation Strategy

> Per-phase validation contract for feedback sampling during execution.
> Source: `21-RESEARCH.md` §Validation Architecture. The per-task map is filled in by the planner.

---

## Test Infrastructure

| Property | Value |
|----------|-------|
| **Framework** | pytest 9.0.2 + pytest-asyncio 1.3.0, httpx `AsyncClient(ASGITransport)` |
| **Config file** | none (separate `pytest.ini` absent); `tests/conftest.py` |
| **Quick run command** | `uv run pytest tests/test_pages/test_origin_guard_on_form_routes.py tests/test_pages/test_origin_guard_on_destructive_routes.py -q` |
| **Full suite command** | `just test` (≈46 min, timeout 5400 s; run by the orchestrator only) |
| **Estimated runtime** | ~20 seconds (task targets); ~300 seconds (wave cross-cutting gates) |

---

## Sampling Rate

- **After every task commit:** Run the task's target test file(s), chained with `&&` before the commit
- **After every plan wave:** Run the cross-cutting gates: `uv run pytest tests/test_pages/test_origin_guard_on_destructive_routes.py tests/test_pages/test_write_path_invariants.py tests/test_pages/test_htmx_gates.py tests/test_pages/test_htmx_post_pairs.py tests/test_pages/test_send_code_parity.py tests/test_pages/test_auth_transport.py tests/test_pages/test_schedule_invariants.py tests/test_pages/test_impersonation.py tests/test_pages/test_impersonation_gate.py tests/test_pages/test_password_reset.py -q`
- **Before `/gsd-verify-work`:** Full suite (`just test`) and `tests/test_planning/` must be green
- **Max feedback latency:** 300 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| _(filled by the planner)_ | | | | | | | | | |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

- [ ] `tests/test_pages/test_origin_guard_on_form_routes.py` — ORIG-01/02, AST gate, universes 10 and 3, negative controls
- [ ] `tests/test_pages/test_origin_guard_auth_behaviour.py` — ORIG-01 behaviour
- [ ] `tests/test_pages/test_origin_guard_schedule_behaviour.py` — ORIG-02 behaviour
- [ ] `tests/test_pages/test_reset_token_single_use.py` — RESET-01, RESET-02
- [ ] New files introduce no literal `status_code == 302` on literal addresses of converted handlers (RESEARCH Pitfall 5)

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| `FOR UPDATE` on the user row closes the race of two concurrent replays | RESET-01 | SQLite in tests does not render `FOR UPDATE`; no live PostgreSQL in the test env (RESEARCH A3) | On a PostgreSQL stand: send the same verified token twice concurrently; exactly one 302, the other «Ссылка устарела» |

---

## Validation Sign-Off

- [ ] All tasks have `<automated>` verify or Wave 0 dependencies
- [ ] Sampling continuity: no 3 consecutive tasks without automated verify
- [ ] Wave 0 covers all MISSING references
- [ ] No watch-mode flags
- [ ] Feedback latency < 300s
- [ ] `nyquist_compliant: true` set in frontmatter

**Approval:** pending
