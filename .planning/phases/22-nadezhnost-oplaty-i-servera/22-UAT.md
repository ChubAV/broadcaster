---
status: testing
phase: 22-nadezhnost-oplaty-i-servera
source: [22-VERIFICATION.md]
started: 2026-12-13T10:07:52.632Z
updated: 2026-12-13T10:07:52.632Z
---

## Current Test

number: 1
name: Owner rollout. Compare the effective deployed Compose and running webhook-serving web container with the checked-in and locally rendered configuration. Bring the matching celery-worker-default image up before or with web.
expected: |
  The running web container has no Docker or runtime socket, ancestor bind mount, DOCKER_HOST, privileged host configuration, or Docker proxy path. The default Celery worker has the intended socket and task registrations. Web health and webhook routing are intact.
awaiting: user response

## Tests

### 1. Owner rollout. Compare the effective deployed Compose and running webhook-serving web container with the checked-in and locally rendered configuration. Bring the matching celery-worker-default image up before or with web.
expected: |
  The running web container has no Docker or runtime socket, ancestor bind mount, DOCKER_HOST, privileged host configuration, or Docker proxy path. The default Celery worker has the intended socket and task registrations. Web health and webhook routing are intact.
result: [pending]

### 2. Use test WhatsApp and MAX accounts to connect or reconnect, check startup and status polling, then exercise direct group sync and its retry.
expected: |
  The correct worker starts through Celery, reports status and supplies QR and session data. Group sync and retry update the account and group state, including deferred retry when a worker first needs to start.
result: [pending]

### 3. On the approved live stand, include overlapping same-account WA and MAX status/start requests during cold start (22-03 backstop, reason insufficient_spec).
expected: |
  Each account converges on one healthy worker and its status polling can complete. Observe named timeouts and recovery if shared default-queue capacity is exhausted.
result: [pending]

### 4. Open the admin «Воркеры» section and use its restart action on test workers. Delete test accounts and observe worker idle shutdown and cleanup.
expected: |
  Worker rows track live Redis state, the admin action targets the account's channel, and an idle worker exits after its configured 300-second threshold and is swept.
result: [pending]

### 5. Where applicable, run the owner-approved production phone backfill normally and with --wake on test accounts and run the group collector on a bounded test scope.
expected: |
  Both recipes run inside celery-worker-default. Normal backfill polls running workers, --wake can start an eligible stopped worker, and the collector reads worker group data.
result: [pending]

### 6. Review the 23 plan prohibition entries against the evidence below and explicitly resolve any judgment items at the owner checkpoint.
expected: |
  Judgment on the declared payment, worker and deploy boundaries is recorded. Phase 23 owns the separate prohibition census and registry disposition.
result: [pending]

## Summary

total: 6
passed: 0
issues: 0
pending: 6
skipped: 0
blocked: 0

## Gaps
