---
phase: 21-sverka-istochnika-i-odnorazovyy-token-vosstanovleniya
reviewed: 2026-11-24T00:00:00Z
depth: standard
files_reviewed: 13
files_reviewed_list:
  - app/pages/auth.py
  - app/pages/common.py
  - app/pages/schedules.py
  - app/services/auth_service.py
  - tests/test_pages/test_auth_transport.py
  - tests/test_pages/test_htmx_gates.py
  - tests/test_pages/test_htmx_post_pairs.py
  - tests/test_pages/test_origin_guard_auth_behaviour.py
  - tests/test_pages/test_origin_guard_on_destructive_routes.py
  - tests/test_pages/test_origin_guard_on_form_routes.py
  - tests/test_pages/test_origin_guard_schedule_behaviour.py
  - tests/test_pages/test_reset_token_single_use.py
  - tests/test_services/test_auth_service.py
findings:
  critical: 0
  warning: 0
  info: 2
  total: 2
  necessity: 0
status: issues_found
---

# Phase 21: Code Review Report

**Reviewed:** 2026-11-24
**Depth:** standard
**Files Reviewed:** 13
**Status:** issues_found

## Summary

I reviewed the phase's diff against `e5bd443a` (production code first, then the tests that pin it). I found no bugs or security defects in the production changes.

What I checked on the recovery token:

- **Fingerprint.** `password_fingerprint` is an HMAC keyed on `secret_key`, with a domain label, truncated to 128 bits. The JWT payload carries no hash material.
- **Comparison.** `password_fingerprint_matches` compares bytes in constant time. It returns False without raising for non-string, empty, absent and non-ASCII claims.
- **Order of checks.** The order is token, user, fingerprint, length, change. A replayed token with a short password gets "Ссылка устарела", not 422.
- **Short password.** The refusal returns the incoming token, so the 30-minute window can no longer be extended.
- **Row lock.** `with_for_update()` is taken on the first statement of the handler. The default isolation level is READ COMMITTED, and `User` has no joined eager loads, so there is no FOR UPDATE on an outer join. A waiting second replay re-reads the new hash and is refused.
- **Other password paths.** `User.password_hash` is non-null, so `password_fingerprint(None, …)` is unreachable. There is no other password-change or token-minting path outside `app/pages/auth.py`.
- **Fail-closed races.** A change of password between the hash read and the token issue in `forgot_password_verify` yields a stale token, which is refused.

What I checked on the origin guard:

- **Placement.** The check is the first statement in all ten POST handlers of `auth.py`.
  - The `forbid_when_impersonating` dependency still answers first, because FastAPI runs dependencies before the body.
  - In `schedules.py` the check sits right after the `if not user` block in create, update and toggle.
- **No enumeration oracle.** The bare 403 stands above `_address_has_account` and the token decode, so it cannot leak whether an account exists.
- **Proxy.** nginx passes `Host $host`, so the host comparison against `request.url.hostname` holds in production.

I ran the 7 phase test modules that exercise this code; 251 passed. Two minor maintainability points follow.

## Info

### IN-01: Origin-guard gates accept a guard whose body does not refuse

**File:** `tests/test_pages/test_origin_guard_on_form_routes.py:123-138`, `:161-217`
**Issue:** `_is_the_guard_block` matches only the shape `if not is_same_origin(request): …`. It never inspects the body. `guard_placement_complaints` and `_calls_the_origin_guard` (`test_origin_guard_on_destructive_routes.py:895`) use only that shape or any call to the guard.
- A handler whose first statement is `if not is_same_origin(request): pass`, or one that returns a redirect or 200, satisfies both AST gates and leaves the route open.
- The `GUARD_BLOCK` regex, which does pin `return Response(status_code=403)`, is used only by the "control" tests (`:380`) and never against the live tree.
- Only the behavioural tests catch such a regression, and only for the routes they exercise.

**Fix:** Make `_is_the_guard_block` also require `len(statement.body) == 1` and a `Return` whose value is `Call(Name("Response"), keywords=[status_code=403])`. Alternatively, run `GUARD_BLOCK.search` against the live handler source in `test_the_origin_guard_stands_where_its_module_puts_it`.

### IN-02: `forgot_password_verify` inlines the account query instead of using `_address_has_account`

**File:** `app/pages/auth.py:1104-1107`
**Issue:** The `_address_has_account` docstring (`:159-166`) says every send, resend and verify step asks the account question with one and the same query, so the two outcomes cost equal DB work. `forgot_password_verify` now runs its own `select(User.password_hash).where(User.email == email)` and derives `has_account` from it. This is behaviourally equivalent today, and the change is justified by the fingerprint needing the hash. But the helper and the inline query are now two copies of the account question. If the helper ever changes (for example case-folded email matching), verify will silently diverge from the other recovery and registration steps. The helper docstring does not mention the exception.
**Fix:** Either extract a helper such as `_stored_password_hash(db, email) -> str | None` and define `_address_has_account` on top of it so both share one query, or add a one-line note to the `_address_has_account` docstring naming `forgot_password_verify` as the intentional exception.

---

_Reviewed: 2026-11-24_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
