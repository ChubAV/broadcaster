---
phase: "22"
slug: nadezhnost-oplaty-i-servera
status: verified
threats_open: 0
asvs_level: 1
created: "2026-12-13"
---

# Phase 22 Security Verification

## Trust Boundaries

| Boundary | Data and access |
| --- | --- |
| Web to YooKassa | Subscription amount, receipt details, idempotency key and the checkout result cross HTTPS. |
| Browser to web | Owner and administrator actions use the existing origin and authorization checks. |
| Web to Celery | Channel-specific worker tasks receive an integer account ID. The default worker owns Docker access. |
| Compose source to deployed services | The checked-in files and local render enforce the mount boundary. The owner verifies the deployed containers and environment. |

## Threat Register

| ID | Component | Severity | Disposition | Evidence | Status |
| --- | --- | --- | --- | --- | --- |
| T-22-01 | `create_payment`, подписочная ветка | high | mitigate | Subscription price check before creating a payment. test_tracer_an_implausible_price_takes_no_money. | closed |
| T-22-02 | `create_payment` | medium | mitigate | subscription_price_implausible records the configured price and code floor. Billing price floor tests. | closed |
| T-22-03 | порядок «проверка → уборка → резерв → SDK» | medium | mitigate | Suspicious prices return before cleanup and reservation. test_the_refusal_leaves_a_stale_intent_of_the_person_untouched. | closed |
| T-22-04 | ветка `except ImplausiblePriceError` | low | mitigate | PAYMENT_DISABLED maps to the fixed notice. Billing tests assert the configured price and floor stay out of the notice. | closed |
| T-22-05 | `handle_webhook` | high | mitigate | Webhook credits existing payments independently of the floor. test_a_webhook_for_an_implausible_amount_still_credits_the_month. | closed |
| T-22-06 | порог 100 ₽ | low | accept | D-02 fixes the floor at 100 ₽. The owner accepted that a single-place error such as 300 ₽ remains undetected. | closed |
| T-22-07 | вызов `YooPayment.create` | high | mitigate | create_payment uses a dedicated executor and wait_for. The health tracer and unrelated billing page respond while the SDK waits. | closed |
| T-22-08 | `_YOOKASSA_EXECUTOR` | medium | mitigate | Queued futures expire and the SDK HTTPS adapter sets connection and read timeouts per attempt. Queue cancellation and adapter tests verify both controls. | closed |
| T-22-09 | `create_payment` | medium | mitigate | CancelledError expires the reserved row and shields the commit. test_a_cancelled_call_does_not_leave_a_pending_reserve. | closed |
| T-22-10 | ветка таймаута | medium | mitigate | payment_create_timeout logs the idempotency key and timeout. test_the_timeout_has_its_own_journal_event. | closed |
| T-22-11 | исход таймаута | low | accept | Owner decision Q1-A accepts a lost remote result before checkout URL delivery. The idempotency key allows reconciliation and the late result test covers the unknown webhook. | closed |
| T-22-12 | `PaymentCreationTimeout` | low | mitigate | PaymentCreationTimeout inherits PaymentCreationError and the page returns the fixed payment_failed notice. | closed |
| T-22-13 | `_install_yookassa_http_timeout` | medium | mitigate | Actual SDK get_session is exercised by test_yookassa_http_timeout.py and the lock file pins the SDK. | closed |
| T-22-14 | `accounts.py` → `bridge_url` → `ensure_*_container` | high | mitigate | WA and MAX connection and status routes use the worker-control address. Route tests assert Docker is not called. | closed |
| T-22-15 | `start_wa_worker`, `start_max_worker` | high | mitigate | start_wa_worker and start_max_worker accept only an integer ID and use fixed manager settings. Integer and manager dispatch tests. | closed |
| T-22-16 | `ensure_worker` | medium | mitigate | Health polls await HTTP asynchronously and Celery publication runs in a thread. test_waiting_for_a_worker_does_not_block_the_event_loop. | closed |
| T-22-17 | `ensure_worker` | medium | mitigate | ensure_worker reports timeout or queue failure with a reason. Dead executor and closed queue tests. | closed |
| T-22-18 | `_task_queue` и прямые `celery.send_task` / `.delay` / `.apply_async` в тестах | high | mitigate | Autouse test fixture closes the queue seam and blocks Celery.send_task against real brokers. test_the_suite_never_reaches_the_real_queue. | closed |
| T-22-19 | сообщение `WorkerUnavailable` | low | mitigate | WorkerUnavailable carries internal details to logs and routes render fixed notices. Worker-control and admin route tests. | closed |
| T-22-20 | опрос статуса | low | accept | Phase plan accepts repeat starts. Managers return the existing container endpoint and live queue load remains part of acceptance. | closed |
| T-22-21 | `admin_restart_worker` | high | mitigate | Admin restart uses worker_control.restart_worker_container, queues the task for the stored channel and never obtains Docker. Restart tests. | closed |
| T-22-22 | `admin_restart_worker` | medium | mitigate | Origin check runs first and the channel comes from the DB row. Admin foreign-origin and channel tests. | closed |
| T-22-23 | ожидание результата | medium | mitigate | Celery result waiting has a 20-second timeout and runs in a thread. The memory-broker test times out and preserves the existing notice. | closed |
| T-22-24 | ветка отказа | low | mitigate | The worker failure notice uses the closed notice registry. Admin test confirms socket paths stay out of the response. | closed |
| T-22-25 | ввозы `app/pages/admin.py` | medium | mitigate | Fresh-process probe loads the web entry point and confirms no Docker SDK or container-manager imports. Positive import control passes. | closed |
| T-22-26 | запись `worker_restart_failed` | low | mitigate | worker_restart_failed records queue_unreachable, executor_timeout, or start_failed. Admin failure tests. | closed |
| T-22-27 | `accounts_sync_groups` | low | accept | The plan accepts a readiness wait while the in-process sync slot is held. Failure handling releases the slot and preserves groups. | closed |
| T-22-28 | `docker-compose.prod.yml`, сервис `web` | high | mitigate | Both Compose files remove the web socket and retain it on celery-worker-default. Both rendered configs and Compose guard pass. | closed |
| T-22-29 | правило по compose | high | mitigate | Merged YAML checks volumes, inherited mounts, environment, privileges, host modes, capabilities and devices. All 15 controls pass. | closed |
| T-22-30 | граница правила | medium | accept | The Compose rule covers the two checked-in runtime files. The locally rendered env lacks DOCKER_HOST. Live environment and deployment overrides remain in the owner check. | closed |
| T-22-31 | порядок выката | low | accept | The owner controls rollout. Live container configuration and operation are recorded as required UAT. | closed |
| T-22-32 | `prod-backfill-phones` | low | accept | Backfill targets celery-worker-default, which retains the socket and the app image. Dry-run recipe and help checks pass. Live backfill remains in UAT. | closed |
| T-22-33 | удаление аккаунта, менеджеры, `manage_*_containers` | low | mitigate | Deleting a row does not access Docker or Celery. Both workers get a 300-second idle threshold, exit and are swept by Celery. Idle lifecycle tests. | closed |
| T-22-34 | `accounts_sync_groups`, `accounts_retry_sync` | high | mitigate | WA and MAX group sync and retry use explicit worker-control URLs. Four channel paths are exercised without Docker. | closed |
| T-22-35 | `accounts_retry_sync` | low | mitigate | On WorkerUnavailable, retry still stores syncing and enqueues sync. Both channels are covered. | closed |

## Accepted Risks

| Threat | Recorded decision |
| --- | --- |
| T-22-06 | Owner decision D-02. D-02 fixes the floor at 100 ₽. The owner accepted that a single-place error such as 300 ₽ remains undetected. |
| T-22-11 | Owner decision Q1-A. Owner decision Q1-A accepts a lost remote result before checkout URL delivery. The idempotency key allows reconciliation and the late result test covers the unknown webhook. |
| T-22-20 | Phase plan 22-03. Phase plan accepts repeat starts. Managers return the existing container endpoint and live queue load remains part of acceptance. |
| T-22-27 | Phase plan 22-06. The plan accepts a readiness wait while the in-process sync slot is held. Failure handling releases the slot and preserves groups. |
| T-22-30 | Phase plan 22-05 and research Q-K. The Compose rule covers the two checked-in runtime files. The locally rendered env lacks DOCKER_HOST. Live environment and deployment overrides remain in the owner check. |
| T-22-31 | Phase plan 22-05 and rollout decision D-07. The owner controls rollout. Live container configuration and operation are recorded as required UAT. |
| T-22-32 | Phase plan 22-05 and decision D-08. Backfill targets celery-worker-default, which retains the socket and the app image. Dry-run recipe and help checks pass. Live backfill remains in UAT. |

## Security Audit Trail

ASVS level 1 source and test evidence reviewed on 2026-12-13. All 35 registered threats have a disposition. High-severity open threats in the planned register count is zero.

The [review disposition](22-REVIEW-DISPOSITION.md) documents the remaining capacity limit of the shared Celery queue and the limits of per-attempt SDK socket timeouts.
