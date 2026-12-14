---
phase: 22-nadezhnost-oplaty-i-servera
reviewed: 2026-12-13T09:37:43Z
depth: standard
files_reviewed: 33
files_reviewed_list:
  - app/pages/accounts.py
  - app/pages/admin.py
  - app/pages/billing.py
  - app/services/payment_service.py
  - app/services/worker_control.py
  - app/worker/tasks.py
  - docker-compose.prod.yml
  - docker-compose.yml
  - justfile
  - scripts/backfill_account_phones.py
  - tests/conftest.py
  - tests/test_config.py
  - tests/test_infra/test_web_has_no_docker_access.py
  - tests/test_pages/test_account_delete_leaves_the_worker_to_idle.py
  - tests/test_pages/test_admin_panel.py
  - tests/test_pages/test_billing_pay_timeout.py
  - tests/test_pages/test_billing_price_floor.py
  - tests/test_pages/test_confirm_delete_transport.py
  - tests/test_pages/test_connect_phone_capture.py
  - tests/test_pages/test_connect_workers_via_celery.py
  - tests/test_pages/test_htmx_post_pairs.py
  - tests/test_pages/test_htmx_preserved.py
  - tests/test_pages/test_https_asset_scheme.py
  - tests/test_pages/test_hx_location_destinations.py
  - tests/test_pages/test_max_connect_transport.py
  - tests/test_routes/test_sync_groups.py
  - tests/test_routes/test_wa_sync_status.py
  - tests/test_scripts/test_backfill_account_phones.py
  - tests/test_services/test_payment_create_timeout.py
  - tests/test_services/test_payment_service.py
  - tests/test_services/test_price_floor_is_code_constant.py
  - tests/test_services/test_yookassa_http_timeout.py
  - tests/test_worker_tasks.py
findings:
  critical: 9
  warning: 3
  info: 0
  total: 12
  necessity: 1
status: issues_found
---

# Phase 22 Code Review Report

**Reviewed:** 2026-12-13T09:37:43Z
**Depth:** standard
**Files Reviewed:** 33
**Status:** issues_found

## Summary

The review covered payment creation, WhatsApp and MAX worker control, account synchronization, and both checked-in Compose files. The production group collector still requires the removed Docker socket. Redis result cleanup can block the web event loop, and worker starts can time out while both default Celery processes are polling group syncs. Payment cancellation can leave a committed reservation pending during timeout cleanup.

The review used static source and isolated checks with in-memory Celery, mocked Redis and a mocked payment SDK. The owner-approved handling of YooKassa results received after checkout times out and the two-file scope of the Compose guard were treated as requirements. Live deployment checks remain part of owner acceptance.

## Narrative Findings (AI reviewer)

## Critical Issues

### CR-01: The production group collector still needs Docker inside web

**Severity:** BLOCKER
**File:** `justfile:165-167`
**Issue:** `prod-collect-group-info` still executes in `web`, which loses the Docker socket at `docker-compose.prod.yml:103-109`. The collector uses `create_messenger` and calls `check_connection` before collecting each account (`scripts/collect_group_info.py:90-108`). The WhatsApp adapter constructs its URL through `ensure_wa_container`, which queries Docker even when an endpoint is cached (`app/messengers/whatsapp.py:25-42,74-84`). After rollout, eligible WhatsApp accounts will be reported offline and skipped even when their workers are running. MAX accounts also fail when their workers need to be started. The command can finish successfully with the groups uncollected.
**Fix:** Run the production collector in `celery-worker-default`, following the phone backfill recipe, and verify both production recipe targets with dry-run assertions.

### CR-02: Redis result cleanup runs on the web event loop

**Severity:** BLOCKER
**File:** `app/services/worker_control.py:126-131,200-218`
**Issue:** The production Celery app uses a Redis result backend (`app/worker/celery_app.py:60-63`). Celery subscribes to the result channel inside `send_task`. Dropping the returned `AsyncResult` in the coroutine invokes its destructor, which calls the Redis backend's synchronous unsubscribe and reconnect path. An isolated check with the installed Celery and a mocked Redis Pub/Sub recorded subscription on an AnyIO worker thread and unsubscribe on `MainThread`. During a Redis failure that cleanup can stall every request on the single web event loop. The admin path also passes the same result and its thread-local backend between two separate thread-pool jobs, allowing one thread to use the Redis Pub/Sub object while another thread polls it.
**Fix:** Keep result creation, waiting and cleanup inside one synchronous function executed on one worker thread. Ignore results for starts that do not use them, and dispose of the returned object inside the thread before returning. Verify that mocked Redis backend calls stay off the event loop on both paths.

### CR-03: Worker-control deadlines exclude task publication and Redis operations

**Severity:** BLOCKER
**File:** `app/services/worker_control.py:126-160,200-210`
**Issue:** Both entry points await synchronous `send_task` without a deadline. `ensure_worker` starts its 30-second readiness timer after publication, and admin restart starts its 20-second result wait after publication. The app supplies no broker transport timeouts (`app/worker/celery_app.py:55-77`). The installed Kombu Redis transport defaults both socket timeout settings to `None`. The Redis result backend can also read task metadata or reconnect outside Celery's elapsed-time check for result polling. A connection that accepts traffic and stops responding can keep the HTTP request pending past either advertised deadline. A blocked-publisher test double confirmed that the readiness limit never starts during publication.
**Fix:** Use one request deadline that covers publication and waiting. Set bounded Redis connect, I/O and retry budgets on the relevant clients, carry the remaining time into readiness or result checks, and return a named worker failure if publication or result retrieval runs out of time.

### CR-04: Group polling can block every worker start

**Severity:** BLOCKER
**File:** `app/worker/tasks.py:499-500,529-583,665-691`
**Issue:** Both start tasks use the default queue, which production consumes with two processes (`app/worker/celery_app.py:73-77`, `docker-compose.prod.yml:133-138`). Each group-sync task can hold a process for 40 polls at 15-second intervals, plus time spent on each bridge request. Two ordinary syncs can occupy both processes, so a connection or restart that needs a fresh container fails its 20- or 30-second wait despite a responsive broker and Docker daemon. The queued starts have no expiration and only validate argument type, so a delayed start can also run after the account has been deleted or replaced. WhatsApp reconnect already deletes prior connecting rows (`app/pages/accounts.py:683-695`).
**Fix:** Serve short start tasks with capacity independent of group polling, or have the polling work release its execution slot between polls. Expire queued starts at the caller's deadline and confirm the account still exists with the requested channel before starting the container.

### CR-05: Failed publication leaves accounts stuck in syncing

**Severity:** BLOCKER
**File:** `app/pages/accounts.py:1168-1191`
**Issue:** The retry route suppresses every `WorkerUnavailable`, including `queue_unreachable`, commits `syncing`, and then synchronously publishes to the same broker without an error handler. If broker failure persists, the route returns 500 and the account remains `syncing` with no task to advance it. The retry button is only shown for `sync_failed` (`app/templates/accounts/partials/sync_status_card.html:108-125`). The WA and MAX connection status handlers also commit `syncing` before publishing (`app/pages/accounts.py:781-806,1056-1083`), leaving accounts stuck even though their handler catches the error. The retry regression test gives the fallback a successful queue fake, so it misses this failure.
**Fix:** Publish asynchronously through a bounded queue interface. Use a recoverable handoff between the account state and task publication, such as a transactional outbox, or restore a retryable failure state on confirmed publication failure. Test the response and persisted account status when publication fails.

### CR-06: The retry fallback only polls the previous sync

**Severity:** BLOCKER
**File:** `app/pages/accounts.py:1168-1188`
**Issue:** When readiness fails, the new fallback skips the bridge's `retry-sync` call and queues the ordinary status-polling task. That task only calls `get_sync_status` and exits on a bridge response of `failed` (`app/worker/tasks.py:529-535,570-580`). If an existing session becomes reachable again with its last failed state, the WA and MAX GET endpoints return that state and the account immediately goes back to `sync_failed`. Fresh synchronization of an existing failed session is triggered by the POST endpoints (`wa_worker/index.js:796-846`, `max_worker/main.py:1087-1133`). The same result can occur when the bridge rejects the POST, because the handler ignores the messenger's returned error.
**Fix:** Have the queued retry explicitly start a new bridge sync after obtaining a reachable worker. Check the bridge acknowledgement before switching to ordinary status polling and surface a retryable failure if the bridge refuses.

### CR-07: Cancellation during timeout cleanup leaves the payment cap occupied

**Severity:** BLOCKER
**File:** `app/services/payment_service.py:899-928`
**Issue:** The reservation is committed before the SDK call (`app/services/payment_service.py:585-586`). The timeout handler commits `expired` through an unprotected await. If the task is cancelled during that commit, Python propagates the cancellation out of the handler without entering its sibling `except asyncio.CancelledError` branch. A controlled SDK timeout and cancellation at the cleanup commit left the durable reservation pending in an isolated check. A cancelled transaction can therefore keep the partial unique index occupied until the 24-hour stale-intent threshold. The existing cancellation test targets the earlier SDK await.
**Fix:** Route timeout and cancellation through one expiry operation with a transaction that can complete safely during request cancellation. Keep request-session teardown from racing the cleanup, and test cancellation during the expiry commit with a fresh session reading the outcome.

### CR-08: Socket inactivity timeouts can leave the entire payment pool occupied

**Severity:** BLOCKER
**File:** `app/services/payment_service.py:149-163,894-898,1435-1451`
**Issue:** The 15-second wait cancels the caller's future, while already running SDK requests retain their threads. The adapter supplies a connect timeout and an idle read timeout per attempt and preserves the SDK's retries. The installed urllib3 timeout implementation measures the interval between reads and explicitly documents that DNS resolution can exceed the socket timeout. A blocked resolver or a response that continues delivering partial data can keep an SDK call running beyond the request deadline with no wall-clock bound. With eight such calls, later payments time out in the queue even after healthy upstream responses become available.
**Fix:** Use a cancellable transport or an isolated execution boundary with an enforceable wall-clock budget covering DNS, retries and the full response. Keep the existing reservation expiry and idempotency behavior, and test that a subsequent payment can run after slow in-flight calls reach their deadline.

### CR-09: The price check accepts strings PostgreSQL cannot store

**Severity:** BLOCKER
**File:** `app/services/payment_service.py:295-320,548-553`
**Issue:** The new price check allows an unbounded number of integer digits. It accepts a representation of an otherwise valid price padded with enough leading zeroes to exceed 50 characters. The service passes that original string to `Payment.amount_value`, which is `String(50)` (`app/models/payment.py:86-88`). PostgreSQL rejects the reservation before the SDK call and the page has no handler for that database error. The price tests use SQLite, which does not enforce the declared string length.
**Fix:** Enforce the persisted representation's length during the existing price check, or canonicalize price strings before persisting and sending them and verify that the canonical representation fits. Cover the oversized representation through the normal payment POST.

## Warnings

### WR-01: The Compose guard attributes unrelated donor settings to web

**Severity:** WARNING
**File:** `tests/test_infra/test_web_has_no_docker_access.py:208-216`
**Issue:** The `volumes_from` branch recursively applies every service-level check to the donor, including its environment, privileges, namespace mode, capabilities and devices. `volumes_from` shares mounts. A donor with a harmless volume and its own `DOCKER_HOST` or `privileged` setting can therefore fail the web-only guard even though web inherits only the harmless mount. The current controls place settings on web or on a service it does not reference.
**Fix:** Traverse donors to collect inherited mounts only, then evaluate the remaining settings on web itself. Add a control where web inherits a harmless volume from a donor with its own restricted setting.

### WR-02: The SDK test helper can return before earlier calls finish

**Severity:** WARNING
**File:** `tests/test_services/test_payment_create_timeout.py:124-133`
**Issue:** The helper submits a no-op and assumes completion proves all preceding work has finished. The executor has eight threads (`app/services/payment_service.py:163`). For cancellation and late-success tests, an idle thread can complete the no-op while the mock SDK is still returning on another thread. This lets the late-success test query the payment rows and run the webhook before the condition named by the test has occurred.
**Fix:** Give each controlled mock call a completion signal or retain its actual future. Wait for the specific call under test to finish before checking persisted state.

### WR-03: Impossible-state guard for non-finite prices

**Severity:** WARNING
**File:** `app/services/payment_service.py:312-320`
**Category:** necessity
**Issue:** The full match at line 314 only accepts ASCII digits and an optional fractional part. Every successful `Decimal` conversion of that shape is finite. Non-finite tokens exit at the format check, so the subsequent `is_finite()` predicate guards an impossible state within this function.
**Fix:** Compare the parsed value with the floor directly. Keep the existing end-to-end coverage for non-finite configuration values.

---

_Reviewer: gsd-code-reviewer_
