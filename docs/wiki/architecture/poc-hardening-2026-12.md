# PoC Hardening Changes (December 2026)

Changes made on `strategy/reliance-enterprise-poc-20261123` after the December 2026 test round. Every item was verified in the running app with Playwright as well as by unit tests. Each section says what was wrong, what changed, where the code is and how it is tested. The test findings and the list of open issues are in `TEST_FINDINGS.md` (outside the repo, with the test notes).

## 1. Workbench click and load performance

**Problem.** Clicking the log took 1.5–3 s to show the depth card, and opening a workbench downloaded about 14 MB. The API answered in about 0.3 s; the time went into React re-rendering the whole app and every track on each click and hover.

**Change.**

- Zustand subscriptions use **selectors**, never the whole store. `App.tsx` and `LogWidget.tsx` subscribed to the full `useWorkbenchStore()`, so every hover re-rendered the app. `App.tsx` now selects the corebox image for the selected depth, so it only re-renders when that image changes.
- `depthInspectionOpen` moved from `LogTrackContext` into the workbench store, so opening the depth card does not invalidate every track.
- Tracks render through a memoised `RegisteredTrack` (`workbench/tracks/trackRegistry.tsx`).
- `useCurveWindowData` uses a module-level `combine` and memoises the resolved curves, so render models are not rebuilt on unrelated renders.
- `CurveTrack` selects its hover hit from the store, so only the track that owns the hovered sample re-renders.
- Curve windows are fetched with `max_samples=4000` by default (`DEFAULT_MAX_WINDOW_SAMPLES`; override per track with the `maxWindowSamples` renderer setting). The backend thins with **min/max buckets** (`boreholes/service.py:_decimate_curve_samples`) so spikes and thin beds survive. The depth card still asks for raw samples (`maxSamples: null`).

**Result.** The depth card shows in about 0.4 s (dev build), and the workbench loads about 1 MB.

> Rule for new code: never call `useWorkbenchStore()` without a selector in a component that renders tracks or the app shell.

## 2. Units

**Problem.** LAS depths in feet were stored as metres. Curve units were stored exactly as written (G/CC, GM/CC, G\CC; caliper in MM and INCH), so the same curve key mixed units across boreholes. Correlation ignored units, and Preferences were mostly unused.

**Change.**

- `backend/app/services/curve_units.py`: one canonical unit per curve family (density g/cc, caliper mm, resistivity ohm.m, point resistance ohm, SP mV, deviation deg, neutron/bed density cps). Gamma keeps API or cps, because they cannot be converted. It also handles depth unit factors and plausibility checks; caliper values typical of inches under an mm label produce a warning.
- `backend/app/services/las_import.py`: converts feet depths to metres and converts curve values to the canonical unit. It records `source_unit`, `unit_conversion_factor`, `depth_source_unit`, `unit_warnings` and `unit_normalised` in `curve_metadata`.
- Migration `0018_normalise_curve_units`: converts curves imported earlier and flags implausible values. It skips curves already marked `unit_normalised`. Feet depths imported earlier cannot be detected and are not changed.
- Frontend `preferences/userPreferences.ts` and `preferences/preferencesStore.ts`: depth unit (m/ft) applies to the axis ticks, ruler, footer, depth card, tooltip, interval details, lithology/seam titles, explorer and correlation. Density unit applies to density readings, and the hole-size unit (mm/cm/in, stored in `lengthUnit`; legacy `m`/`ft` fall back to mm) applies to caliper.
- The ⚠ shown next to a curve unit comes from `curve_metadata.unit_warnings` (`core/depthInspectionModel.ts:curveUnitWarnings`).
- Correlation shows each column's gamma unit and warns when API and cps are mixed.

**Tests.** `backend/tests/test_las_units.py`, `frontend/src/preferences/userPreferences.test.ts`.

## 3. Total depth 0

**Problem.** A borehole created with total depth 0 (the dialog default) showed 0–1 m and hid imported logs.

**Change.** `workbench/core/depthDomain.ts:inferLogWidgetDepthSpan` uses the data's depth range when total depth is 0, starting at the collar. `import_las_curves` sets `total_depth` from the log's maximum depth when it is 0. A total depth entered by the user is never overwritten.

## 4. Export approval

**Problem.** No screen offered "Approve for export", and an export labelled **approved final** could be produced from raw, unapproved data.

**Change.**

- `exports/service.py:_require_approval_for_final_stage`: `stage == "approved_final"` is refused (400) unless `workflow_status == "approved_for_export"`. Readiness has a new check, `export_approval`.
- `boreholes/service.py:_withdraw_export_approval`: correcting an interval of an approved borehole sets it back to `central_corrected` and writes a `CorrectionAudit` row.
- Frontend: an **Approve for export** button and approval status in `ExportCenter.tsx` and `ExportPanel.tsx`. "Approved final" is disabled until the borehole is approved, and approval and export errors are shown.

**Tests.** `backend/tests/test_export_approval.py`.

## 5. Access control and sign-in on every route

See [Access Control](access-control.md). In summary:

- `require_permission` is applied to every write route.
- Every data router requires `workspace.view`.
- Export downloads need sign-in and `export.manage`.
- Login and `/me` return the user's permissions.
- The frontend hides menus and actions the role cannot use.

**Tests.** `backend/tests/test_access_enforcement.py`.

## 6. Field PWA keeps data when the server fails

**Problem.** The device outbox only caught "no connection" (`fetch` throwing a `TypeError`). When the phone was online but the server was down (HTTP 5xx), **Sync interval** showed nothing and the interval existed only in the form.

**Change.**

- `field/fieldOutbox.ts:isRetryableError`: a connection error, any 5xx, 408 or 429 means "keep it on the device". 4xx validation and permission errors are still shown, not queued.
- `FieldPwaApp.tsx`: such a failure queues the interval with the message "Server not reachable. Interval saved on this device…". Waiting intervals and photos are retried every `OUTBOX_RETRY_MS` (30 s) while the device is online, as well as when the connection returns.
- Replays are safe because the server de-duplicates on `client_submission_id`.

**Tests.** `frontend/src/field/fieldOutbox.test.ts`.

## 7. Field runtime parameters reach the web

**Problem.** Water level, drilling status and other runtime parameters entered in the PWA were stored only in the raw `FieldSubmission.payload`, so nothing on the web showed them.

**Change.** `mobile/service.py:submit_field_data` copies the non-empty parameters onto each interval created by the submission (`attributes.runtime_parameters`). The Workbench Interval details panel shows them as **Runtime parameters (field)** (`IntervalDetailsWidget.tsx:runtimeParameterText`). Submissions made before this change are not backfilled.

## 8. Upload file-type check

**Problem.** Any file was accepted for any source type (a `.txt` as "LAS" or "Excel"); it only failed later at Process.

**Change.** `backend/app/services/upload_validation.py:validate_upload` checks both the extension and the first bytes of the file:

| Source type | Extension | Content check |
| --- | --- | --- |
| Excel | `.xlsx`, `.xlsm`, `.xls`, `.csv` | zip signature (xlsx), OLE2 (xls), text (csv) |
| LAS | `.las` | `~V` section plus `~W` or `~C` |
| Geophysical PDF | `.pdf` | `%PDF-` |
| Images (corebox, site photo) | jpg, png, heic, webp, ... | image signature |

`/api/imports/upload` and `/api/mobile/uploads` return 400 with a readable message, and nothing is stored.

## 9. Slow operations

| Operation | Before | After | Change |
| --- | --- | --- | --- |
| LAS merge, 11.6 MB / 790k samples (fresh) | 49 s | 11–18 s | `las_import.insert_curve_samples` uses PostgreSQL `COPY` (bulk insert on other databases) |
| LAS re-merge (replace curves) | 62 s | 13–18 s | Replaced curves and samples are deleted with SQL `DELETE`, not the ORM cascade |
| LAS export of the same borehole | 100 s | 4 s | `exports/service.py:_curve_sample_table` reads samples as plain rows; `_load_borehole` no longer loads samples |
| Export readiness | 6.7–14 s | < 0.1 s | Curve presence via an `EXISTS` query |
| AI summary | 8 s | < 0.1 s | `ai/service.py:_curve_sample_stats` aggregates count/min/max in SQL |
| Correlation, 24 boreholes | about 20 s (17 boreholes, 30 MB) | 6.5 s | `GET /api/boreholes/{id}/workbench?sample_limit=400` (`getWorkbenchOverview`); Correlation shows "Loading N of M boreholes…" |

The Import Center shows a "Merging…" banner above the Source Queue while a merge runs.

## 10. Photos become core images

**Problem.** Photos uploaded from the PWA (or as corebox images in the Import Center) stayed as "uploaded" source files; Coreboxes stayed at 0 until someone mapped them by hand.

**Change.**

- `imports/service.py:link_photo_as_core_image` copies the image to `settings.field_photo_root` (default `runtime-data/core-photos`, next to the uploads folder) and creates a `CoreImage` with the next box number. The copy is served read-only at **`/assets/field-photos`**.
- The PWA Attachments tab has optional **Photo depth From/To** fields, sent with the upload (`from_depth`, `to_depth`). Without them the photo is listed as "depth not mapped".
- The mobile upload links photos immediately; merging an image source in the Import Center does the same.
- Linking twice returns the existing core image.
- **Deployment:** proxy `/assets/field-photos` to the backend like `/assets/corebox` (Vite does this in `vite.config.ts`; see the nginx and IIS guides). Only images are copied there; other uploads stay private.

## 11. Screens refresh after actions

- The Import Center source queue reads `GET /api/imports/source-files?borehole_id=` (`sourceFilesQuery` in `App.tsx`). Upload, register, process, merge and import-borehole refresh it in `onSettled`, so failures show at once.
- The Users table refetches every 15 s while it is open (lock state and failed counts change elsewhere).
- Export history is refreshed after every export attempt.

## 12. Field PWA sign-out and shared devices

- Waiting outbox items record `owner` (username). Only that user's session sends them (`fieldOutbox.ts:isOwnOutboxItem`), so a shared device never submits one geologist's interval under another's name. Older items have no owner and are sent by any user.
- Signing out with waiting intervals or photos asks for confirmation. Sign-out also works offline (`networkMode: "always"`).

## 13. LAS export header

`exports/service.py:export_curves_las` writes LAS 2.0 `STRT`, `STOP`, `STEP` (0 when spacing is irregular) and `NULL -999.25`, plus `COMP`, `WELL`, `FLD` and `DATE`. Values keep six decimals (they were rounded to four).

## 14. Re-importing a borehole with corrections

**Problem.** **Import borehole** on a borehole that had corrections failed with 500: replacing the intervals hit the foreign key from `correction_audits.interval_id`.

**Change.** Migration `0019_audit_fk_and_spr_curves` drops that foreign key, and the model keeps `interval_id` as plain text. The audit trail now outlives replaced intervals, and borehole-level audit rows (export approval) no longer need an interval.

## 15. Usability and form fixes

- **Readable API errors.** `api/client.ts:ApiError` turns `{"detail": ...}` bodies into plain text. Sign-in errors no longer show raw JSON, on the web or in the PWA.
- **AI review.** After **Generate AI review** the panel says "Review updated …: N open suggestions, M need a manual correction". Suggestions without an automatic fix show "Needs manual correction", with an explanation, instead of a disabled Accept. Duplicate React keys in the review list are fixed.
- **Validation widget** uses its configured title.
- **Reset default** in Display setup asks for confirmation.
- **PWA header icons** have labels (theme, refresh/send, sign out).
- **PWA borehole form.**
  - Non-numeric depths and coordinates block **Create borehole** with a message; "abc" used to become 0.
  - Total depth keeps the planned value. The current (drilled) depth is stored in `attributes.current_depth` and no longer replaces it.
- **PWA interval form.**
  - After a sync the next interval starts at the previous To depth and the measurements are cleared.
  - A double tap sends one request (`syncInFlight`).
  - The validation-issue message no longer says "for example overlapping intervals" when the issues are gaps.
  - Field interval ids carry a random suffix, so simultaneous submissions cannot collide (that collision caused a 500).

## 16. SPR is point resistance

`SPR` (single point resistance, ohm) moved from the resistivity family (ohm.m) to `point_resistance` in `services/curve_dictionary.py`. Migration `0019` renames existing `resistivity_spr` curves to `point_resistance` (unit `ohm`) where the borehole has no point resistance curve.

## 17. Wiki rendering and user manual

- The wiki markdown renderer (`App.tsx:renderMarkdown`) now supports images (with an *italic* caption on the line after next), `>` note blocks, `---`, links and italics. Numbered lists keep their numbering after a nested list.
- Illustrated user manual: `docs/wiki/user-manual/illustrated-user-manual.md` (wiki page "User Manual (illustrated)"), with images and the PDF under `frontend/public/wiki/user-manual/`. This is the only copy of the manual: update the markdown and the screenshots there, then rebuild the PDF in the same folder.

## Operational notes

- **Rebuild after backend changes.** The backend image must be rebuilt (`docker compose up -d --build backend`); it is not bind-mounted. Migrations run on start.
- **Restart the frontend dev container after edits.** On Windows bind mounts, Vite does not see file changes without polling. Restart it (`docker restart <frontend container>`) if the browser shows old code.
- **Clients must send the bearer token.** Any script or integration that called the API without a token now gets 401. Use `POST /api/auth/login` and send `Authorization: Bearer <token>`.
- **New migrations:**
  - `0018_normalise_curve_units` converts stored curve units.
  - `0019_audit_fk_and_spr_curves` drops the audit foreign key and renames SPR curves.

  Both run on backend start; take a database backup first.
- **Serve the photo path.** Add `/assets/field-photos` to the reverse proxy in production.

Tests added or changed in this round:
- `test_las_units.py`
- `test_export_approval.py`
- `test_access_enforcement.py`
- `test_export_curves_las.py` (header)
- `test_field_file_workflow.py` (real image signatures)
- `userPreferences.test.ts`
- `fieldOutbox.test.ts` (`isRetryableError`)

## Retest after the fixes (2 December 2026)

After items 1–16 above were finished, the whole testing guide (web W-01 to W-113, PWA P-01 to P-55) was run again in the browser with Playwright. All fixes held, and about 115 checks passed. Measured times on the local Docker setup:

| Action | Time |
| --- | --- |
| Open the MGCA-08 workbench | 3.1 s |
| Excel merge, 585 rows | 3.2 s |
| LAS upload / process / merge (11 MB, 13 curves) | 1.2 s / 2.1 s / 24.6 s |
| Export: Excel / CSV / LAS / curve CSV | 1.2 s / 1.3 s / 6.3 s / 6.4 s |
| Correlation, 26 boreholes | 7.6 s warm; about 40 s straight after imports clear the cache |
| AI review / AI correlation insights | 0.8 s / 4.8 s |
| Run validation / Approve for export | 13–33 s / 31 s (open issue A below) |

## Known open issues (not fixed yet)

These were found in the retest and are **not fixed**. They are listed here so the next developer knows where to start. They are numbered 15–23 in `TEST_FINDINGS.md`.

| | Issue | Where to look |
| --- | --- | --- |
| A | **Run validation and Approve for export are slow (13–33 s).** Both load every curve sample through the ORM before validating. Use the same approach as item 9: SQL aggregates instead of `Curve.samples`. | `domains/validation/router.py:run_borehole_validation`, `domains/boreholes/service.py:approve_borehole_for_export` (both use `selectinload(Curve.samples)`), `services/validation/borehole_validation.py` |
| B | **Imports don't run validation.** After an Excel merge, LAS merge or Import borehole, readiness says "Ready, 0 warnings" until someone runs validation. Fixing A first keeps imports fast. | `domains/imports/service.py` (merge and import-borehole paths) |
| C | **Picking a borehole and opening it at once can open the previous one.** The effect that restores the saved selection resets `boreholeId` from `session.user.preferences` until the `PATCH /auth/me/preferences` request returns. Updating the session optimistically in `setPersistedBorehole` would fix it. | `frontend/src/App.tsx`: `setPersistedBorehole`, the selection effect (around lines 541–556), `updatePreferencesMutation` |
| D | **No restore in the UI.** The backend has revisions and restore (`GET /boreholes/{id}/revisions`, `POST .../revisions/{n}/restore`), but no screen uses them. Correction history also lists fields that did not change, and an empty value saved as `""` counts as a change. | `domains/boreholes/router.py` (revisions), `IntervalDetailsWidget.tsx` (history) |
| E | **The same photo uploaded twice creates two coreboxes.** `link_photo_as_core_image` is idempotent per source file, not per image content. | `domains/imports/service.py:link_photo_as_core_image` |
| F | **Placeholder buttons.** Language settings and the notification bell (always "0") have no handler. | `App.tsx`, `page-actions` |
| G | **Entra button.** The web passes the click event as `returnTo` (`onEntraLogin={startEntraLogin}`), so the URL gets `return_to=[object Object]`. Without Entra settings the browser shows the raw JSON error. | `App.tsx` (sign-in props), `api/client.ts:startEntraLogin` |
| H | **Small display issues.** Curve Catalog shows the thinned sample count, not the stored count. The Users table keeps "Locked" after `locked_until` has passed. The role column shows a name made from the role key ("E2e Role"). A page refresh returns to the Dashboard. The Quality Rules "last saved" time updates only after a reload. Saving Preferences shows no message. | `CurveCatalogWidget.tsx:28`, Users table in `App.tsx`, `QualityRules` panel |
| I | **PWA details.** Create borehole with an existing code opens that borehole instead of refusing it. An interval deeper than total depth is accepted without a warning. The overlap message does not say "overlap". A file the server refused stays in the phone's list as "failed". | `field/FieldPwaApp.tsx`, `domains/mobile/service.py` |

### Corebox image batch: what exists and what is missing

- **Works:** each photo from the PWA (Image or Camera) and each image uploaded on the web with the source type "Corebox image batch" (`file_type = "images"`) becomes a `CoreImage` (see item 10). In the PWA a depth can be given at upload; without one the image shows as "depth not mapped".
- **Missing:**
  - The web upload takes one file at a time (no multi-select, no zip).
  - There is no screen to set the depth of a "depth not mapped" corebox later.
  - The full flow (upload many photos, then map their depths on the web) is still untested.

  Planned: multi-file upload with optional depths in Import, and a "Set depth" action on unmapped coreboxes.

## Notes for developers testing this build

- **Accounts:**
  - `geologist` / `geologist123` (System Admin)
  - `developer` / `developer123`
  - `field` / `field123` (Site Geologist)
  - `qareviewer` / `QaReview@12345`
- **Login response.** `POST /api/auth/login` returns `{ token, user, permissions, expires_at }`. The field is `token`, not `access_token`.
- **Annotation overlay.** In the Vite dev build, `main.tsx` mounts the `agentation` annotation toolbar (dev only). With "Block page interactions" switched on it can swallow clicks; it is not part of the app.
- **Git Bash on Windows.** Git Bash rewrites arguments that look like paths (`/validation/...`). Set `MSYS_NO_PATHCONV=1` when passing API paths to scripts.
- **Playwright tips:**
  - Don't change the viewport on a scaled Windows display: `setViewportSize` gives a device pixel ratio of 0.8, and mouse clicks miss. Use DOM clicks, or keep the default window.
  - After signing in through the UI, Chrome's password popup can stop mouse input from reaching the page. Restarting the browser fixes it, and the session is kept.
  - Load test files into `<input type=file>` with a `DataTransfer` built from a local file server.
  - Export downloads are blob links, so check `URL.createObjectURL` or the file under `runtime-data/exports/`.
- **Test data in the local database:**
  - Boreholes: `E2E-1202` (Excel + LAS, approved for export) and `E2E-PWA-1202` (field intervals, 3 coreboxes).
  - User and role: `e2euser` and role `e2e_role`.
  - Templates: "E2E Template 1202" (archived) and "E2E Export 1202".
  - Backup taken before the retest: `db-backups/before-e2e-20261202.dump`, outside the repo.
