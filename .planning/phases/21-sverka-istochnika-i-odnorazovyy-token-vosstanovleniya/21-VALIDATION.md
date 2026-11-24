---
phase: "21"
slug: "sverka-istochnika-i-odnorazovyy-token-vosstanovleniya"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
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
- **After every plan wave:** Run the cross-cutting gates: `uv run pytest tests/test_pages/test_origin_guard_on_destructive_routes.py tests/test_pages/test_write_path_invariants.py tests/test_pages/test_htmx_gates.py tests/test_pages/test_htmx_post_pairs.py tests/test_pages/test_send_code_parity.py tests/test_pages/test_auth_transport.py tests/test_pages/test_schedule_invariants.py tests/test_pages/test_impersonation.py tests/test_pages/test_impersonation_gate.py tests/test_pages/test_password_reset.py -q`, plus — once they exist — `tests/test_pages/test_origin_guard_on_form_routes.py`, `tests/test_pages/test_reset_token_single_use.py`, `tests/test_pages/test_origin_guard_schedule_behaviour.py`, `tests/test_pages/test_origin_guard_auth_behaviour.py`, and `uv run pytest tests/test_pages -k degrades_without_htmx -q`
- **Before `/gsd-verify-work`:** Full suite (`just test`) and `tests/test_planning/` must be green
- **Max feedback latency:** 300 seconds

---

## Per-Task Verification Map

| Task ID | Plan | Wave | Requirement | Threat Ref | Secure Behavior | Test Type | Automated Command | File Exists | Status |
|---------|------|------|-------------|------------|-----------------|-----------|-------------------|-------------|--------|
| 21-01-01 | 21-01 | 1 | RESET-01 | T-21-01, T-21-03, T-21-07 | повтор подтверждённого токена после смены пароля → 200 «Ссылка устарела…», пароль второй раз не меняется; токен несёт HMAC-отпечаток `pwf`, а не хеш; правило Фазы 14 переписано на два токена (D-05) | integration (tracer, RED → GREEN) | `uv run pytest tests/test_pages/test_reset_token_single_use.py tests/test_pages/test_auth_transport.py tests/test_pages/test_password_reset.py tests/test_services/test_auth_service.py -q`; `uv run pytest tests/test_pages/test_htmx_post_pairs.py tests/test_pages/test_send_code_parity.py -q` | ❌ → создаёт RED-коммит задачи (`test_reset_token_single_use.py`) | ✅ |
| 21-01-02 | 21-01 | 1 | RESET-02 | T-21-02 | короткий пароль → 422, прежний текст, на экране ТОТ ЖЕ входящий токен (токен на 5 минут), `exp` не вырос (D-04) | integration (RED → GREEN) | `uv run pytest tests/test_pages/test_reset_token_single_use.py tests/test_pages/test_auth_transport.py tests/test_pages/test_password_reset.py -q` | ✅ после 21-01-01 | ✅ |
| 21-01-03 | 21-01 | 1 | RESET-01 | T-21-01, T-21-03, T-21-04, T-21-05 | htmx-повтор отказан; параллельный токен мёртв после смены; токен без `pwf` отказан; `with_for_update()` закреплена по дереву; свойства отпечатка (не хеш, соль, секрет, тип claim, именованный параметр) | integration + unit + AST (закрепляющие, мутации) | `uv run pytest tests/test_pages/test_reset_token_single_use.py tests/test_services/test_auth_service.py tests/test_services/test_auth_token.py -q` | ✅ после 21-01-01 | ✅ |
| 21-02-01 | 21-02 | 1 | ORIG-02 | T-21-08 | межсайтовый тумблер расписания → пустой 403, `is_active`/`next_run_at` неизменны; свой источник ставит паузу; выход объявлен в состоянии `DECISION_OWNER_D01_F21` (D-01) | integration (tracer, RED → GREEN) + gates | `uv run pytest tests/test_pages/test_origin_guard_schedule_behaviour.py tests/test_pages/test_origin_guard_on_destructive_routes.py tests/test_pages/test_write_path_invariants.py tests/test_pages/test_htmx_gates.py -q`; `uv run pytest tests/test_pages/test_editor_schedules.py tests/test_pages/test_schedule_ownership.py tests/test_pages/test_schedule_invariants.py -q` | ❌ → создаёт RED-коммит задачи (`test_origin_guard_schedule_behaviour.py`) | ✅ |
| 21-02-02 | 21-02 | 1 | ORIG-02 | T-21-08, T-21-10 | создание, правка, тумблер × чужой источник (2 вида) × транспорт → 403 без изменений; свой источник и без заголовков проходят (D-07) | integration (RED → GREEN) + gates | `uv run pytest tests/test_pages/test_origin_guard_schedule_behaviour.py tests/test_pages/test_origin_guard_on_destructive_routes.py tests/test_pages/test_write_path_invariants.py tests/test_pages/test_htmx_gates.py -q`; `uv run pytest tests/test_pages/test_editor_schedules.py tests/test_pages/test_schedule_ownership.py tests/test_pages/test_schedule_invariants.py tests/test_pages/test_htmx_post_pairs.py -q` | ✅ после 21-02-01 | ✅ |
| 21-02-03 | 21-02 | 1 | ORIG-02 | T-21-09, T-21-11 | гейт форм по дереву: вселенная расписаний 3 числом и реестром, сверка после `if not user:`, синтетический и боевой отрицательные контроли, антивакуум; граница вселенных 10 → 13 (D-03, D-06) | unit (AST, закрепляющие + мутации) | `uv run pytest tests/test_pages/test_origin_guard_on_form_routes.py tests/test_pages/test_origin_guard_on_destructive_routes.py tests/test_pages/test_write_path_invariants.py tests/test_pages/test_admin_panel.py -q` | ❌ → создаёт задача (`test_origin_guard_on_form_routes.py`) | ✅ |
| 21-03-01 | 21-03 | 2 | ORIG-01 | T-21-12 | межсайтовый вход с верными учётными данными → пустой 403 без `set-cookie`; свой источник и без заголовков входят (D-01, D-03, D-07) | integration (tracer, RED → GREEN) + gates | `uv run pytest tests/test_pages/test_origin_guard_auth_behaviour.py tests/test_pages/test_origin_guard_on_destructive_routes.py tests/test_pages/test_write_path_invariants.py tests/test_pages/test_htmx_gates.py -q`; `uv run pytest tests/test_pages/test_auth_transport.py tests/test_pages/test_blocked_user.py tests/test_pages/test_cookie_flags.py -q` | ❌ → создаёт RED-коммит задачи (`test_origin_guard_auth_behaviour.py`) | ✅ |
| 21-03-02 | 21-03 | 2 | ORIG-01 | T-21-13, T-21-14, T-21-15 | четыре шага регистрации × чужой источник → 403 без письма, записи кода, попытки, учётки и cookie; занятый и свободный адрес неразличимы; сверка — первая инструкция тела | integration (RED → GREEN) + AST-проверка размещения | `uv run pytest tests/test_pages/test_origin_guard_auth_behaviour.py tests/test_pages/test_origin_guard_on_destructive_routes.py tests/test_pages/test_origin_guard_on_form_routes.py tests/test_pages/test_write_path_invariants.py tests/test_pages/test_htmx_gates.py -q`; одноразовая `uv run python -c "…guard_placement_complaints…"` (текст — в плане); `uv run pytest tests/test_pages/test_send_code_parity.py tests/test_pages/test_auth_transport.py tests/test_pages/test_registration.py tests/test_pages/test_htmx_post_pairs.py -q` | ✅ после 21-03-01 | ✅ |
| 21-04-01 | 21-04 | 3 | ORIG-01 | T-21-17, T-21-18 | межсайтовый запрос кода восстановления → 403 без записи и письма, одинаково для известного и неизвестного адреса | integration (tracer, RED → GREEN) + gates | `uv run pytest tests/test_pages/test_origin_guard_auth_behaviour.py tests/test_pages/test_origin_guard_on_destructive_routes.py tests/test_pages/test_write_path_invariants.py tests/test_pages/test_htmx_gates.py -q`; `uv run pytest tests/test_pages/test_send_code_parity.py tests/test_pages/test_password_reset.py tests/test_pages/test_impersonation_gate.py -q` | ✅ после 21-03-01 | ✅ |
| 21-04-02 | 21-04 | 3 | ORIG-01 | T-21-16, T-21-17 | подтверждение, повтор, смена пароля × чужой источник → 403 без изменений; отказ токен не тратит; под чужой личностью раньше отвечает зависимость; все 10 POST `auth.py` открываются сверкой | integration (RED → GREEN) + AST-проверка размещения | `uv run pytest tests/test_pages/test_origin_guard_auth_behaviour.py tests/test_pages/test_origin_guard_on_destructive_routes.py tests/test_pages/test_write_path_invariants.py tests/test_pages/test_htmx_gates.py -q`; `uv run pytest tests/test_pages/test_auth_transport.py tests/test_pages/test_reset_token_single_use.py tests/test_pages/test_password_reset.py tests/test_pages/test_send_code_parity.py tests/test_pages/test_impersonation.py tests/test_pages/test_htmx_post_pairs.py -q`; `uv run python -c "…guard_placement_complaints…"` (текст — в плане) | ✅ после 21-03-01 | ✅ |
| 21-04-03 | 21-04 | 3 | ORIG-01 | T-21-19 | гейт форм судит все 10 POST `auth.py`: вселенная числом (13 всего), сверка первой инструкцией, дописанный к боевому исходнику обработчик без сверки назван поимённо (критерий 2); граница 13 → 23 (D-06) | unit (AST, закрепляющие + мутации) | `uv run pytest tests/test_pages/test_origin_guard_on_form_routes.py tests/test_pages/test_origin_guard_on_destructive_routes.py tests/test_pages/test_write_path_invariants.py tests/test_pages/test_admin_panel.py tests/test_pages/test_htmx_gates.py -q` | ✅ после 21-02-03 | ✅ |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

---

## Wave 0 Requirements

Separate Wave 0 is not planned: `workflow.tdd_mode` is on, and each new test file is created by the RED commit
of the task that needs it (no `MISSING — Wave 0` sentinel is used in any plan).

- [x] `tests/test_pages/test_origin_guard_on_form_routes.py` — ORIG-01/02, AST gate, universes 3 (21-02-03) and 10 (21-04-03), negative controls
- [x] `tests/test_pages/test_origin_guard_auth_behaviour.py` — ORIG-01 behaviour (created by 21-03-01, extended by 21-03-02, 21-04-01, 21-04-02)
- [x] `tests/test_pages/test_origin_guard_schedule_behaviour.py` — ORIG-02 behaviour (created by 21-02-01)
- [x] `tests/test_pages/test_reset_token_single_use.py` — RESET-01, RESET-02 (created by 21-01-01)
- [x] New files introduce no literal `status_code == 302` on literal addresses of converted handlers (RESEARCH Pitfall 5) — acceptance gate `grep -cE "status_code ={2} 302" <file>` = 0 in every plan that creates a behaviour file
- Fingerprint unit properties live in the existing `tests/test_services/test_auth_service.py` (21-01-03), not in `test_auth_token.py`: that file's header reserves it for the actor claim.

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| `FOR UPDATE` on the user row closes the race of two concurrent replays | RESET-01 | SQLite in tests does not render `FOR UPDATE`; no live PostgreSQL in the test env (RESEARCH A3); its presence is pinned by `test_the_reset_reads_the_user_under_a_row_lock` (AST) | On a PostgreSQL stand: send the same verified token twice concurrently; exactly one 302, the other «Ссылка устарела» |
| Login, registration and password recovery still work from a real browser — with JavaScript and without — behind the production proxy | ORIG-01 | `Sec-Fetch-Site` / `Origin` are set by the browser and rewritten only by the real proxy; the suite sends them by hand (RESEARCH A2, A4) | After rollout: sign in, register and reset a password in a current browser with JS on and off; none of them shows the «Действие не выполнено» banner or an empty 403 page |

---

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies (11 tasks, every one with `<automated>` + `<fails_when>`)
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references (no `MISSING` sentinel: new test files are created by the RED commits of their tasks)
- [x] No watch-mode flags
- [x] Feedback latency < 300s (heaviest task command ≈ 2 min: `test_htmx_post_pairs.py` ≈ 71 s plus targets)
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** planner map filled 2026-11-24; validated 2026-11-24 (`/gsd-validate-phase 21` inside `/gsd-execute-phase 21`): all 11 tasks ✅ — every mapped test file exists and the full suite on `b4c06f96` (merge of wave 3) gave 6457 passed, 3 skipped, 0 failed; the four new behaviour/gate files carry 0 literal `status_code == 302`; the two Manual-Only rows stay manual (до 2026-11-24: «planner map filled 2026-11-24; execution status pending»)

## Validation Audit 2026-11-24

| Metric | Count |
|---|---|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |
