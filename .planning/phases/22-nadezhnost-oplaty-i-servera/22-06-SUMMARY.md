---
phase: 22-nadezhnost-oplaty-i-servera
plan: "06"
subsystem: workers
tags: [whatsapp, max, groups, celery]
requirements-completed: [OPS-01]
key-files:
  modified:
    - app/pages/accounts.py
    - tests/test_pages/test_connect_workers_via_celery.py
    - tests/test_routes/test_sync_groups.py
    - tests/test_routes/test_wa_sync_status.py
    - tests/test_pages/test_htmx_post_pairs.py
completed: 2026-12-13
---

# Phase 22 Plan 06 Summary

Group synchronization and retry take the WhatsApp or MAX worker address from `worker_control`. Initial sync preserves the account-level failure and existing groups when the worker is unavailable. Retry moves the account to `syncing` and queues the synchronization task even when the worker cannot be reached.

## Task Commits

1. **Task 1: Group synchronization through worker control** - `05d7806a` (test), `7b410fd4` (feat)
2. **Task 2: Group synchronization retry and queue fallback** - `29b8bae6` (test), `759bec86` (feat)

## Verification

**RED_EVIDENCE_OK**. Before the retry fix, both channels called Docker and attempted the bridge request even when worker control reported the worker unavailable. The final worker-control and group-sync suite passed 59 tests. Controls failed as expected when the worker error escaped the handler, the fallback skipped queueing, or the messenger constructor omitted its explicit worker address.

Resumed the original Wave 2 worktree. HTMX fixtures now provide the worker address, with the transition declarations unchanged.
