# GeoWorkbench parallel developer test pack

One developer can run these cases on their own machine while the Geekom operator runs the same cases locally. Use independent application processes, databases, upload/export directories and QA records. No shared Paperclip scheduler or remote model is needed for these product tests.

Start with the [stakeholder empathy maps and acceptance journeys](stakeholder-acceptance-guide.md). Each case keeps the same ID on both machines. Record disagreements in results rather than changing the test expectation to make a build pass.

## Match the application and fixture

The initial comparison baseline is application commit **5c9aac699eac1e731205b270bab7913ba61b881d** on `strategy/reliance-enterprise-poc-20261123`. Documentation may advance independently; record the application SHA actually built. Keep a fix on its own revision, rerun the failed case and adjacent journeys, then record the new SHA.

The subsequent depth-inspection change has a separate [focused regression guide](depth-inspection-regression.md). Run that guide on the strategy revision containing the change; the original illustrated manual and its 31-case results remain the earlier baseline.

Use the developer's existing GeoWorkbench checkout or a fresh isolated checkout of the repository. Preserve uncommitted work. In a fresh checkout, fetch the strategy branch and check out the exact comparison commit; do not reset an existing working branch.

Before starting, record:

- `git rev-parse HEAD`, `git status --short`, operating system, Python/Node versions and browser version.
- Database snapshot name/checksum and Alembic revision; expected starting borehole/interval/curve/image counts.
- Asset folder and source-file provenance/checksums; upload and export directories.
- Assigned test identities and actual application roles. Use local demo accounts only on a disposable QA installation.
- Browser conditions: production preview versus development server, service worker status, desktop/mobile emulation or physical device, connectivity and Redis/realtime settings.

The Geekom baseline is a private copy of the existing customer dataset: 26 original boreholes including ten MGCA records. Original PBH-62 has 316 intervals, three curves and 141 core-image records. No original record is a mutation fixture. Geekom created four QA records during this run, including a separate corrected-unit control; a developer should create their own equivalents rather than expect those record IDs.

Use a privately supplied approved data snapshot and matching image files. Customer data and screenshots are not included in the public repository. A fresh empty database is useful for setup checks but cannot qualify MGCA, PBH-62 or original-photo journeys. Record missing fixture cases as BLOCKED.

## Start an independent local installation

Reuse installed tools where available. Backend prerequisites are Python 3.11 or later and the dependencies in `backend/pyproject.toml`; frontend dependencies are in its package manifest/lockfile. Complete dependency setup once for that machine. Use `npm ci` where the committed lockfile is available. Avoid creating a new environment for each case.

1. Put a **copy** of the approved database and asset package outside the checkout. Keep an untouched backup. Do not point a test process at the original database or at Geekom's API.
2. Set the backend environment below to that copy. Run Alembic from `backend`: first `python -m alembic current`, then `python -m alembic upgrade head`. The application comparison revision includes migration `0017_source_file_photo_idempotency`. If an older, manually patched database reports a table-already-exists error, stop and compare schema on the copy. Do not drop tables or blindly stamp migrations. Do not run demo seeding over a restored customer dataset.
3. Start the backend on an available loopback port, for example `python -m uvicorn app.main:app --host 127.0.0.1 --port 8081`.
4. In a separate frontend terminal set `VITE_API_PROXY_TARGET` to the local API. Run `npm run build` and then `npm run preview -- --host 127.0.0.1 --port 4173 --strictPort`. Use the production build for service-worker/offline tests; the development server does not register the production PWA service worker.
5. Open `http://127.0.0.1:4173` for central review and `/field` for capture. These addresses refer to the developer's machine. Use a separate browser profile/context for each role.

Example backend environment for a private Windows QA copy; replace the paths before use:

```powershell
$env:GEOWORKBENCH_DATABASE_URL = 'sqlite:///D:/GeoQA/data/qa.db'
$env:GEOWORKBENCH_REPO_ROOT = 'D:/GeoQA/approved-assets'
$env:GEOWORKBENCH_UPLOAD_ROOT = 'D:/GeoQA/uploads'
$env:GEOWORKBENCH_EXPORT_ROOT = 'D:/GeoQA/exports'
$env:GEOWORKBENCH_CORS_ORIGINS = '["http://127.0.0.1:4173"]'
$env:GEOWORKBENCH_AI_PROVIDER = 'rule_based'
$env:GEOWORKBENCH_AI_BASE_URL = 'http://127.0.0.1:9/v1'
$env:GEOWORKBENCH_CACHE_ENABLED = 'false'
$env:GEOWORKBENCH_REALTIME_REDIS_ENABLED = 'false'
$env:GEOWORKBENCH_REDIS_URL = ''
```

`GEOWORKBENCH_REPO_ROOT` must be the root that contains the retained image paths, not an arbitrary empty folder. Record changed ports and use the matching frontend proxy/CORS origin. For a real phone, loopback refers to the phone; the operator must provide an already approved reachable HTTPS installation. Do not expose this demo setup publicly to make phone testing work.

## Divide the work without sharing mutable state

| Tester | First pass | Independent repeat |
| --- | --- | --- |
| Geekom operator | Field creation, offline capture, central handover, workbench, correction, import/export and screenshots. | Repeat developer-reported failures on the same application revision. |
| Developer on own machine | Fresh local startup; repeat FE-02, IMP-02, COR-02 and EXP-02; verify fixes and output contents. | Repeat the full field-to-review-to-export journey, plus physical phone/recovery cases where available. |
| Domain reviewer | Check source interpretation, units, seam meaning, coordinate assumptions and export usefulness. | Accept or reject the actual deliverable after defects are dispositioned. |

Both technical testers should independently repeat at least one full connected journey. Do not divide it into isolated screens and assume the handoffs work. Use `QA-<tester>-<case>` prefixes, for example `QA-DEV-FIELD-01`, `QA-DEV-XLSX-01` and `QA-DEV-LAS-01`. Keep source boreholes read-only. Never attach PBH photos to MGCA to fill an empty image track.

For a short first session, run OPS-01 → CENT-01 → FE-01 → FE-02 → FE-03 → HAND-01 → COR-01/COR-02 → EXP-01/EXP-02. Then run IMP-01/IMP-02/IMP-03 → LOG-01/LOG-02 → GEO-02 → DISP-01. Physical-device, interrupted-upload, role isolation, genuine final approval and restore cases remain separate acceptance work.

## Record each result

Use **PASS**, **FAIL**, **PARTIAL**, **BLOCKED** or **NOT RUN**. PASS requires the stated outcome, not simply absence of a visible error. A download must open and match its requested scope. A queued observation must be acknowledged and visible centrally. A final export must meet final approval semantics.

Copy this record for every case:

```text
Case ID and stakeholder:
Tester / date / timezone:
Application SHA and dirty-file note:
OS / browser / viewport or physical device:
Database snapshot / schema revision / fixture checksum:
Role and QA borehole code / ID:
Preconditions and exact actions:
Expected outcome:
Actual outcome and PASS/FAIL/PARTIAL/BLOCKED/NOT RUN:
Screenshot paths / relevant HTTP status / output file checksum:
Before and after counts / interval or capture identity:
Defect ID, severity, workaround and next owner:
Retest SHA / result / evidence:
```

Keep screenshots free of passwords/tokens. Keep customer images and exports in the approved private evidence location. Share the guide and non-sensitive defect descriptions through the usual repository workflow; do not publish the private dataset or raw customer screenshots.

## Findings and controls to reproduce

Observed on Geekom at the comparison revision on 30 November 2026. Repeat the confirmed failures and the corrected mapping control independently.

| Case | Geekom observation | Developer reproduction |
| --- | --- | --- |
| IMP-02 | Initial auto-mapping assigned the same Recovery column to metres and percentage; the tester accepted it. After explicitly removing the metre mapping, a separate control preserved all 316 source percentages and fractional RQD values with missing metre values. The corrected control passed; parser corruption was not demonstrated. | Inspect automatic mappings, clear Recovery (m) for a percentage-only source, verify JSON omits `fields.recovery`, and compare stored units before and after merge. |
| COR-02 | A mandatory correction reason can be entered, but history does not display it; preview lists unchanged fields and truncates the meaningful annotation. | Change only a QA remark, reload, inspect visible history and persisted audit fields independently. |
| FE-02 | Queue survived an offline reload and later sent online; offline restart first showed a blank shell, then sign-in on a warm repeat. | Record service-worker/cache state and whether the signed-in capture form survives a completely offline reload. Preserve the queue; do not clear site storage. |
| EXP-02 | An export labelled Approved final was generated with one interval still field-submitted and no geological approval. | On a dedicated unreviewed QA hole, select Approved final and generate; inspect job stage and included interval stages. |
| HAND-01 | The new field borehole appeared in an existing central session only after a browser reload. | Observe the documented realtime/notification path and time to visibility with the same runtime settings. |
| IMP-03 | The large LAS file eventually persisted and rendered 13 curves; merge and workbench loading took minutes. Its QA fixture's initial total depth also differed from the file header. | Time parsing, merge and first usable render separately; reconcile well identity and declared total depth against the LAS header before combining sources. |

The baseline therefore supports a bounded review/draft demonstration; it does not establish an accepted final geological delivery or dependable offline restart. Keep these conditions attached to the demonstrated flow until repaired and independently retested.

## Compare and close a test cycle

Compare results by case ID, application SHA, fixture and browser conditions. If outcomes differ, first reconcile those four inputs. A different database, role or production/development frontend is not an independent repeat of the same test.

For each failure, retain one small reproduction and assign a repair owner. Retest the failure and the immediately connected handoffs on the fixed revision. Reuse the local environments. Domain approval, customer release and backup/restore remain explicit gates; cancelling a duplicate documentation task does not close those gates.

## Reference checks

Repository behaviour and setup were checked at application revision `5c9aac699eac1e731205b270bab7913ba61b881d` on 30 November 2026: `.env.example`, `backend/pyproject.toml`, `frontend/vite.config.ts`, `frontend/src/main.tsx`, `frontend/public/sw.js` and the wiki pages linked above. The local browser harness used Playwright 1.63.0 with an isolated Chrome instance. Official [Browser](https://playwright.dev/docs/api/class-browser) and [BrowserContext](https://playwright.dev/docs/api/class-browsercontext) references were checked the same day; documentation can advance independently of that installed version.
