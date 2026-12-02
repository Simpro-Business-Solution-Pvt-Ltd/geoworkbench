# Backend Architecture

The backend is a FastAPI application organized by business domain. The important idea is:

```text
HTTP router -> Pydantic schema -> domain service -> SQLAlchemy models -> PostgreSQL
```

Routers should stay thin. They translate HTTP requests and errors. Services contain workflow logic. Models define the persistent data shape.

## Entry Point

| File | Purpose |
| --- | --- |
| `backend/app/main.py` | Creates the FastAPI app and mounts all domain routers under `/api`. |
| `backend/app/core/config.py` | Reads environment settings such as database URL, upload/export roots, AI provider, auth, and OTP settings. |
| `backend/app/db/session.py` | Creates the SQLAlchemy engine/session factory. |
| `backend/alembic/` | Database migrations. Production schema changes should go here first. |

## Domain Layout

Each backend domain follows the same pattern:

```text
backend/app/domains/<domain>/
  router.py   -> HTTP endpoints
  schemas.py  -> request/response DTOs
  service.py  -> business logic
```

Current domains:

| Domain | Responsibility |
| --- | --- |
| `boreholes` | Workbench loading, interval edits, layout updates, validation trigger, export approval. |
| `imports` | Source file registration/upload, import profile listing, parsing uploaded files into boreholes. |
| `validation` | Validation endpoint for running deterministic checks. |
| `ai` | AI summaries, suggestion generation, accept/reject suggestion workflow. |
| `exports` | Export readiness, corrected lithology CSV/XLSX, curve CSV/LAS, download links. |
| `mobile` | Mobile borehole draft/demo copy, mobile field submissions, mobile file upload. |
| `auth` | Local demo user store, web password login, mobile OTP login, roles and the Access Matrix (`require_permission`, `user_permissions`). See [Access Control](access-control.md). |

## Database Model Map

The canonical model file is `backend/app/db/models.py`.

```text
Project
  -> Site
    -> Borehole
      -> LithologyInterval
      -> SeamInterval
      -> Curve
        -> CurveSample
      -> CoreImage
      -> DisplayLayout
      -> ValidationIssue
      -> AiSuggestion
      -> SourceImport
      -> SourceFile
      -> FieldSubmission
      -> ExportJob

User
  -> AuthSession
MobileOtp

CorrectionAudit
ImportProfile
```

## Core Entities

| Entity | What It Means |
| --- | --- |
| `Project` | A coal block/project grouping. |
| `Site` | A site under a project. |
| `Borehole` | Main workbench object. Owns intervals, curves, images, files, suggestions, exports. |
| `LithologyInterval` | Correctable geological interval from Excel/mobile/import. |
| `SeamInterval` | Coal seam marker/interval display data. |
| `Curve` / `CurveSample` | Gamma, resistivity, density, or future geophysical curves. |
| `CoreImage` | Corebox image metadata mapped to depth intervals. |
| `DisplayLayout` | JSON settings for widgets, tracks, curves, widths, visibility. |
| `ValidationIssue` | Deterministic quality issue found by rules. |
| `AiSuggestion` | Actionable review suggestion derived from rules and optionally explained by an LLM. |
| `SourceFile` | Uploaded/registered Excel, LAS, images, or other field files. |
| `FieldSubmission` | Mobile form/upload submission record. |
| `ExportJob` | Generated CSV/XLSX/LAS output and audit summary. |
| `CorrectionAudit` | Tracks interval edits and workflow approval. |

## Request Flow Examples

### Workbench Load

```text
GET /api/boreholes/{id}/workbench
  -> boreholes/router.py
  -> boreholes/service.py:get_workbench()
  -> SQLAlchemy eager loads Borehole and child collections
  -> schemas.py returns BoreholeWorkbench response
  -> React renders LogWidget and side panels
```

### Interval Correction

```text
PATCH /api/boreholes/intervals/{interval_id}
  -> service loads LithologyInterval
  -> saves before_values
  -> updates editable fields
  -> writes CorrectionAudit
  -> if the borehole was approved_for_export: withdraws approval (status -> central_corrected) and audits it
  -> reruns validation for the borehole
  -> returns updated interval
```

Requires the `workspace.edit` permission.

### Mobile Field Sync

```text
POST /api/mobile/field-submissions
  -> mobile service stores FieldSubmission
  -> if apply_to_log is true, appends intervals to Borehole
  -> updates total/current depth if needed
  -> reruns validation
  -> central web workbench sees the new borehole state
```

### AI Suggestion Generation

```text
POST /api/ai/boreholes/{id}/suggestions/generate
  -> validation issues are converted into deterministic suggestions
  -> optional local OpenAI-compatible model improves wording
  -> suggestions are persisted as AiSuggestion rows
  -> frontend shows them in AI panel and AI depth track
```

### Export

```text
POST /api/boreholes/{id}/approve-export          (export.manage)
  -> blocks if validation errors exist
  -> marks workflow_status as approved_for_export

POST /api/exports/boreholes/{id}/jobs            (export.manage)
  -> stage "approved_final" is refused (400) unless the borehole is approved_for_export
  -> exports/service.py generates requested file
  -> stores file under runtime-data/exports/{borehole_code}
  -> records ExportJob

GET /api/exports/jobs/{id}/download              (signed in + export.manage)
  -> the frontend fetches it with the bearer token and saves the blob
```

### LAS Import And Units

```text
merge of a LAS source -> services/las_import.py:import_las_curves()
  -> parse_las_file(): depth unit from DEPT/STRT (FT -> metres x 0.3048)
  -> services/curve_units.py: canonical unit per curve family, factor applied to values
  -> plausibility warnings (e.g. caliper in inches under an mm label) stored in curve_metadata.unit_warnings
  -> curves stored with source_unit / unit_conversion_factor / unit_normalised metadata
  -> borehole.total_depth set from the log when it was 0
```

### Uploads And Field Photos

```text
POST /api/imports/upload  or  POST /api/mobile/uploads
  -> upload_validation.validate_upload(file_type, filename, stream)   400 when the file does not match
  -> file stored under runtime-data/uploads/borehole-{id}/
  -> image types (corebox_image, site_photo, images): link_photo_as_core_image()
       -> copy to runtime-data/core-photos/borehole-{id}/{source_file_id}-{name}
       -> CoreImage(box_number = next, from/to depth from the form when given)
       -> workbench url /assets/field-photos/...
```

### Field Interval Submission Details

- Runtime parameters are stored on each created interval (`attributes.runtime_parameters`) as well as in the submission payload.
- Interval ids are `{code}-mobile-lith-{n}-{random}` so simultaneous submissions cannot collide.
- A mobile-created borehole keeps the entered total depth; `attributes.current_depth` holds the drilled depth.

### Performance Rules

- Never load `Curve.samples` through the ORM for a whole borehole. Use SQL aggregates (`ai/service.py:_curve_sample_stats`), plain row queries (`exports/service.py:_curve_sample_table`) or the window endpoint.
- Bulk-write samples with `insert_curve_samples`, and delete them with a SQL `DELETE`, not the ORM cascade.
- Overview screens request `GET /api/boreholes/{id}/workbench?sample_limit=N` (50–6000) to keep payloads small.

### Audit Trail

`correction_audits.interval_id` is plain text (no foreign key, since migration `0019`), so audits survive re-imports that replace intervals and can describe borehole-level actions.

### Access Control

Every data router is mounted with a `workspace.view` dependency in `main.py`, and every write route declares its permission (`dependencies=[Depends(require_permission("..."))]`). See [Access Control](access-control.md).

## Important Services

| File | Responsibility |
| --- | --- |
| `backend/app/services/excel_import.py` | Profiles/imports PBH and CTSJ style Excel workbooks into normalized borehole data. |
| `backend/app/services/validation/borehole_validation.py` | Deterministic validation rules for gaps, overlaps, missing lithology, recovery/RQD, and curve depth coverage. |
| `backend/app/services/ai_provider.py` | Provider abstraction for disabled, rule-based, and local OpenAI-compatible AI. |
| `backend/app/domains/display_layouts/defaults.py` | Default log widget track/layout configuration. |
| `backend/app/services/las_import.py` | LAS parsing and curve merge; depth-unit conversion, unit normalisation, total depth from the log. |
| `backend/app/services/curve_units.py` | Canonical curve units, conversion factors and plausibility warnings. |
| `backend/app/domains/boreholes/service.py:curve_sample_window` | Depth-window curve samples; `max_samples` thinning keeps each bucket's min and max. |
| `backend/app/services/upload_validation.py` | Refuses uploads whose extension or content does not match the chosen source type (400). |
| `backend/app/domains/imports/service.py:link_photo_as_core_image` | Turns an uploaded photo into a `CoreImage` (copied to `runtime-data/core-photos`, served at `/assets/field-photos`). |
| `backend/app/services/las_import.py:insert_curve_samples` | Fast sample insert (PostgreSQL `COPY`). Use it for any bulk curve-sample write. |

## Design Rules

- Add schema changes through Alembic migrations.
- Keep HTTP-specific code in routers.
- Keep business workflows in services.
- Keep database persistence in SQLAlchemy models and services.
- Use deterministic validation as the source of truth; AI explains and suggests, but geologist approval decides.
- Store uploaded/generated files on disk or object storage, but keep metadata in `SourceFile` and `ExportJob`.
- Every route that reads data needs a signed-in user; every route that changes data or releases files declares an Access Matrix permission. Add a test to `tests/test_access_enforcement.py` for new routes.
- Store depths in metres and curves in their canonical unit; convert on import, never silently rescale data that only looks wrong (flag it instead).

Recent changes are summarised in [PoC Hardening Changes (December 2026)](poc-hardening-2026-12.md).

