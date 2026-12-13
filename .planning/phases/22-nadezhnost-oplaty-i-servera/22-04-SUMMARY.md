---
phase: 22-nadezhnost-oplaty-i-servera
plan: "04"
subsystem: workers
tags: [admin, celery, docker]
requirements-completed: [OPS-01]
key-files:
  created:
    - tests/test_infra/test_web_has_no_docker_access.py
    - tests/test_pages/test_account_delete_leaves_the_worker_to_idle.py
  modified:
    - app/pages/admin.py
    - app/services/worker_control.py
    - tests/test_pages/test_admin_panel.py
    - tests/test_pages/test_confirm_delete_transport.py
completed: 2026-12-13
---

# Phase 22 Plan 04 Summary

The admin restart route sends the channel-specific start task through Celery and waits for its result in a thread with a 20-second result deadline. Its existing notice covers errors, and the log distinguishes a queue failure, executor timeout and worker start failure. Origin and access guards still run before worker control. A fresh process imports the web application without loading Docker or the container managers.

Deleting an account relies on the existing worker lifecycle. Both WA and MAX leave the request without contacting a worker or scheduling a container-management task. The worker exits after five minutes idle, and the Celery sweep clears the exited container.

## Task Commits

1. **Task 1: Admin restart and clean web import** - `765b9af7` (test), `e2763d29` (feat)
2. **Task 2: Worker lifecycle after account deletion** - `b1fb0c33` (test)

## Verification

**RED_EVIDENCE_OK**. Replayed `765b9af7` in a temporary snapshot. Both the restart queue assertion and fresh-process Docker import assertion failed before the implementation.

Admin, deletion, confirmation transport and import checks passed 202 tests. Negative controls failed when deletion called worker control, the WA idle timer was disabled, either worker's idle exit was removed, or the MAX sweep skipped exited containers. The MAX assertion checks the call to shut down and the exit immediately after the idle event.

Resumed the original Wave 2 worktree and preserved the original RED commit.
