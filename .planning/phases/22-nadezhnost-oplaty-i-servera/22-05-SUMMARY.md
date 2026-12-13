---
phase: 22-nadezhnost-oplaty-i-servera
plan: "05"
subsystem: deployment
tags: [compose, docker, celery, backfill]
requirements-completed: [OPS-01]
key-files:
  modified:
    - docker-compose.prod.yml
    - docker-compose.yml
    - justfile
    - scripts/backfill_account_phones.py
    - tests/test_infra/test_web_has_no_docker_access.py
    - tests/test_scripts/test_backfill_account_phones.py
completed: 2026-12-13
---

# Phase 22 Plan 05 Summary

Both Compose configurations remove the Docker socket mount from `web`. The default Celery worker keeps the socket and runs the existing production phone backfill recipe, including `--wake`. The Compose tests inspect the merged YAML and detect 15 direct and inherited configurations that would violate the web service policy.

| Task | RED | GREEN |
| --- | --- | --- |
| Remove the socket from web | `be1f668c` | `330a179b` |
| Verify inherited Compose settings | `99ce725b` | `404eef41` |
| Move the backfill recipe and help | `3ce1d99d` | `59164b88` |

**RED_EVIDENCE_OK**. Both Compose socket checks detected the prior mount, 12 of the 15 parameterized cases detected omissions in the initial rule, and both backfill assertions detected the old execution target.

Targeted deployment and webhook checks passed 35 tests. The expanded Compose checks passed 44 tests and the backfill suite passed 156 tests. Additional controls detected skipped volume inheritance, incorrect capability prefix matching, an unintended check of the default worker as web, and removal of the default worker's socket.

Both Compose files rendered successfully with local settings. The rendered web services had neither a volume mount nor `DOCKER_HOST`. Live rollout and worker checks are the phase's owner acceptance gate.
