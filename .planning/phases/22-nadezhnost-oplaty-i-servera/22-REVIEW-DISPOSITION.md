# Phase 22 Code Review Disposition

| Finding | Severity | Disposition | Source |
|---------|----------|-------------|--------|
| CR-01 | critical | fixed | `590160a1` runs the production collector in `celery-worker-default` and checks the target with a dry run. |
| CR-02 | critical | fixed | `009d674a` keeps Celery result handling on the publishing thread and ignores results for asynchronous starts and sync jobs. |
| CR-03 | critical | fixed | `009d674a` includes publication in the web deadline and configures Redis connect and socket timeouts. |
| CR-04 | critical | deferred | `009d674a` gives starts an expiration and skips stale group work. Both default worker slots can still be occupied by group polling. Separating execution capacity requires a change to the shared default queue design in D-07. |
| CR-05 | critical | fixed | `009d674a` returns the account to a retryable failure state when publication fails. |
| CR-06 | critical | fixed | `009d674a` makes the queued fallback initiate a fresh sync and check the worker acknowledgement before polling. |
| CR-07 | critical | fixed | `b24dc209` waits for reservation expiry to commit before unwinding the request session. |
| CR-08 | critical | deferred | The request deadline and per-attempt connect and read timeouts cover ordinary stalls. The synchronous SDK can retain a thread during a stalled resolver or a response that continues delivering data. A hard deadline for that work requires changing the execution boundary. |
| CR-09 | critical | fixed | `b24dc209` checks the configured amount against the length of the persisted field before reserving payment. |
| WR-01 | warning | fixed | `590160a1` applies only mount checks to `volumes_from` donors. |
| WR-02 | warning | fixed | `b24dc209` makes the late-result test wait for completion of its own SDK double. |
| WR-03 | warning | fixed | The bounded ASCII grammar in `b24dc209` excludes non-finite prices before conversion. |

The UI audit records the generic direct group-sync error as a copy issue. This phase preserves the established account-level failure notice.
