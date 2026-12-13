---
status: complete
phase: 22-nadezhnost-oplaty-i-servera
source: [22-VERIFICATION.md]
started: 2026-12-13T10:07:52.632Z
updated: 2026-12-13T16:07:10.374Z
checks_declared: 6
---

## Current Test

[testing complete]

## Tests

### 1. Owner rollout. Compare the effective deployed Compose and running webhook-serving web container with the checked-in and locally rendered configuration. Bring the matching celery-worker-default image up before or with web.
expected: |
  The running web container has no Docker or runtime socket, ancestor bind mount, DOCKER_HOST, privileged host configuration, or Docker proxy path. The default Celery worker has the intended socket and task registrations. Web health and webhook routing are intact.
result: pass
evidence: |
  Read-only production check on 2026-12-13. Live mounts, environment, commands, and privilege settings for web and the default worker matched the production Compose render. The stored service hashes for web and the default worker differed from the current render. The live web had no mounts, Docker endpoint variables, runtime sockets, or host privileges. The application network showed no Docker proxy service and the host had no listener on Docker's standard TCP ports.
  Compose created web and the default worker in the same rollout with the same image. As planned, the default worker started 21 seconds after web once web was healthy, alongside nginx. The worker consumed the default queue, Docker answered its socket ping, and Celery confirmed registration of both start and both group sync tasks.
  The public HTTPS /health returned 200. A GET to /api/billing/webhook returned 405 with Allow: POST through nginx and directly from web. The probe sent no payment event.
  Separate operational observation. Docker marks nginx unhealthy because its localhost probe selects ::1 while nginx listens on IPv4. The IPv4 listener redirected to HTTPS and the public HTTPS probes reached the app.

### 2. Use test WhatsApp and MAX accounts to connect or reconnect, check startup and status polling, then exercise direct group sync and its retry.
expected: |
  The correct worker starts through Celery, reports status and supplies QR and session data. Group sync and retry update the account and group state, including deferred retry when a worker first needs to start.
result: pass
evidence: |
  Test accounts WhatsApp 87 and MAX 89 reconnected with their stored sessions. Both status and QR endpoints reported connected, with no QR needed. The MAX sync form returned HTTP 204. Both live group adapters and the shared sync service recorded fresh results, and warm and deferred cold retries completed through Celery, leaving both accounts active with no sync error and counts of 27 and 6 respectively. Live retry probes and the direct WhatsApp probe used the underlying application services. The existing connect and sync route tests also passed, 55 total.

### 3. On the approved live stand, include overlapping same-account WA and MAX status/start requests during cold start (22-03 backstop, reason insufficient_spec).
expected: |
  Each account converges on one healthy worker and its status polling can complete. Observe named timeouts and recovery if shared default-queue capacity is exhausted.
result: pass
evidence: |
  After confirming no active schedules or queued messages for the test accounts, stopped only their two worker containers. Started two concurrent web-service readiness calls per channel against real Celery and Docker. All four requested startup and reported connected in 2.34–2.37 seconds. Docker and the Celery log showed one new worker and reuse by the other task for each account. No capacity timeout occurred in this run.

### 4. Open the admin «Воркеры» section and use its restart action on test workers. Delete test accounts and observe worker idle shutdown and cleanup.
expected: |
  Worker rows track live Redis state, the admin action targets the account's channel, and an idle worker exits after its configured 300-second threshold and is swept.
result: pass
evidence: |
  The live dashboard data builder showed both test workers online with empty queues. The restart service returned the correct channel endpoint for each account through Celery. Six admin route tests passed.
  With the owner's explicit approval, used the production account deletion service for WhatsApp 87 and MAX 89 at 15:43:31 UTC on 2026-12-13. Both account rows and their dependent group rows were removed. Neither account had a linked schedule. Both workers still answered after account removal, with 300-second idle settings, empty queues and live Redis heartbeats. MAX's worker was healthy and returned a pending QR at this startup.
  Docker recorded clean exits 304 seconds after start for WhatsApp and 303 seconds for MAX. The default Celery worker swept both exited containers at 15:47:46 UTC, and neither reappeared.

### 5. Where applicable, run the owner-approved production phone backfill normally and with --wake on test accounts and run the group collector on a bounded test scope.
expected: |
  Both recipes run inside celery-worker-default. Normal backfill polls running workers, --wake can start an eligible stopped worker, and the collector reads worker group data.
result: pass
acceptance: On 2026-12-13 the owner explicitly accepted the isolated backfill results and directed that this checkpoint be marked passed.
evidence: |
  Before the test accounts were deleted, the production collector ran in dry-run mode scoped to WhatsApp account 87 and read details for all 27 groups with zero errors. The production backfill dry runs scoped to accounts 87 and 89 each reported zero candidates. The local deletion, idle and backfill suites passed all 163 cases combined.
  An isolated test created four synthetic active accounts in SQLite. The real backfill code used local HTTP worker doubles to poll status and persist the reported number for each channel in normal and wake modes. Both wake runs started, probed and stopped the worker double, and MAX waited for a connected status. No eligible account was available to exercise normal or wake backfill with a live messenger session in production.

### 6. Review the 23 plan prohibition entries against the evidence below and explicitly resolve any judgment items at the owner checkpoint.
expected: |
  Judgment on the declared payment, worker and deploy boundaries is recorded. Phase 23 owns the separate prohibition census and registry disposition.
result: pass
evidence: |
  Reviewed all 23 declarations against the six plans, source, live observations and the existing owner decisions in 22-CONTEXT.md and 22-DISCUSSION-LOG.md. The new isolated regression run passed all 871 tests across the 29 modules listed in 22-VERIFICATION.md.
  Plans 22-01 and 22-02 (8 declarations). Checked the fixed price floor, startup and webhook behavior, fixed payment refusal, fresh idempotency keys, no second provider call on timeout or cancellation, successful payment persistence order and the dedicated executor with a caller deadline.
  Plans 22-03 and 22-04 (9 declarations). Checked fixed Celery task arguments, bounded waiting, the Docker-free web boundary, the worker-side lazy path, the closed test broker, admin origin and stored-channel checks, the existing failure notice, threaded result waiting and worker idle cleanup. The admin Docker AST rule's executable body matches its pre-phase counterpart.
  Plans 22-05 and 22-06 (6 declarations). Checked deployment scope, socket ownership, current and baseline Compose behavior, no added YAML dependency, retry queueing without a ready worker and unchanged HTMX declaration counts (81 and 193). The owner-directed live acceptance ran after implementation and did not rebuild or deploy the production services.
  The existing decisions remain the basis of acceptance. Shared Celery queue capacity and the lifetime of a stalled synchronous SDK thread remain the deferred limits recorded as CR-04 and CR-08. Phase 23 owns registry classification and disposition.

The tables below summarize the acceptance evidence recorded in the six tests above.

## Проверка 1 — Deployed web and default worker

### Отметка о закрытии проверки 1

| Date | Stand | Recorded observation |
|---|---|---|
| 2026-12-13 | Production Compose rollout | The running web had no mounts, Docker endpoint variables, runtime sockets, or host privileges. The default worker answered the Docker socket ping and registered both start tasks and both group sync tasks. Public health returned 200 and the webhook returned 405 for GET both through nginx and directly. |

## Проверка 2 — Messenger worker startup and group sync

### Отметка о закрытии проверки 2

| Date | Stand | Recorded observation |
|---|---|---|
| 2026-12-13 | Production test accounts and local route tests | WhatsApp and MAX reconnected with stored sessions. The MAX sync form returned 204. Both adapters refreshed the groups and warm and deferred cold retries completed through Celery. All 55 route tests passed. |

## Проверка 3 — Concurrent same-account startup

### Отметка о закрытии проверки 3

| Date | Stand | Recorded observation |
|---|---|---|
| 2026-12-13 | Production test accounts | Two concurrent cold-start requests per channel all reported connected in 2.34–2.37 seconds. Logs showed one new worker per account and reuse by the other request. |

## Проверка 4 — Admin action and idle worker cleanup

### Отметка о закрытии проверки 4

| Date | Stand | Recorded observation |
|---|---|---|
| 2026-12-13 | Production test accounts | The admin action targeted the correct channel through Celery. After the approved account deletions, both idle workers exited after 304 seconds and the default worker swept both. |

## Проверка 5 — Group collection and phone backfill

### Отметка о закрытии проверки 5

| Date | Stand | Recorded observation |
|---|---|---|
| 2026-12-13 | Production dry runs and owner-accepted isolated backfill | The live collector read all 27 scoped groups with zero errors. The live backfill had zero eligible candidates. In isolation, normal and wake runs persisted the reported numbers. Both wake runs started, probed and stopped the worker double. The owner accepted the isolated evidence for this checkpoint. |

## Проверка 6 — Prohibitions in the six plans

### Отметка о закрытии проверки 6

| Date | Stand | Recorded observation |
|---|---|---|
| 2026-12-13 | Plan, source and verification review | The review accounted for all 23 declarations against source, live observations and existing owner decisions. The isolated regression run passed all 871 tests across the 29 modules listed in 22-VERIFICATION.md. |

## Summary

total: 6
passed: 6
issues: 0
pending: 0
skipped: 0
blocked: 0

## Gaps
