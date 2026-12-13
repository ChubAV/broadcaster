---
phase: "22"
slug: "nadezhnost-oplaty-i-servera"
# status lifecycle: draft (seeded by plan-phase) → validated (set by validate-phase §6)
# audit-milestone §5.5 distinguishes NOT-VALIDATED (draft) from PARTIAL (validated + nyquist_compliant: false) (#2117)
status: validated
nyquist_compliant: true
wave_0_complete: true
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
| 22-01-01 | 22-01 | 1 | PAY-04 | T-22-01, T-22-02, T-22-03, T-22-04 | цена «0.05» → `/billing?notice=payment_disabled`, SDK не вызван, строк `payments` нет, в журнале `subscription_price_implausible` с ценой и порогом (D-01) | integration (tracer, RED → GREEN) | `uv run pytest tests/test_pages/test_billing_price_floor.py tests/test_pages/test_billing_payment_errors.py tests/test_services/test_payment_intent_cap.py tests/test_services/test_payment_service.py -q`; `uv run pytest tests/test_pages/test_htmx_post_pairs.py tests/test_pages/test_htmx_gates.py tests/test_pages/test_billing_section.py -q` | ✅ | ✅ |
| 22-01-02 | 22-01 | 1 | PAY-04 | T-22-01, T-22-03 | строгая ASCII-форма цены; граница `99.99` отказ / `100.00`, `100` проходят; нефинитные и «странные» написания — отказ; уборка намерений отказом не тронута (D-02) | integration + service (RED → GREEN, мутации) | `uv run pytest tests/test_pages/test_billing_price_floor.py tests/test_pages/test_billing_payment_errors.py tests/test_services/test_payment_intent_cap.py -q` | ✅ | ✅ |
| 22-01-03 | 22-01 | 1 | PAY-04 | T-22-05, T-22-06 | порог — константа кода со ссылкой на D-02, не настройка; вебхук зачисляет месяц за сумму «0.05» (D-29); приложение стартует с любой ценой (запрет Фазы 5) | unit + AST + service (закрепляющие, мутации) | `uv run pytest tests/test_services/test_price_floor_is_code_constant.py tests/test_config.py tests/test_services/test_payment_service.py tests/test_services/test_payment_intent_cap.py -q` | ✅ | ✅ |
| 22-02-01 | 22-02 | 2 | PAY-03 | T-22-07, T-22-10, T-22-12 | пока SDK висит, `/health` отвечает ≤ 0,5 с от отправки (время от общего `t0`); по сроку — `payment_failed`, резерв `expired` без id, повтор свободен, событие `payment_create_timeout` (D-03, D-04, D-05, D-06) | integration (tracer, RED → GREEN, один процесс, один цикл) | `uv run pytest tests/test_pages/test_billing_pay_timeout.py tests/test_pages/test_billing_payment_errors.py tests/test_services/test_payment_intent_cap.py tests/test_services/test_payment_service.py tests/test_pages/test_billing_price_floor.py -q`; `uv run pytest tests/test_pages/test_htmx_post_pairs.py tests/test_pages/test_htmx_gates.py -q` | ✅ | ✅ |
| 22-02-02 | 22-02 | 2 | PAY-03 | T-22-08, T-22-09, T-22-10, T-22-11 | отмена посреди вызова гасит резерв; страница другого пользователя отвечает, пока платёж висит; пул `yookassa-*`; задание из очереди пула снято сроком; запоздалый успех ничего не пишет, вебхук по неизвестному id — `False` (ответ владельца по Q1) | service + integration (RED → GREEN, мутации) | `uv run pytest tests/test_services/test_payment_create_timeout.py tests/test_pages/test_billing_pay_timeout.py tests/test_services/test_payment_intent_cap.py tests/test_pages/test_billing_payment_errors.py -q` | ✅ | ✅ |
| 22-02-03 | 22-02 | 2 | PAY-03 | T-22-08, T-22-13 | сессия SDK шлёт с таймаутом `(5.0, 10.0)`, явный таймаут не переписан, повторы SDK перенесены, установка идемпотентна (сторож RESEARCH A5) | unit (RED → GREEN, мутации) | `uv run pytest tests/test_services/test_yookassa_http_timeout.py tests/test_services/test_payment_create_timeout.py tests/test_services/test_payment_service.py tests/test_pages/test_billing_pay_timeout.py -q` | ✅ | ✅ |
| 22-03-01 | 22-03 | 1 | OPS-01 | T-22-14, T-22-18 | экран подключения WA не трогает Docker; задача `start_wa_worker` поставлена, адрес `http://wa-worker-{id}:3000`; задача зовёт только `start_container`; суита закрыта от настоящей очереди — закрытый шов `_task_queue` и замок `Celery.send_task` на классе для любого брокера, кроме `memory://` (D-07, D-08) | integration (tracer, RED → GREEN) | `uv run pytest tests/test_pages/test_connect_workers_via_celery.py tests/test_pages/test_connect_phone_capture.py tests/test_whatsapp_routing.py tests/test_messengers tests/test_worker_tasks.py -q`; `uv run pytest tests/test_pages/test_shell.py tests/test_pages/test_htmx_preserved.py tests/test_pages/test_htmx_gates.py -q --durations=5`; `uv run pytest tests/test_pages/test_history_retry.py tests/test_services/test_ops_state.py tests/test_worker/test_celery_log_mask.py tests/test_scripts/test_backfill_account_phones.py -q` (замок `Celery.send_task` ничего не ломает: замер планировщика — 253 прошло, попыток ноль) | ✅ | ✅ |
| 22-03-02 | 22-03 | 1 | OPS-01 | T-22-14, T-22-20 | опрос статуса WA, старт и опрос MAX без Docker; захват номера прежний; соседние правила переведены на подмену шва (D-07, D-08) | integration (RED → GREEN) + gates | `uv run pytest tests/test_pages/test_connect_workers_via_celery.py tests/test_pages/test_connect_phone_capture.py tests/test_pages/test_max_connect_transport.py tests/test_pages/test_htmx_preserved.py tests/test_pages/test_shell.py -q --durations=5`; `uv run pytest tests/test_pages/test_htmx_post_pairs.py tests/test_pages/test_htmx_gates.py tests/test_phone_privacy_gate.py tests/test_phone_gates_parity.py -q` | ✅ | ✅ |
| 22-03-03 | 22-03 | 1 | OPS-01 | T-22-15, T-22-16, T-22-17, T-22-18, T-22-19 | задачи принимают только целый id; ожидание воркера не блокирует цикл; лежащий исполнитель и закрытая очередь — названный отказ за ограниченное время; адреса и имена задач сверены; шов без SDK Docker; `test_the_suite_never_reaches_the_real_queue` — метка замка, прямой вызов на брокере не-`memory://`, прогон `POST /accounts/{id}/retry-sync` без подделки очереди упирается в закрытую дверь | unit + integration + AST (RED → GREEN, мутации) | `uv run pytest tests/test_pages/test_connect_workers_via_celery.py tests/test_worker_tasks.py tests/test_wa_container_manager.py tests/test_max_container_manager.py -q --durations=5` | ✅ | ✅ |
| 22-04-01 | 22-04 | 2 | OPS-01 | T-22-21, T-22-22, T-22-23, T-22-24, T-22-25, T-22-26 | перезапуск — задача своего канала, ожидание со сроком в пуле потоков; все отказы — слова `WORKER_RESTART_FAILED` и поле `reason` (Open Question 2); AST-гейт без правки утверждений; процесс `web` не ввозит `docker` (замер подпроцессом с контролем) | integration + subprocess (tracer, RED → GREEN) | `uv run pytest tests/test_pages/test_admin_panel.py tests/test_pages/test_confirm_delete_transport.py tests/test_infra/test_web_has_no_docker_access.py tests/test_pages/test_connect_workers_via_celery.py -q`; `uv run pytest tests/test_pages/test_htmx_post_pairs.py tests/test_pages/test_htmx_gates.py tests/test_pages/test_shell.py tests/test_templates/test_components.py -q` | ✅ | ✅ |
| 22-04-02 | 22-04 | 2 | OPS-01 | T-22-33 | «удаление аккаунта гасит его» как прежде: удаление в `web` не трогает Docker, шов и очередь; оба менеджера дают воркеру `IDLE_SHUTDOWN_SEC="300"`; воркеры завершаются по простою; `manage_*_containers` убирают вышедшие контейнеры; фаза механизм не меняет (D-08, критерий 5) | integration + AST + text (закрепляющие, мутации) | `uv run pytest tests/test_pages/test_account_delete_leaves_the_worker_to_idle.py tests/test_pages/test_confirm_delete_transport.py tests/test_wa_container_manager.py tests/test_max_container_manager.py -q` | ✅ | ✅ |
| 22-06-01 | 22-06 | 2 | OPS-01 | T-22-27, T-22-34 | синхронизация групп WA/MAX без Docker, адрес через шов; без воркера — отказ на аккаунте, группы не потеряны, заявка освобождена (D-07, D-08) | integration (tracer, RED → GREEN) + gates | `uv run pytest tests/test_pages/test_connect_workers_via_celery.py tests/test_routes/test_sync_groups.py tests/test_pages/test_impersonation.py tests/test_pages/test_identifier_bounds.py -q --durations=5`; `uv run pytest tests/test_pages/test_htmx_post_pairs.py tests/test_pages/test_htmx_gates.py tests/test_phone_privacy_gate.py tests/test_phone_gates_parity.py -q` | ✅ | ✅ |
| 22-06-02 | 22-06 | 2 | OPS-01 | T-22-34, T-22-35 | повтор синхронизации WA/MAX без Docker, адрес через шов; без воркера аккаунт `syncing` и синхронизация передана очереди (D-07, D-08) | integration (RED → GREEN) + gates | `uv run pytest tests/test_pages/test_connect_workers_via_celery.py tests/test_routes/test_wa_sync_status.py tests/test_routes/test_sync_groups.py -q --durations=5`; `uv run pytest tests/test_pages/test_htmx_post_pairs.py tests/test_pages/test_htmx_gates.py tests/test_phone_privacy_gate.py tests/test_phone_gates_parity.py -q` | ✅ | ✅ |
| 22-05-01 | 22-05 | 3 | OPS-01 | T-22-28, T-22-30, T-22-31 | у `web` в prod и dev compose нет сокета; правило по YAML со слиянием якоря видит сокет `celery-worker-default` и не зеленеет на потерянном `web` (D-07, Open Question 3) | infra (YAML, tracer, RED → GREEN) | `uv run pytest tests/test_infra tests/test_pages/test_https_asset_scheme.py tests/test_routes/test_billing_webhook_proxy_headers.py tests/test_migrations/test_deploy_applies_migrations_before_serving.py -q` | ✅ | ✅ |
| 22-05-02 | 22-05 | 3 | OPS-01 | T-22-29 | не меньше 15 написаний root-эквивалента (якорь, `volumes_from`, каталоги, `DOCKER_HOST`, `privileged`, режимы `host`, `cap_add`, `devices`) краснят правило; у другого сервиса — нет | infra (контроли, RED → GREEN) | `uv run pytest tests/test_infra/test_web_has_no_docker_access.py tests/test_infra/test_web_service_is_single_process.py -q` | ✅ | ✅ |
| 22-05-03 | 22-05 | 3 | OPS-01 | T-22-32 | `just prod-backfill-phones` исполняется в `celery-worker-default`; опрос работающих воркеров и `--wake` прежние; справка называет контейнер (D-08) | unit (`just --dry-run`, RED → GREEN) | `uv run pytest tests/test_scripts/test_backfill_account_phones.py -q` | ✅ | ✅ |

*Status: ⬜ pending · ✅ green · ❌ red · ⚠️ flaky*

### Requirement → test map (from `22-RESEARCH.md`, RED-on-HEAD measured on a tree copy)

| Requirement / criterion | Behavior | Test (to be created unless marked ✅) | RED today |
|-------------------------|----------|----------------------------------------|-----------|
| PAY-03 / crit. 1 | `/health` answers while the SDK call hangs; timeout → understandable refusal | `tests/test_pages/test_billing_pay_timeout.py::test_tracer_health_answers_while_the_sdk_call_hangs` | yes (`/health` 1.33 s at 1.5 s block) |
| PAY-03 / crit. 1 | another person's page answers while a payment hangs (own DB session per request) | `tests/test_pages/test_billing_pay_timeout.py::test_another_persons_page_answers_while_a_payment_hangs` | yes (one event loop blocked) |
| PAY-03 / crit. 2 | after timeout the reserve is `expired`, `yookassa_payment_id IS NULL`, next attempt passes | `tests/test_pages/test_billing_pay_timeout.py::test_a_timeout_leaves_an_expired_reserve_and_the_next_attempt_is_free` | yes |
| PAY-03 | own journal event `payment_create_timeout` with `idempotency_key` | `tests/test_services/test_payment_create_timeout.py::test_the_timeout_has_its_own_journal_event` | yes |
| PAY-03 | cancellation mid-call expires the reserve | `tests/test_services/test_payment_create_timeout.py::test_a_cancelled_call_does_not_leave_a_pending_reserve` | yes (`('pending', None)`) |
| PAY-03 | SDK call runs in the dedicated pool | `tests/test_services/test_payment_create_timeout.py::test_the_sdk_call_runs_in_the_dedicated_pool` | yes (`MainThread`) |
| PAY-03 | SDK session carries a default HTTP timeout | `tests/test_services/test_yookassa_http_timeout.py::test_the_sdk_session_sends_with_a_default_timeout` (+ `test_an_explicit_timeout_is_not_overridden`, `test_the_sdk_retries_survive_the_adapter_swap`, `test_the_install_is_idempotent`) | yes (`timeout is None`) |
| PAY-03 | a call queued behind eight busy pool threads is dropped by the timeout | `tests/test_services/test_payment_create_timeout.py::test_a_queued_call_is_dropped_by_the_timeout` | yes (no pool on HEAD); pinning after 22-02 task 1 |
| PAY-03 (owner answer Q1, 2026-11-25) | late success writes nothing; webhook for an unknown id credits nothing | `tests/test_services/test_payment_create_timeout.py::test_a_late_success_writes_nothing_and_an_unknown_webhook_credits_nothing` | characterisation (green) |
| PAY-03 (D-04 fact a) | webhook credits an `expired` row that has an id | ✅ `tests/test_services/test_payment_intent_cap.py::test_a_claim_is_won_on_an_expired_intent` | green |
| PAY-04 / crit. 3 | implausible prices → `PAYMENT_DISABLED`, SDK not called, no `payments` row, `subscription_price_implausible` in journal; controls `100.00`, `3000.00` pass | `tests/test_pages/test_billing_price_floor.py::test_tracer_an_implausible_price_takes_no_money`, `::test_every_implausible_price_is_refused_before_the_sdk`, `::test_a_strange_spelling_of_a_price_is_refused_too`, `::test_the_floor_and_a_real_price_still_take_money`, `::test_the_refusal_leaves_a_stale_intent_of_the_person_untouched`, `::test_the_refusal_is_its_own_type_and_names_the_admin` | yes (8 of 10 base values) |
| PAY-04 / D-29 | webhook for an implausible amount still credits the month | `tests/test_services/test_payment_service.py::test_a_webhook_for_an_implausible_amount_still_credits_the_month` | characterisation (green) |
| PAY-04 / D-02 | floor is a code constant, not a setting; webhook and startup never ask the floor | `tests/test_services/test_price_floor_is_code_constant.py` (`test_the_floor_is_a_code_constant_of_one_hundred_roubles`, `test_the_floor_is_not_a_setting`, `test_the_config_still_declares_a_single_price_number`, `test_the_webhook_never_asks_the_price_floor`, `test_the_plausibility_check_lives_only_in_create_payment`) | yes |
| PAY-04 (Phase 5 ban) | app starts with price `"0.05"` (no startup validation) | `tests/test_config.py::test_the_app_starts_with_an_implausible_price` | characterisation |
| OPS-01 / crit. 4 | no root-equivalent Docker access in `web` (prod + dev compose); at least 15 spellings of root-equivalent access red (`--collect-only` count of the parametrised control, plan 22-05 task 2); same spellings on another service green; `celery-worker-default` with socket green; lost `web` named, not green | `tests/test_infra/test_web_has_no_docker_access.py::test_web_has_no_root_equivalent_docker_access`, `::test_control_every_root_equivalent_spelling_reddens_the_rule` (≥ 15 cases), `::test_control_the_same_spelling_on_another_service_stays_green`, `::test_control_the_socket_owner_keeps_its_socket`, `::test_control_a_lost_web_service_is_named_not_green` | yes |
| OPS-01 | `create_app` does not import `docker` / container managers | `tests/test_infra/test_web_has_no_docker_access.py::test_the_web_app_does_not_import_the_docker_sdk` | yes |
| OPS-01 / crit. 5 | connecting WA/MAX does not touch Docker from `web`; worker start does not block the loop; dead `celery-worker-default` → named refusal by timeout | `tests/test_pages/test_connect_workers_via_celery.py::test_tracer_connecting_whatsapp_brings_the_worker_up_through_the_queue`, `::test_the_whatsapp_status_poll_does_not_touch_docker`, `::test_starting_a_max_connection_brings_the_worker_up_through_the_queue`, `::test_the_max_status_poll_does_not_touch_docker`, `::test_waiting_for_a_worker_does_not_block_the_event_loop`, `::test_a_dead_executor_gives_named_words_not_a_hung_request`, `::test_an_unreachable_queue_gives_named_words_at_once` | yes |
| OPS-01 / crit. 5 | group sync and its retry for WA/MAX do not touch Docker; without a worker — refusal on the account / sync still handed to the queue (plan 22-06) | `tests/test_pages/test_connect_workers_via_celery.py::test_syncing_whatsapp_groups_does_not_touch_docker`, `::test_syncing_max_groups_does_not_touch_docker`, `::test_a_sync_with_no_worker_records_its_own_words_on_the_account`, `::test_retrying_a_sync_does_not_touch_docker`, `::test_a_retry_with_no_worker_still_hands_the_sync_to_the_queue` | yes |
| OPS-01 / crit. 5 «удаление аккаунта гасит его» | as before: deleting an account in `web` touches neither Docker, the seam nor the queue; the worker shuts itself down after `IDLE_SHUTDOWN_SEC`; exited containers are swept on `celery-worker-default`; the phase does not change the mechanism (plan 22-04 task 2) | `tests/test_pages/test_account_delete_leaves_the_worker_to_idle.py::test_deleting_an_account_touches_neither_docker_nor_the_queue`, `::test_both_managers_start_the_worker_with_an_idle_shutdown`, `::test_both_workers_shut_themselves_down_when_idle`, `::test_the_container_sweeps_still_remove_exited_workers` | no — characterisation (mechanism predates the phase; teeth by mutation) |
| OPS-01 (suite safety) | the suite never reaches the real queue: closed seam and class-level lock on `Celery.send_task` for any non-`memory://` broker | `tests/test_pages/test_connect_workers_via_celery.py::test_the_suite_never_reaches_the_real_queue` | yes (fixture absent on HEAD) |
| OPS-01 / crit. 5 | admin restart via the seam; refusal = words + journal | ✅ `tests/test_pages/test_admin_panel.py -k restart` (rewritten) | red on the move, expected |
| OPS-01 | thin tasks `start_wa_worker` / `start_max_worker` | `tests/test_worker_tasks.py -k start_` | yes |
| OPS-01 / crit. 5 | `just prod-backfill-phones` runs in `celery-worker-default`, still polls and wakes by `--wake` | `tests/test_scripts/test_backfill_account_phones.py::test_recipes_prod_uses_exec_t_celery_worker_default_and_local_has_no_docker`, `::test_the_help_names_the_container_that_holds_the_socket` | red until recipe edit |

---

## Wave 0 Requirements

- [x] `tests/test_pages/test_billing_pay_timeout.py`, `tests/test_services/test_payment_create_timeout.py`, `tests/test_services/test_yookassa_http_timeout.py` — PAY-03
- [x] `tests/test_pages/test_billing_price_floor.py`, `tests/test_services/test_price_floor_is_code_constant.py` — PAY-04
- [x] `tests/test_infra/test_web_has_no_docker_access.py`, `tests/test_pages/test_connect_workers_via_celery.py`, `tests/test_pages/test_account_delete_leaves_the_worker_to_idle.py`, additions to `tests/test_worker_tasks.py`, the autouse fixture `_worker_queue_is_closed_in_the_suite` in `tests/conftest.py` — OPS-01

---

## Manual-Only Verifications

| Behavior | Requirement | Why Manual | Test Instructions |
|----------|-------------|------------|-------------------|
| Production containers restarted with the new compose; connecting a WA/MAX account on the live stand brings the worker up via `celery-worker-default`; «Воркеры» shows state; `just prod-backfill-phones` works | OPS-01 / crit. 5 | Rollout of `docker-compose.prod.yml` = restart of production containers — the owner's deploy gate; real Docker + Celery end-to-end is not run in the suite | Owner: `just prod-deploy`, then connect a test account, open «Воркеры», run `just prod-backfill-phones` and `just prod-backfill-phones --wake`; confirm `docker inspect web-broadcaster --format '{{json .Config.Env}}'` carries no `DOCKER_HOST` (RESEARCH A4 — the compose rule cannot see `.env`) |
| A real hanging YooKassa connection on the live stand | PAY-03 | The suite uses a hanging fake SDK; a real network hang is not reproducible in CI | Optional, owner's choice at UAT |

---

## Execution Evidence

Wave 2 passed 6,554 tests and skipped 2. Wave 3 passed 6,588 tests and skipped 2.
Both runs covered the full pytest collection, including prior-phase tests and the planning gates.
The build check passed after both waves. GSD found RED and GREEN commits for all six plans.

The targeted runs verified YooKassa response deadlines, cancellation, preserved webhook behavior,
Docker-free worker control, inherited Compose settings and the backfill recipe. Local Compose
rendering confirmed the service boundaries in both configurations.

## Validation Sign-Off

- [x] All tasks have `<automated>` verify or Wave 0 dependencies
- [x] Sampling continuity: no 3 consecutive tasks without automated verify
- [x] Wave 0 covers all MISSING references
- [x] No watch-mode flags
- [x] Feedback latency < 300s
- [x] `nyquist_compliant: true` set in frontmatter

**Approval:** automated validation passed. Live acceptance is tracked in the phase UAT.

GSD validated ten JUnit reports replayed from the historical RED commits for plans 22-02, 22-04, 22-05 and 22-06. Each reported an assertion failure on the intended behavior. The first Wave 3 suite exposed two PyYAML import census failures. After the parser was shared, the 56 targeted checks and the full rerun passed.

## Validation Audit 2026-12-13

| Metric | Count |
|---|---|
| Gaps found | 0 |
| Resolved | 0 |
| Escalated | 0 |

After the review repairs, the full run passed 6,597 tests, skipped 2, and found three failures in the money-perimeter scanner. The test-only scanner update covers worker-control delegation and registered publication sites. Its full 18-test module passed, including three added controls. The final union is 6,603 passing tests and 2 skipped. The targeted regression and tracking run passed 30 tests.
