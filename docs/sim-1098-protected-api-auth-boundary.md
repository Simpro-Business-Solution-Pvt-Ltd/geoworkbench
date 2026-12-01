# SIM-1098 — Require authenticated access to protected GeoWorkbench APIs

Release-blocker security fix. Enforces a single authentication boundary across
every protected API route family so that no protected route can be reached
without a valid session.

## Problem

The auth boundary was applied **per-endpoint** in only some routers. As a
result, a set of protected routes in six route families were reachable without
any session token — a data-leak and write-surface exposure for an enterprise
PoC release.

Previously unprotected routes (reachable without login):

| Family       | Previously unprotected |
|--------------|------------------------|
| `boreholes`  | 10                     |
| `ai`         | 6                      |
| `correlation`| 2                      |
| `exports`    | 8                      |
| `imports` (source-files) | 7         |
| `validation` | 1                      |
| **Total**    | **33**                 |

## Fix — common enforcement boundary

The shared auth dependencies were extracted into one module and applied once at
the router boundary, so every route in a protected family inherits session
enforcement automatically:

- `backend/app/domains/auth/deps.py` — new module holding `bearer_token`,
  `current_user` (401 on missing/invalid session) and `admin_user`
  (403 for non-`system_admin`). `auth/router.py` now re-exports these for
  backward compatibility; behaviour is unchanged.
- Router-level `dependencies=[Depends(current_user)]` added to all six routers:
  `boreholes`, `ai`, `correlation`, `exports`, `imports`, `validation`.

Result: **43 routes across 6 families** now require a valid session at the
router boundary (the 33 previously-open routes plus the routes that already had
per-endpoint auth). `imports` admin routes additionally keep their
`admin_user` gate, so a valid non-admin session still receives 403 there.

### Behaviour contract

| Request                                   | Response |
|-------------------------------------------|----------|
| Protected route, no `Authorization`       | `401`    |
| Protected route, invalid/expired token    | `401`    |
| Protected route, valid session            | `2xx`    |
| Admin-only route, valid non-admin session | `403`    |
| Admin-only route, valid admin session     | `2xx`    |

### Public surface (intentionally unchanged, still open)

- `POST /api/auth/login`
- `GET  /api/auth/entra/login`, `GET /api/auth/entra/callback`
- `POST /api/auth/mobile/*` (request-otp / verify-otp / entra-session)
- `POST /api/auth/logout`
- `GET  /health`, `GET /api/diagnostics/health`
- `GET  /assets/corebox/*`

The realtime SSE stream keeps its existing query-param token auth
(`authenticate_event_stream`). The `mobile` and `quality` routers keep their
existing per-endpoint auth.

## Release impact

- **No API shape change.** Request/response contracts are identical; only the
  required `Authorization: Bearer <token>` header is now enforced on the
  previously-open routes.
- **No DB migration, no schema change.**
- **Existing logged-in clients are unaffected.** The SPA already attaches the
  session token via the central API client and gates every domain query behind
  `enabled: isAuthed` (`frontend/src/App.tsx`), so nothing fires pre-login.
- **Unauthenticated bypass is now blocked.** Scraping, curl, or any
  session-less request to these families now returns 401 (403 on admin-only).

## Verification

- New regression test `backend/tests/test_protected_route_authentication.py`
  asserts the contract above: 401 for every protected family without a token,
  200 with a valid token, 403 vs 200 for admin-only routes, and that the public
  auth surface stays reachable.
- Updated tests that now legitimately require a session:
  `test_validation_replacement_with_ai_suggestions.py`,
  `test_field_file_workflow.py`, `test_export_template_builder.py`.
- Full backend suite: **124 passed** (pytest; `app` loaded from the working tree,
  local GeoWorkbench venv, Python 3.12 / SQLAlchemy 2.1.9).

## Independent QA handoff

Pin this to the strategy build and validate the **served** API (not just the
test suite):

1. With no token, `GET /api/boreholes`, `GET /api/ai/provider-status`,
   `GET /api/exports/profiles`, `GET /api/imports/source-files`,
   `GET /api/correlation/observations`, `POST /api/validation/boreholes/1/run`
   each return **401**.
2. `POST /api/auth/login` returns a token (public surface open).
3. With that token, the routes above return **2xx**.
4. As a non-admin (`field`), `POST /api/imports/profiles` returns **403**; as
   `system_admin` (`geologist`) it returns **2xx**.
5. Demo login and the primary workbench flows (list boreholes, open a workbench,
   generate/accept an AI suggestion, run validation) still work in the browser.
