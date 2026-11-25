---
phase: 22-nadezhnost-oplaty-i-servera
plan: 03
subsystem: infra
tags: [celery, docker, worker-control, whatsapp, max, tdd, ops]

requires:
  - phase: 19-nomer-akkaunta
    provides: phone capture on the WA/MAX connect status poll (kept as is)
provides:
  - app/services/worker_control.py - Docker-free seam web -> Celery queue (ensure_worker, worker_endpoint, WorkerUnavailable, WORKER_START_TASKS, WORKER_ENDPOINT_TEMPLATES, timeouts, reasons)
  - thin Celery tasks start_wa_worker / start_max_worker (one integer argument, _require_account_id)
  - four connect handlers (WA page, WA status, MAX start, MAX status) take the worker address from the seam and pass bridge_url= explicitly
  - autouse fixture _worker_queue_is_closed_in_the_suite (closed seam + class lock on Celery.send_task for any broker but memory://)
  - test helpers fake_queue, worker_http, docker_spy, worker_up, worker_down in tests/test_pages/test_connect_workers_via_celery.py
affects: [22-04 admin restart, 22-05 docker socket removal from web, 22-06 group sync and retry, phase verification of OPS-01]

estimate_note: "plan estimate 80000 tokens, confidence low (uncalibrated)"
actuals:
  tokens: 13500
  tasks: 3
  commits: 6
plan_head_before: 64841b9286c9c90c597331df68a7e340182bcd40
plan_head_after: 29801a800053051a4a66a267f9ce0f892bf7d493

tech-stack:
  added: []
  patterns:
    - "web never touches Docker: it queues a thin Celery task and waits for GET /health asynchronously on a deterministic address http://{wa|max}-worker-{id}:3000"
    - "module-whole import of the seam (from app.services import worker_control) so the suite patches functions inside it"
    - "class-level lock on celery.app.base.Celery.send_task closes .delay/.apply_async/send_task for every broker except memory://"

key-files:
  created:
    - app/services/worker_control.py
    - tests/test_pages/test_connect_workers_via_celery.py
  modified:
    - app/worker/tasks.py
    - app/pages/accounts.py
    - tests/conftest.py
    - tests/test_pages/test_connect_phone_capture.py
    - tests/test_pages/test_max_connect_transport.py
    - tests/test_pages/test_htmx_preserved.py
    - tests/test_worker_tasks.py

key-decisions:
  - "D-07 transport: thin tasks on celery-worker-default (queue default); the Docker socket stays only there; no universal 'run a container with these parameters' task"
  - "D-08: readiness is awaited in web asynchronously (poll GET /health, send_task in a thread pool); the task itself takes seconds (--concurrency=2, Pitfall 8)"
  - "worker address is deterministic (container name + port 3000), not read from Redis wa:endpoint:*; a stale key can no longer lead to a dead container"
  - "WorkerUnavailable carries a fixed message; the address and the foreign exception text go only to the log (T-22-19)"
  - "no SET NX EX deduplication of start tasks (T-22-20 accepted): start_container is idempotent"
  - "test (g) of test_the_suite_never_reaches_the_real_queue supplies explicit Settings to import the real celery_app (no .env in the worktree) and drops only that module from sys.modules afterwards"

patterns-established:
  - "fake_queue() = patch.dict(sys.modules, {'app.worker.celery_app': MagicMock()}) is the only way a test may put a task on a queue"
  - "worker_up(endpoint) stubs the seam in neighbour tests instead of the old Docker path"

requirements-completed: [OPS-01]

coverage:
  - id: D1
    description: "GET /accounts/connect/wa brings the worker up through the Celery queue (exactly one start_wa_worker task, args=[id]) and talks to http://wa-worker-{id}:3000; Docker from web is not touched"
    requirement: OPS-01
    verification:
      - kind: integration
        ref: "tests/test_pages/test_connect_workers_via_celery.py#test_tracer_connecting_whatsapp_brings_the_worker_up_through_the_queue"
        status: pass
    human_judgment: false
  - id: D2
    description: "WhatsApp status poll, MAX start and MAX status poll do not touch Docker; MAX uses start_max_worker and http://max-worker-{id}:3000"
    requirement: OPS-01
    verification:
      - kind: integration
        ref: "tests/test_pages/test_connect_workers_via_celery.py#test_the_whatsapp_status_poll_does_not_touch_docker"
        status: pass
      - kind: integration
        ref: "tests/test_pages/test_connect_workers_via_celery.py#test_starting_a_max_connection_brings_the_worker_up_through_the_queue"
        status: pass
      - kind: integration
        ref: "tests/test_pages/test_connect_workers_via_celery.py#test_the_max_status_poll_does_not_touch_docker"
        status: pass
    human_judgment: false
  - id: D3
    description: "Waiting for a worker does not block the event loop; a dead executor or an unreachable queue give the named refusal in bounded time without the address on screen"
    requirement: OPS-01
    verification:
      - kind: integration
        ref: "tests/test_pages/test_connect_workers_via_celery.py#test_waiting_for_a_worker_does_not_block_the_event_loop"
        status: pass
      - kind: integration
        ref: "tests/test_pages/test_connect_workers_via_celery.py#test_a_dead_executor_gives_named_words_not_a_hung_request"
        status: pass
      - kind: integration
        ref: "tests/test_pages/test_connect_workers_via_celery.py#test_an_unreachable_queue_gives_named_words_at_once"
        status: pass
    human_judgment: false
  - id: D4
    description: "Start tasks are thin: one integer argument (str, float, bool, None, injection string raise TypeError before the manager is touched); each starts only its own container"
    requirement: OPS-01
    verification:
      - kind: unit
        ref: "tests/test_worker_tasks.py#test_start_tasks_refuse_a_non_integer_account_id"
        status: pass
      - kind: unit
        ref: "tests/test_worker_tasks.py#test_start_wa_worker_starts_only_its_own_container"
        status: pass
      - kind: unit
        ref: "tests/test_worker_tasks.py#test_start_max_worker_starts_only_its_own_container"
        status: pass
    human_judgment: false
  - id: D5
    description: "Seam addresses and task names match the container managers and the registered tasks; the seam module imports no Docker SDK, no manager module, no app.worker.tasks"
    requirement: OPS-01
    verification:
      - kind: unit
        ref: "tests/test_pages/test_connect_workers_via_celery.py#test_the_worker_endpoint_matches_the_container_manager"
        status: pass
      - kind: unit
        ref: "tests/test_pages/test_connect_workers_via_celery.py#test_the_start_task_names_match_the_registered_tasks"
        status: pass
      - kind: unit
        ref: "tests/test_pages/test_connect_workers_via_celery.py#test_the_worker_control_module_never_imports_the_docker_sdk"
        status: pass
    human_judgment: false
  - id: D6
    description: "The suite cannot reach the real Celery queue: closed _task_queue seam and a class lock on Celery.send_task for any broker but memory://"
    requirement: OPS-01
    verification:
      - kind: integration
        ref: "tests/test_pages/test_connect_workers_via_celery.py#test_the_suite_never_reaches_the_real_queue"
        status: pass
    human_judgment: false
  - id: D7
    description: "start_container idempotency under parallel start tasks for one account (status poll every few seconds) on a real Docker daemon"
    requirement: OPS-01
    verification: []
    human_judgment: true
    rationale: "Docker and Celery are doubled in the suite; the check is the owner's rollout (22-VALIDATION.md, Manual-Only). Backstop truth of the plan."

duration: 40min
completed: 2026-11-25
status: complete
---

# Phase 22 Plan 03: Worker control seam Summary

**Connecting and reconnecting WhatsApp and MAX accounts now brings the worker up through thin Celery tasks on `celery-worker-default` (`start_wa_worker` / `start_max_worker`) with an async `/health` wait in `web`, so `web` no longer touches Docker on the connect path (OPS-01, D-07, D-08); the suite is closed to the real queue by an autouse fixture.**

## Performance

- **Duration:** ~40 min
- **Started:** 2026-11-25T08:17:00Z (approx., first RED run 08:20Z)
- **Completed:** 2026-11-25T08:58:00Z
- **Tasks:** 3 (TDD: 3 RED + 3 GREEN commits)
- **Files modified:** 9 (2 created, 7 modified)

## Accomplishments

- New `app/services/worker_control.py`: no Docker SDK, no manager modules, no `app.worker.tasks`. `ensure_worker(channel, account_id)` probes `GET {http://{wa|max}-worker-{id}:3000}/health`; if silent, queues the task (`send_task` in the thread pool) and polls asynchronously up to `WORKER_READY_TIMEOUT_SECONDS = 30.0` (step 1.0 s). Failure is `WorkerUnavailable` ("воркер не поднялся вовремя"), the log carries `worker_unavailable` with `reason` `not_ready` or `queue_unreachable`.
- Four handlers in `app/pages/accounts.py` (`accounts_connect_wa_page`, `accounts_connect_wa_status`, `accounts_connect_max_start`, `accounts_connect_max_status`) build the messenger inside the existing `try` with `bridge_url=endpoint`; the old error strings are reused, so a dead executor gives "Ошибка подключения к WA Bridge: воркер не поднялся вовремя" instead of a 500. The five-second MAX handshake wait is untouched.
- Autouse fixture `_worker_queue_is_closed_in_the_suite` closes both queueing seams (`worker_control._task_queue`, and `Celery.send_task` on the class for any broker but `memory://`); `test_the_suite_never_reaches_the_real_queue` pins both plus a `POST /accounts/{id}/retry-sync` run without a fake queue.

## TDD (RED evidence)

All three RED records were validated with `check tdd-red-evidence` (JUnit XML from the actual run, evidence files under the ignored `.gsd/tdd-evidence/22-03/`, not committed). Verdict `RED_EVIDENCE_OK`, reason `target_test_failed`; semantic assessment: each target executed up to the planned assertion with the causal literal, no import/fixture/syntax fault.

| Task | RED commit | Target (failed) | Causal literal | GREEN commit |
|------|-----------|-----------------|----------------|--------------|
| 1 | `0cc1086b` | `test_tracer_connecting_whatsapp_brings_the_worker_up_through_the_queue` | «страница web подняла воркер через Docker» | `dff635cd` |
| 2 | `5ba80006` | `test_the_whatsapp_status_poll_does_not_touch_docker`, `test_starting_a_max_connection_brings_the_worker_up_through_the_queue`, `test_the_max_status_poll_does_not_touch_docker` (3 failed) | «опрос статуса WhatsApp поднял воркер через Docker», «старт MAX поднял воркер через Docker», «опрос статуса MAX поднял воркер через Docker» | `92ce9b8d` |
| 3 | `10836f8c` | `test_start_tasks_refuse_a_non_integer_account_id[...]` (10 failed) | «задача приняла нецелый идентификатор аккаунта» | `29801a80` |

The pinning rules of task 3 (rules 2-9) were committed in the RED commit of task 3 and are green there (they hold on the code of tasks 1-2). No REFACTOR commit was needed.

## Task Commits

1. **Task 1 (tracer): WhatsApp connect through the queue** - `0cc1086b` (test), `dff635cd` (feat)
2. **Task 2: status poll WA, MAX start/status; neighbour tests moved to the seam** - `5ba80006` (test), `92ce9b8d` (feat)
3. **Task 3: seam properties; integer-only start tasks** - `10836f8c` (test), `29801a80` (feat)

The tracer feedback gate was an automated re-run of `<verify>` (interactive, `end-of-phase`, no `<human-check>`): green, expansion continued.

## Negative controls (task 3; mutations were not committed, `git diff HEAD -- app/ tests/conftest.py` is empty)

| # | Mutation | Rule that went red |
|---|----------|--------------------|
| 1 | blocking `time.sleep` instead of `await asyncio.sleep` in the wait loop | `test_waiting_for_a_worker_does_not_block_the_event_loop`: AssertionError «ожидание воркера стоит в цикле событий» |
| 2 | removed the wait deadline (`while True`) | `test_a_dead_executor_gives_named_words_not_a_hung_request`: the request hung, run killed by `timeout 60` (no pass) |
| 3 | MAX address template port 3000 -> 3001 | `test_the_worker_endpoint_matches_the_container_manager[max]`: `'http://max-worker-7:3001' == 'http://max-worker-7:3000'` |
| 4 | `from app.services import wa_container_manager` added to the seam | `test_the_worker_control_module_never_imports_the_docker_sdk`: «шов ввозит запрещённое: ['app.services.wa_container_manager']» |
| 5 | fixture returns a queue that is not the closed one (stub raising a marker, nothing sent) | `test_the_suite_never_reaches_the_real_queue`: `RuntimeError: MUTATION_REAL_QUEUE_REACHED` |
| 6 | removed `monkeypatch.setattr(Celery, "send_task", ...)` (class lock), run with `-k` on that rule only | `test_the_suite_never_reaches_the_real_queue`: «замок Celery.send_task снят — дальше правило не идёт…» (stops at statement (a)) |

## Tests that received the seam stub (`worker_up`) and why

The connect pages no longer call `ensure_wa_container` / `ensure_max_container`; the address now comes from the seam, so the doubles moved there (no assertion edited):

- `tests/test_pages/test_connect_phone_capture.py`: `wa_worker_answers`, `max_worker_answers` (header paragraph updated with a dated "Фаза 22, D-07" line; one mention of `ensure_*_container` remains, as allowed).
- `tests/test_pages/test_max_connect_transport.py::max_bridge` (also fixes the MAX start arrangers in `tests/test_pages/test_htmx_post_pairs.py`, which take `max_bridge`).
- `tests/test_pages/test_htmx_preserved.py::test_swap_anchors_present` (WhatsApp and MAX connect blocks). Before the change this test stayed green only by landing on the seam's refusal step after a real DNS probe of `wa-worker-N`; with `worker_up` it checks the intended step.

## Tests that received `fake_queue()` because of the `Celery.send_task` lock

None. The planner's measurement predicted an empty list and the run confirmed it: with the lock in place, the modules named in `<verify>` and the neighbours (`test_history_retry`, `test_ops_state`, `test_celery_log_mask`, `test_backfill_account_phones` incl. the in-memory `_real_kombu_item`, `test_confirm_delete_transport`, `test_admin_panel`, `test_identifier_bounds`, `test_e2e`) passed: 253 and 466 passed, zero lock knocks. The rest of the suite was not measured here; red outside these modules would surface in the orchestrator's full run and is fixed with the same `fake_queue()`.

## Gates run (all named in the plan's `<verification>`)

- `test_htmx_post_pairs`, `test_htmx_gates`, `test_connect_phone_capture`, `test_max_connect_transport`, `test_htmx_preserved`, `test_shell`, `test_responsive_markup`, `test_schedule_invariants` (10-55#9), `tests/test_templates`: 1059 passed (7 min 29 s). `POST_PAIR_CASES_DECLARED = 81` and `PAIRED_302_ASSERTIONS_DECLARED = 193` unchanged; `test_htmx_post_pairs.py` not edited. No `--durations` line of 10 s or more.
- `tests/test_pages -k degrades_without_htmx`: 8 passed.
- `test_phone_privacy_gate`, `test_phone_gates_parity`, `test_whatsapp_routing`, `tests/test_messengers`, `test_sync_groups`, `test_wa_sync_status`, `tests/test_worker`: 766 passed.
- Task verify sets: `tests/test_worker_tasks.py`, `test_wa_container_manager`, `test_max_container_manager`, `test_connect_workers_via_celery`: 53 passed.
- Not run by design: `tests/test_planning/`, `just test`, `graphify update .` (the orchestrator owns them after the merge).

## Decisions Made

- Transport and wait design as in `key-decisions` above (plan scope_note; no new decisions beyond it).
- `_worker_answers` takes the channel HTTP client at call time from `app.messengers.{whatsapp,max}` (the boundary the suite already doubles); `/health` must return exactly 200.
- The probe in `ensure_worker` happens before queueing; the wait is `loop.time()`-based, so the bound is `WORKER_READY_TIMEOUT_SECONDS` plus one poll step plus one probe.

## Deviations from Plan

**1. [Rule 3 - Blocking] Explicit `Settings` for the real `celery_app` import in rule (g)**
- **Found during:** Task 3 (`test_the_suite_never_reaches_the_real_queue`, step (g))
- **Issue:** the worktree has no `.env` (and the planner measured on a copy with env set), so importing the real `app.worker.celery_app` raised `ValidationError` for `database_url` / `secret_key` before the lock was reached.
- **Fix:** the rule patches `app.config.get_settings` with `Settings(_env_file=None, ..., redis_url="redis://127.0.0.1:1/0")` for that call (no env mutation, no `get_settings` cache poisoning) and removes only `app.worker.celery_app` from `sys.modules` afterwards if the rule loaded it. The class lock still blocks any send; the broker is a dead port anyway.
- **Files modified:** `tests/test_pages/test_connect_workers_via_celery.py`
- **Committed in:** `10836f8c`

**2. [Rule 1 - Test shape] `test_start_wa_worker_starts_only_its_own_container` / `test_start_max_worker_starts_only_its_own_container` are two functions over one helper**, not one parametrised function, to keep the names the plan lists.

---

**Total deviations:** 2 (1 blocking-environment, 1 shape). **Impact:** none on behaviour or scope.

## Issues Encountered

- The shared pytest lock was held by the 22-01 sibling for several minutes during negative control 1 and delayed it; no effect on results.
- `test_htmx_preserved::test_swap_anchors_present` was passing "by accident" through the seam's refusal step plus a real DNS lookup of `wa-worker-N`; fixed by `worker_up` (see above).

## Backstop truth and rollout order

- **Backstop (22-VALIDATION.md, Manual-Only):** parallel `start_*_worker` tasks for one account (status poll every few seconds) are safe on a real Docker daemon because `start_container` is idempotent (returns the address of a running container). The suite doubles Docker and Celery, so this is verified only by the owner's rollout. If rollout shows busy `--concurrency=2` slots, `SET NX EX` deduplication is added as a separate change (T-22-20, accepted).
- **Rollout order (RESEARCH Pitfall 9):** the task names `app.worker.tasks.start_wa_worker` / `start_max_worker` are a contract between the `web` and `celery-worker-default` images. Restart `celery-worker-default` with the new image BEFORE (or together with) `web`; otherwise the worker does not recognise the tasks and the connect page ends in the named refusal after about 30 s. Rollback needs both images together.
- **What the user loses or changes (D-08):** nothing visible on the connect screens; with a live worker the path is shorter (no Docker); with `celery-worker-default` down the connect screens show the old error line after about 30 s instead of the old daemon answer. The admin "Воркеры" section does not read Docker (`ops_state.py` uses Redis) and is not touched here; the restart button is plan 22-04.

## Known Stubs

None.

## Threat Flags

None (no new network endpoint, auth path or schema; the new Celery task names are the planned T-22-14/15 surface, covered by the plan's threat model).

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- 22-04 and 22-06 can reuse `worker_control.py` (names and layout per the plan's artifacts) and the helpers in `tests/test_pages/test_connect_workers_via_celery.py`; 22-06 still has to move `accounts_sync_groups` and `accounts_retry_sync` to the seam (their `WhatsAppMessenger(session_id=...)` constructions remain, 4 of them). The `retry-sync` rule (g) stays green after 22-06 as long as the sync task is queued directly.
- OPS-01 stays `Pending` in REQUIREMENTS.md until the phase verification (not marked here).

## Self-Check: PASSED

Created files exist (`app/services/worker_control.py`, `tests/test_pages/test_connect_workers_via_celery.py`, this SUMMARY); the six task commits `0cc1086b`, `dff635cd`, `5ba80006`, `92ce9b8d`, `10836f8c`, `29801a80` are in the ancestry of HEAD; `git status` is clean; the plan-level gates above are green.

---
*Phase: 22-nadezhnost-oplaty-i-servera*
*Completed: 2026-11-25*
