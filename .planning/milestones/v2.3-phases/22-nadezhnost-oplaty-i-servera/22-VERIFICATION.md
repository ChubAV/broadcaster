---
phase: 22-nadezhnost-oplaty-i-servera
verified: 2026-12-13T10:05:22Z
status: passed
score: 13/14 must-haves verified
covered_files: [
  ".planning/milestones/v2.3-phases/22-nadezhnost-oplaty-i-servera/22-01-PLAN.md",
  ".planning/milestones/v2.3-phases/22-nadezhnost-oplaty-i-servera/22-01-SUMMARY.md",
  ".planning/milestones/v2.3-phases/22-nadezhnost-oplaty-i-servera/22-02-PLAN.md",
  ".planning/milestones/v2.3-phases/22-nadezhnost-oplaty-i-servera/22-02-SUMMARY.md",
  ".planning/milestones/v2.3-phases/22-nadezhnost-oplaty-i-servera/22-03-PLAN.md",
  ".planning/milestones/v2.3-phases/22-nadezhnost-oplaty-i-servera/22-03-SUMMARY.md",
  ".planning/milestones/v2.3-phases/22-nadezhnost-oplaty-i-servera/22-04-PLAN.md",
  ".planning/milestones/v2.3-phases/22-nadezhnost-oplaty-i-servera/22-04-SUMMARY.md",
  ".planning/milestones/v2.3-phases/22-nadezhnost-oplaty-i-servera/22-05-PLAN.md",
  ".planning/milestones/v2.3-phases/22-nadezhnost-oplaty-i-servera/22-05-SUMMARY.md",
  ".planning/milestones/v2.3-phases/22-nadezhnost-oplaty-i-servera/22-06-PLAN.md",
  ".planning/milestones/v2.3-phases/22-nadezhnost-oplaty-i-servera/22-06-SUMMARY.md",
  "app/config.py",
  "app/main.py",
  "app/messengers/max.py",
  "app/messengers/whatsapp.py",
  "app/models/payment.py",
  "app/pages/accounts.py",
  "app/pages/admin.py",
  "app/pages/billing.py",
  "app/pages/notices.py",
  "app/routes/billing.py",
  "app/services/max_container_manager.py",
  "app/services/messenger_factory.py",
  "app/services/ops_state.py",
  "app/services/payment_service.py",
  "app/services/wa_container_manager.py",
  "app/services/worker_control.py",
  "app/worker/celery_app.py",
  "app/worker/tasks.py",
  "docker-compose.prod.yml",
  "docker-compose.yml",
  "justfile",
  "max_worker/main.py",
  "scripts/backfill_account_phones.py",
  "scripts/collect_group_info.py",
  "tests/conftest.py",
  "tests/test_config.py",
  "tests/test_infra/test_web_has_no_docker_access.py",
  "tests/test_infra/test_web_service_is_single_process.py",
  "tests/test_max_container_manager.py",
  "tests/test_pages/test_account_delete_leaves_the_worker_to_idle.py",
  "tests/test_pages/test_admin_panel.py",
  "tests/test_pages/test_billing_pay_timeout.py",
  "tests/test_pages/test_billing_payment_errors.py",
  "tests/test_pages/test_billing_price_floor.py",
  "tests/test_pages/test_confirm_delete_transport.py",
  "tests/test_pages/test_connect_phone_capture.py",
  "tests/test_pages/test_connect_workers_via_celery.py",
  "tests/test_pages/test_htmx_post_pairs.py",
  "tests/test_pages/test_htmx_preserved.py",
  "tests/test_pages/test_https_asset_scheme.py",
  "tests/test_pages/test_hx_location_destinations.py",
  "tests/test_pages/test_max_connect_transport.py",
  "tests/test_pages/test_money_perimeter_gate.py",
  "tests/test_routes/test_sync_groups.py",
  "tests/test_routes/test_wa_sync_status.py",
  "tests/test_scripts/test_backfill_account_phones.py",
  "tests/test_services/test_payment_create_timeout.py",
  "tests/test_services/test_payment_intent_cap.py",
  "tests/test_services/test_payment_service.py",
  "tests/test_services/test_price_floor_is_code_constant.py",
  "tests/test_services/test_yookassa_http_timeout.py",
  "tests/test_wa_container_manager.py",
  "tests/test_worker/test_tasks.py",
  "tests/test_worker_tasks.py",
  "wa_worker/index.js"
]
covered_digest: "v4:sha256:bd57a7152f0bb71661cd3215a938c3f394804e3d85b028f24ae84ce7a21d059f"
behavior_unverified: 0
overrides_applied: 0
decision_coverage:
  honored: 8
  total: 8
  not_honored: []
human_verification:
  - test: "Owner rollout. Compare the effective deployed Compose and running webhook-serving web container with the checked-in and locally rendered configuration. Bring the matching celery-worker-default image up before or with web."
    expected: "The running web container has no Docker or runtime socket, ancestor bind mount, DOCKER_HOST, privileged host configuration, or Docker proxy path. The default Celery worker has the intended socket and task registrations. Web health and webhook routing are intact."
    why_human: "Local rendering and the repository guard cannot inspect the deployed environment, live mounts or overrides."
  - test: "Use test WhatsApp and MAX accounts to connect or reconnect, check startup and status polling, then exercise direct group sync and its retry."
    expected: "The correct worker starts through Celery, reports status and supplies QR and session data. Group sync and retry update the account and group state, including deferred retry when a worker first needs to start."
    why_human: "The route and task tests double Docker, broker and bridge HTTP. The live path includes daemon, network, worker image and messenger session behavior."
  - test: "On the approved live stand, include overlapping same-account WA and MAX status/start requests during cold start (22-03 backstop, reason insufficient_spec)."
    expected: "Each account converges on one healthy worker and its status polling can complete. Observe named timeouts and recovery if shared default-queue capacity is exhausted."
    why_human: "The tests prove task routing, individual starts and bounded refusals. They supply no held-out or real-Docker evidence for overlapping starts."
  - test: "Open the admin «Воркеры» section and use its restart action on test workers. Delete test accounts and observe worker idle shutdown and cleanup."
    expected: "Worker rows track live Redis state, the admin action targets the account's channel, and an idle worker exits after its configured 300-second threshold and is swept."
    why_human: "Local coverage exercises the admin and deletion entry points and pins the worker watchdog and sweep. Real timing and Docker cleanup await the deployed system."
  - test: "Where applicable, run the owner-approved production phone backfill normally and with --wake on test accounts and run the group collector on a bounded test scope."
    expected: "Both recipes run inside celery-worker-default. Normal backfill polls running workers, --wake can start an eligible stopped worker, and the collector reads worker group data."
    why_human: "Dry runs establish the recipe targets and arguments. Only a live run sees the deployed images, daemon and eligible accounts."
  - test: "Review the 23 plan prohibition entries against the evidence below and explicitly resolve any judgment items at the owner checkpoint."
    expected: "Judgment on the declared payment, worker and deploy boundaries is recorded. Phase 23 owns the separate prohibition census and registry disposition."
    why_human: "The phase plans carry flagged-unverified entries with no explicit verification tier. The source and test assessment below is non-authoritative for owner resolution."
---

# Phase 22: Надёжность оплаты и сервера — verification report

**Phase goal** — зависшая ЮKassa не останавливает приложение, неправдоподобная цена подписки не раздаёт доступ на десятилетия молча, а процесс, принимающий уведомления об оплате, не держит root-эквивалентного доступа к Docker хоста — и при этом подключение и управление воркерами WhatsApp и MAX работает как прежде.

**Status** — `human_needed`
**Mode** — initial verification
**Product revision** — `590160a1`, with the test-only perimeter change `98962efa`

## Goal achievement

### Roadmap success criteria

| # | Truth | Status | Evidence |
|---|---|---|---|
| 1 | With a hanging YooKassa payment, `/health` and another user's billing page respond promptly in one process. The payer sees the fixed payment refusal when the deadline expires. | VERIFIED | Same-loop ASGI tests in `tests/test_pages/test_billing_pay_timeout.py:113` and `:239` use a blocked SDK double, time the unrelated requests from the common start, and assert the payer's `payment_failed` redirect. The product invokes the SDK via the dedicated executor with a 15-second deadline. Production Compose renders one Uvicorn process. |
| 2 | Timeout records the intent's outcome and frees the one-open-intent cap for a new attempt. | VERIFIED | `app/services/payment_service.py:588` commits expiry before the request session closes. The timeout branch logs the same idempotency key it sent to the SDK. The retry test at `tests/test_pages/test_billing_pay_timeout.py:157` asserts committed `expired` and null remote ID, then a new `pending` row with its own remote ID. |
| 3 | Implausibly low prices are reported and declined. Existing paid entitlement keeps its full duration. | VERIFIED | The `0.05` route test checks the fixed refusal, error event and amount/floor fields, zero SDK calls and no payment row. The webhook test for a previously created `0.05` payment checks actual subscription issuance for the full paid month. |
| 4 | Production Compose removes root-equivalent Docker access from webhook-serving `web` and the machine rule detects its return. | VERIFIED | `docker-compose.prod.yml:91` and `docker-compose.yml:22` render with no mounts, `DOCKER_HOST`, or privileged mode on `web`; the worker retains the host socket. The real-file assertions and 15 adverse controls pass, including anchor, inherited mount, daemon environment and host privilege settings. Actual deployed configuration awaits the owner check. |
| 5 | WA/MAX connect and reconnect start workers, deletion leads to shutdown, admin exposes worker state, and backfill polls running workers and supports `--wake`. | VERIFIED | Named tests exercise both channel starts and polls, admin state and channel dispatch, idle settings and sweep wiring, and polling/start/stop in backfill. The backfill and collector dry runs target `celery-worker-default`. End-to-end operation with deployed Docker and real sessions awaits the owner check. |

### Additional plan truths

| # | Plan | Truth | Status and evidence |
|---|---|---|---|
| 6 | 22-01 | The fixed 100 ₽ floor uses strict ASCII decimal input and checks the value before stale-intent cleanup or reservation. | VERIFIED. Price route tests cover both sides of the floor, malformed and oversized inputs, and a pre-existing stale intent. The code checks the stored field width before parsing, uses `Decimal`, and declares the floor in code. |
| 7 | 22-01 | Startup accepts implausible configuration. Billing uses the existing distinct refusal and keeps SDK, floor and configured price details out of the notice. | VERIFIED. Startup and price rule tests cover `Settings`, the app and `/health`. The route catches a distinct `ImplausiblePriceError`. The known billing reason-code test passes. |
| 8 | 22-02 | Cancellation and timeout release reservations, queued work is dropped on timeout, and late completion follows owner option Q1-A. | VERIFIED. The cancellation, cancellation during expiry commit, queued-call and late-result tests pass. The late result test waits for the specific SDK double and confirms an unknown remote ID grants no subscription. The existing webhook lookup can still credit an expired row with a matching stored ID. |
| 9 | 22-02 | SDK work runs in its own pool and uses per-attempt connect/read timeouts. Successful SDK and package persistence ordering is preserved. | VERIFIED. Dedicated-thread and real SDK session adapter tests pass with a request transport double. The new timeout handler sits before successful identifier assignment and commit, and packages remain SDK-first. |
| 10 | 22-03 | Start tasks use fixed channel mappings and integer IDs. Web readiness/publication is bounded and the test suite blocks real broker publication. | VERIFIED. Both route tracers, endpoint and registration parity, task argument and dispatch tests, readiness and publication deadline tests, and the closed-broker test pass. Thin tasks use the managers' fixed settings. The Docker and worker-task imports are absent from the control module. |
| 11 | 22-04 | Admin restart dispatches the stored account channel and preserves origin and authorization checks, existing failure notice, and Redis status. | VERIFIED. Named admin tests exercise the worker status fragment and both channel-specific restart calls, source and role rejection, and the AST invariant. The result cleanup test shows publication, get and destruction in one non-event-loop thread. The production boundary is independently checked with a fresh import subprocess. |
| 12 | 22-06 | WA/MAX direct sync and retry use the delegated worker URL; failed readiness leaves groups intact and deferred retry starts fresh sync. | VERIFIED. Eight messenger constructions in the affected handlers use `bridge_url=` from seven readiness calls. Both channels' direct and deferred paths assert the actual HTTP request or task and resulting state. Tests cover release of the in-process slot, preservation of groups, fallback acknowledgement, and a retryable state after failed publication. |
| 13 | All six | Cross-cutting gates retain their contracts, and the deployment recipe change and owner boundary are wired. | VERIFIED. HTMX pair declarations remain 81 and 193, and diffs in the pair and group-route rules change the test setup. The product run and repaired money-perimeter module cover the planned gates. The recipe tests and local Compose renders support the owner rollout recorded in validation. |
| 14 | 22-03 | Overlapping start tasks for one account are safe on a real Docker daemon. | UNCERTAIN — `insufficient_spec`. The plan marks this `verification: backstop`. The managers reuse a running container, but lookup and creation are separate operations and the two managers handle a create conflict differently. The named tests use test doubles and the owner must observe the deployed concurrency path. |

**Score** — all five roadmap criteria verified at repository level. Eight additional grouped plan truths verified and one held-out concurrency claim awaits human evidence. There are no failed truths and no accepted overrides.

### Required artifacts and key links

| Plan | Artifacts | Wiring and data flow |
|---|---|---|
| 22-01 | 4/4 | Form route → price guard → fixed notice and error log. The configured string is used for plausibility and checkout. Webhook data is matched to a real DB payment row and follows the independent crediting path. |
| 22-02 | 4/4 | Billing → service → dedicated SDK future and adapter. The returned SDK URL becomes the success redirect. On timeout the local reservation stays in the payment journal with a committed named state. |
| 22-03 | 5/5 | Connect/status → `ensure_worker` → HTTP readiness and Celery publication → registered channel task → Docker manager. The explicit URL reaches the adapter, and its reply supplies real QR, status and phone data. |
| 22-04 | 4/4 | Admin reads DB account rows and Redis heartbeat/queue values through `worker_liveness`. Restart publishes and waits for the selected channel task. Deletion removes the account and the worker watchdog plus Celery sweep deliver idle cleanup. |
| 22-05 | 3/3 | Webhook route is included in the FastAPI web app. Merged Compose makes the default queue worker the Docker owner for WA/MAX operations and both maintenance recipes. |
| 22-06 | 2/2 | Direct sync uses live `get_groups` values via the explicit endpoint and applies the group update. Retry → `enqueue_group_sync` → named task → retry acknowledgement and group polling → persisted account/group outcome. |

Canonical artifact probe results total 22/22. Canonical key-link checks matched 14/15 textual patterns. The exception is 22-03's inline `send_task(WORKER_START_TASKS[channel]…)` regex. The live source passes the mapped name from `_request_start` to `_publish_without_result` before calling `send_task` in the publishing thread. Both connect tracers assert the dispatched task and account ID, and the task-name test confirms registration. All 15 links are wired.

### Behavioral spot-checks and probes

Selectors below were run with `PYTHONDONTWRITEBYTECODE=1 uv run --no-sync pytest -p no:cacheprovider -q`. Parameterized cases were exercised in their normal test collection.

| Behavior | Independently run witness | Result |
|---|---|---|
| Same-loop latency, payer refusal and clean retry | The three tests in `tests/test_pages/test_billing_pay_timeout.py`, selected by name | 3 passed |
| Cancellation, journal, late success, pool behavior, adapter, price wiring and startup | `test_payment_create_timeout.py`, `test_yookassa_http_timeout.py`, `test_price_floor_is_code_constant.py` and `test_the_app_starts_with_an_implausible_price` | 18 passed |
| Price refusal, floor and copy | `test_billing_price_floor.py` and `test_the_reason_codes_of_the_handlers_are_exactly_the_known_set` | 35 passed |
| Existing payment and timeout repair | `test_a_webhook_for_an_implausible_amount_still_credits_the_month`, `test_cancellation_during_timeout_cleanup_still_expires_the_reserve` and `test_a_late_success_writes_nothing_and_an_unknown_webhook_credits_nothing` with the price tracer | 4 passed |
| WA/MAX start, poll, task shape and bounded refusal | `test_tracer_connecting_whatsapp_brings_the_worker_up_through_the_queue`, both channel status polls, `test_starting_a_max_connection_brings_the_worker_up_through_the_queue`, the worker-deadline, closed-queue and matching task/endpoint checks | Passed |
| Worker error recovery and live admin data plumbing | Both channel direct sync, deferred retry and publishing failure tests, `test_deferred_retry_starts_fresh_sync_before_polling`, both admin channel restarts, same-thread cleanup and the state fragment test | Passed |
| Web isolation and idle lifecycle | Real Compose rule, 15 adverse controls, missing web and socket-owner controls, single-process gate, fresh-process import probe and deletion/idle rules | Passed |
| Compose and maintenance recipes | `docker compose -f docker-compose.prod.yml config --format json`, corresponding dev render using `docker-compose.yml`, `just --dry-run prod-backfill-phones --account-id 7 --wake` and `just --dry-run prod-collect-group-info --limit 1` | Both renders and recipes passed. Named backfill tests confirmed normal running-worker polling and wake/start/stop behavior. |
| Perimeter regression | `tests/test_pages/test_money_perimeter_gate.py` | 18 passed, including three added controls. |

The explicit fresh-interpreter Docker import probe ran through its pytest entry point. Plans declare no standalone shell probe for Phase 22. The active tests assert timing, DB transitions, payloads, real wiring, and recorded failure reasons. Scanner controls modify fixture input and check the independent predicate. The reviewed requirement tests showed no disabled or circular witness.

The recorded full-suite run at `590160a1` reported 6,597 passing, 2 skipped and three failures in the perimeter scanner. Git confirms `98962efa` changed only that test module. The repaired module passes, and the reported union is 6,603 passing, 2 skipped. The count combines the product run with the repaired module; the verifier repeated targeted tests only. Earlier wave results and the final GSD TDD gate (six plans, zero violations) are supporting context. See [validation](22-VALIDATION.md).

### Requirements and decisions

| Requirement | Plans | Repository status | Evidence |
|---|---|---|---|
| PAY-03 | 22-02 | SATISFIED | Roadmap criteria 1–2 and plan truths 8–9. |
| PAY-04 | 22-01 | SATISFIED | Roadmap criterion 3 and plan truths 6–7. |
| OPS-01 | 22-03, 22-04, 22-05, 22-06 | SATISFIED for source and local checks, live acceptance pending | Roadmap criteria 4–5 and plan truths 10–14. |

There are no orphaned Phase 22 requirement IDs. The decision coverage gate found 8/8 trackable decisions honored. The owner selected Q1-A for a late SDK result whose checkout URL was never delivered. The implementation records the idempotency key for reconciliation and creates a fresh key for a new attempt.

### Prohibitions

**Unverified prohibitions — owner review recommended.** The 23 plan declarations remain flagged in their plan frontmatter. This assessment supplies source and test evidence for the owner checkpoint. Phase 23 explicitly takes the prohibition registry classification and disposition.

| Plan | Count | Review evidence |
|---|---:|---|
| 22-01 | 4 | Startup and webhook tests, code-only threshold and fixed notice. |
| 22-02 | 4 | Fresh local key, no follow-up SDK call, success persistence ordering and dedicated executor. |
| 22-03 | 5 | Fixed task parameters, asynchronous readiness, Docker-free web imports, retained worker-side lazy adapter behavior and closed broker fixture. |
| 22-04 | 4 | Same admin AST assertion, fixed notice, origin and stored-channel checks, idle deletion and threaded result handling. |
| 22-05 | 4 | Local render and recipe dry-runs, scoped Docker guard, retained single-process Uvicorn contract and reused YAML parser. |
| 22-06 | 2 | Named retry path with unavailable worker and unchanged existing HTMX pair counts and assertions. |

### Anti-patterns and residual limits

The modified implementation and tests have no unresolved debt marker or goal-blocking stub. Review fixes are visible in the code and tests. The collector moved beside backfill, result cleanup stays in the publishing thread, Redis I/O and web queue wait have deadlines, retry failures leave a retryable account, deferred sync calls the bridge anew, expiry waits for a successful commit under cancellation, and the price guard checks the persisted width. The updated money-perimeter scanner now recognizes delegated publications and retains negative controls. See [review disposition](22-REVIEW-DISPOSITION.md).

| Finding | Severity | Effect on verification |
|---|---|---|
| CR-04 | Warning | The two default Celery slots can both be occupied by group polling. A cold start or admin action can then reach its deadline despite a healthy broker. Expiry bounds delayed starts and stale group tasks check account state. The roadmap and D-08 acceptance path use the selected shared queue and its named refusal. Dedicated capacity would change that design. |
| CR-08 | Warning | A running synchronous SDK thread can outlive the 15-second caller deadline if DNS stalls or a response keeps delivering data. The per-attempt connect/read timeouts, isolated pool, queued-call cancellation and independently verified event-loop responsiveness satisfy the request and application deadlines. |
| Direct group-sync error copy | Info | The planned account-level generic notice is preserved. The underlying error is logged and tested for safe group preservation and slot release. |

### Human verification required

The owner checks the deployed Docker boundary and the WA/MAX connection, status, startup, sync, retry, admin, idle lifecycle and maintenance workflows listed in the frontmatter. The real-Docker repeated-start backstop requires observation. A real hanging YooKassa connection is optional per the validation plan. Verification used local tests, Compose rendering, and recipe dry runs. No production service operations were performed.
