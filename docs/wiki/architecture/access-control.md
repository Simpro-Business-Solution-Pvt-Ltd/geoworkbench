# Access Control

GeoWorkbench enforces two rules on the API:

1. **Every data route needs a signed-in user.** Only sign-in routes, the realtime stream (which checks its own token) and `/health` are public.
2. **Every route checks a permission from the Access Matrix** (Settings → Access Matrix). The frontend hides menus and buttons the user cannot use, but the server is the authority.

Before December 2026 only user/role administration was protected. Any signed-in user, including a Viewer, could edit intervals and approve exports, and many read routes and export downloads worked without signing in.

## Permission keys

Defined in `backend/app/domains/auth/service.py` (`PERMISSION_DEFINITIONS`, `DEFAULT_ROLE_PERMISSIONS`) and mirrored in `frontend/src/auth/permissionsStore.ts` (`PermissionKey`).

| Key | Label in Access Matrix | Allows |
| --- | --- | --- |
| `workspace.view` | View workspace | Every read route (boreholes, workbench, curves, correlation, imports/exports lists, quality settings) |
| `workspace.edit` | Edit interpretation | Interval corrections, revision restore, display layouts (save, clone, delete, reset), correlation observations, creating boreholes |
| `ai.review` | AI review | Run validation, generate/accept/reject AI suggestions |
| `import.manage` | Import data | Upload, register, process, merge, import borehole, import templates; creating boreholes |
| `export.manage` | Export data | Export jobs, export templates, **downloads**, **approve for export** |
| `mobile.capture` | Mobile capture | All `/api/mobile/*` field PWA routes |
| `settings.users` | Manage users | `/api/auth/users*` |
| `settings.access` | Manage access | Roles, role access mappings, quality rule settings |

Default role grants (applied by `ensure_roles` when a role has no rows yet):

| Role | Permissions |
| --- | --- |
| `system_admin` | All. **Always all**: admins bypass the matrix so they cannot lock themselves out. |
| `central_geologist` | view, edit, ai.review, import, export |
| `site_geologist` | view, mobile.capture |
| `viewer` | view |
| `developer` | view, settings.access |

> The `developer` role cannot edit or export by default. Grant it more in the Access Matrix if it is used for central review. Note that `settings.access` lets a role change role mappings, including its own.

## Backend

### How a request is checked

```text
request
  -> main.py router dependency: require_permission("workspace.view")   (every data router)
  -> route dependency:          require_permission("<write permission>") (writes, downloads)
  -> current_user (bearer token -> AuthSession -> User)
  -> service.user_permissions(db, user) -> set of keys from role_permissions
  -> 401 when there is no valid token, 403 "Permission required: <key>" when the key is missing
```

| File | What it contains |
| --- | --- |
| `backend/app/main.py` | `VIEW_WORKSPACE` dependency on the boreholes, ai, correlation, exports, imports, quality and validation routers; `current_user` on mobile; `current_user` on `/api/diagnostics/health` (it shows storage paths). |
| `backend/app/domains/auth/router.py` | `current_user`, `require_permission(*keys)` (allows when the user has **any** of the keys), `admin_user` (kept for compatibility, no longer used by routes). |
| `backend/app/domains/auth/service.py` | `user_permissions(db, user)`; reads `role_permissions` for the user's active role. |
| `backend/app/domains/*/router.py` | `dependencies=[Depends(require_permission(...))]` on each write route. |

Login (`POST /api/auth/login`, mobile OTP, mobile Entra) and `GET /api/auth/me` return `permissions: string[]` so clients can adapt their UI.

### Adding a route

1. Reads under an existing data router are covered by the router-level `workspace.view` dependency.
2. For anything that changes data or releases files, add a permission on the decorator:

   ```python
   @router.post("/things", dependencies=[Depends(require_permission("workspace.edit"))])
   ```

3. A new router must be included in `main.py` with `dependencies=VIEW_WORKSPACE` (or `current_user` for mobile-style routers).
4. A new permission key goes in `PERMISSION_DEFINITIONS`, `DEFAULT_ROLE_PERMISSIONS` and the frontend `PermissionKey` type.
5. Add a case to `backend/tests/test_access_enforcement.py`.

Unit tests that mount a router directly (without `main.py`) skip the router-level dependency, but route-level permissions still apply. Override `current_user` with an admin, as `tests/test_export_template_builder.py` does, or sign in through `/api/auth/login`.

## Frontend

| File | Responsibility |
| --- | --- |
| `frontend/src/auth/permissionsStore.ts` | Zustand store with the signed-in user's permissions; `useCan("export.manage")` hook. |
| `frontend/src/App.tsx` | Syncs the store from the session; filters the sidebar (Import, Export, Display setup, Settings sub-items); redirects a saved view or settings tab the role cannot open; gates dashboard actions (Capture/Upload, New Borehole, Export, Manage Display). |
| `workbench/display/runtime/IntervalDetailsWidget.tsx` | "Edit correction" needs `workspace.edit`. |
| `workbench/display/runtime/ValidationWidget.tsx`, `workbench/ai/AiWorkflowPanel.tsx` | Run validation / Generate AI review / Accept / Reject need `ai.review`. |
| `workbench/exports/ExportPanel.tsx` | Approve / Generate need `export.manage`. |
| `workbench/exports/ExportDownloadButton.tsx`, `api/client.ts:downloadExportJob` | Export downloads are fetched with the bearer token and saved as a blob; a plain `<a href>` no longer works because the route requires sign-in. |

Settings is available to everyone because **Preferences** lives there; Users needs `settings.users`, and Roles, Access Matrix and Quality Rules need `settings.access`.

## Still open

- Static corebox images under `/assets/corebox` are served without sign-in.
- There are no per-project or per-borehole permissions; a permission applies to every borehole.
- Swagger/OpenAPI (`/docs`, `/openapi.json`) is public and lists the routes (not data).
