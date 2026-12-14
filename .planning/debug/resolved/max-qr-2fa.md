---
status: resolved
trigger: "не получается подключить аккаунт max после сканирования qr нижего не происходит"
created: 2026-12-14
updated: 2026-12-14
---

## Symptoms

- expected: UI completes MAX login after QR confirmation and requests a password when MAX requires 2FA.
- actual: The wizard continues showing a QR code after scanning.
- error: The live worker starts 2FA, PyMax calls `getpass`, and the headless connection closes.
- timeline: Observed on 2026-12-14 in a worker using PyMax 2.5.0. Onset is unknown.
- reproduction: Start a MAX connection and confirm the QR using an account with 2FA enabled.

## Current Focus

- hypothesis: Confirmed. The worker provides a browser QR handler and inherits PyMax's console password provider.
- next_action: None. The user confirmed that MAX connects on the updated server.

## Evidence

- timestamp: 2026-12-14T04:38:23Z
  found: The live worker logged `starting 2fa password authentication`, followed immediately by `GetPassWarning`, connection closure and fresh QR generation. Status requests continued every three seconds.
- timestamp: 2026-12-14T04:41:29Z
  found: The offline regression test showed that the worker did not pass a custom auth flow to `WebClient`.
- timestamp: 2026-12-14
  found: The regression test now drives PyMax's real `QrAuthFlow` against simulated MAX responses, through wrong-password retry and a returned session token. Chromium confirmed that polling pauses on the password form, resumes on submit, and redirects after success.
- timestamp: 2026-12-14T05:34:37Z
  found: After rollout, HTTPS `/health` and `/login` returned 200. The new password route redirected unauthenticated requests to `/login`. The production MAX worker tag points to the tested image.
- timestamp: 2026-12-14
  found: The user confirmed that connecting their MAX account worked after rollout.

## Eliminated

- hypothesis: Browser stopped polling the server after QR confirmation.
  evidence: The worker continued handling successful status and QR GET requests after the failed 2FA step.

## Resolution

- root_cause: `WebClient` creates `QrAuthFlow` with the console password provider unless the worker supplies its own auth flow.
- fix: Added an in-memory password provider and a challenge-bound POST from the MAX wizard. A failed or expired auth attempt has an explicit restart action.
- verification: 539 focused pytest checks passed. Both images passed isolated smoke checks and were deployed. Chromium verified the password step and retry with simulated MAX responses. The user confirmed successful connection on the working server.
