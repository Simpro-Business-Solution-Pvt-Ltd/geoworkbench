# GeoWorkbench stakeholder empathy maps and acceptance journeys

Use these journeys to test whether GeoWorkbench supports a complete working day, from a field observation to an independently checked deliverable. A successful screen or a completed development ticket does not complete the journey. The receiving stakeholder must be able to find, understand and use the result.

These empathy maps are working assumptions for stakeholder review, not findings from user interviews. Ask a field engineer, central geologist and delivery reviewer to correct them during UAT. Record disagreements as requirements rather than changing the expected result during a test.

## Field engineer and site geologist

| Says | Thinks |
| --- | --- |
| “I need to record this interval on the right hole and get back to the rig.” | “Did the observation stay on my device, or did the office receive it? Are these metres, percentages or fractions?” |
| Does | Feels |
| Selects a project, site and borehole; enters depths and observations; attaches photos; checks the queue at shift handover. | Under time pressure; concerned about weak connectivity, lost work, accidental duplicates and attaching evidence to the wrong hole. |

**Needs:** clear borehole identity, depth and unit validation, durable capture, visible pending/failed/sent states, and a central receipt. **Components:** Field PWA borehole form, interval form, runtime parameters, attachments, interval outbox and photo queue. **Acceptance:** FE-01 through FE-06 and HAND-01. A file picker in desktop emulation does not qualify a phone camera or installed PWA.

## Central geologist

| Says | Thinks |
| --- | --- |
| “Show me the source evidence before I change an interpretation.” | “What is measured, imported, inferred, corrected or approved? Can I explain this change later?” |
| Does | Feels |
| Finds submitted holes; checks evidence coverage; compares lithology, curves and photos at the same depth; records corrections; correlates seams; prepares reviewed exports. | Responsible for interpretation quality; distrusts missing evidence, unexplained changes and apparently final outputs containing unreviewed observations. |

**Needs:** aligned depth tracks, explicit missing-data states, source rows, original photos, reasons and revision history, and a meaningful final approval gate. **Components:** dashboard, Workbench, LogWidget, Depth Metadata, Evidence Coverage, validation, interpretation queue, correlation and Export Center. **Acceptance:** CENT-01, LOG-01 through LOG-03, COR-01 through COR-03, GEO-01 through GEO-03 and EXP-01 through EXP-03.

## Data and GIS specialist

| Says | Thinks |
| --- | --- |
| “I need to reconcile the supplied workbook and logs without silently changing the source.” | “Which template matched? How many rows were skipped? Will this merge replace work? Are the coordinate system and units correct?” |
| Does | Feels |
| Registers files; tests mapping templates; checks units and rejected rows; previews merge scope; supplies collar metadata; checks output files against inputs. | Cautious about irreversible overwrites, guessed coordinates, inconsistent codes and plausible-looking but incorrect plots. |

**Needs:** source provenance, preview counts, mapping units, explicit append/replace choices, coordinate provenance and readable output. **Components:** Import Center, Template Registry, source queue, merge dialog, dashboard map, curve catalogue and export templates. **Acceptance:** IMP-01 through IMP-05, MAP-01 and EXP-01. Do not combine an unrelated LAS file with a borehole merely to populate its curve track.

## Project lead and customer reviewer

| Says | Thinks |
| --- | --- |
| “What can I demonstrate and hand over today, and what still needs review?” | “Does ‘done’ mean code merged, a test passed, the data was reviewed, or the customer accepted it?” |
| Does | Feels |
| Reviews the agreed journeys, checks the tested source version and defects, opens deliverables, and accepts or rejects a bounded demonstration scope. | Accountable for the deadline; frustrated by scattered statuses and demonstrations that hide unfinished handoffs. |

**Needs:** one acceptance matrix, reproducible source and data references, an honest defect list, and a handover that another machine can repeat. **Components:** this guide, the illustrated manual, test results, source revision and downloaded exports. Paperclip manages execution; it does not substitute for product acceptance. **Acceptance:** REL-01 and the complete connected journey below.

## Platform operator and support engineer

| Says | Thinks |
| --- | --- |
| “I need to start and recover this installation without losing data or rebuilding it for every test.” | “Which database, assets, uploads, export directory and schema version are in use? Will a restart lose queued work?” |
| Does | Feels |
| Checks service health, source and schema versions; preserves snapshots; restores a copy; diagnoses missing images and disconnected clients. | Concerned about hidden machine-specific paths, destructive resets and success reports based on a different build. |

**Needs:** explicit local paths, health checks, safe migrations, backup/restore evidence and recovery instructions. **Components:** API health, Alembic, local asset serving, durable database and upload/export stores, application logs and browser storage. **Acceptance:** OPS-01 through OPS-03. Database restore and phone recovery need their own tests; a healthy API does not prove either.

## QA engineer and developer

| Says | Thinks |
| --- | --- |
| “I should be able to reproduce a failure on my machine and explain it with evidence.” | “Are our builds, data, roles and browser conditions comparable? Did the fix repair the journey without changing a previously working one?” |
| Does | Feels |
| Repeats the same cases independently; uses separate QA records; checks negative cases; captures expected/actual results; retests fixes and neighbouring flows. | Frustrated by ambiguous acceptance, shared mutable fixtures and machine-specific workarounds. |

**Needs:** the same source pin, a fixture contract, independent data stores, stable case IDs and a defect template. **Components:** [parallel test pack](parallel-developer-test-pack.md), browser and API evidence, exported files and the existing automated suites. **Acceptance:** every assigned case has a result, with a defect or evidence link. “Not run” is a valid state; it is not a pass.

## Connected journey and handover contracts

```mermaid
flowchart LR
  A[Operator starts pinned build and QA data copy] --> B[Field engineer selects or creates QA borehole]
  B --> C[Capture interval and evidence]
  C --> D[Saved locally while disconnected]
  D --> E[Reconnect and verify server receipt]
  E --> F[Central geologist finds the same borehole]
  F --> G[Review source and depth aligned evidence]
  G --> H[Correct with reason and inspect history]
  H --> I[Validate and correlate supported evidence]
  I --> J[Generate reviewed draft and open downloaded file]
  J --> K[Independent reviewer checks acceptance and remaining defects]
```

| Handover | Sender must establish | Receiver must verify | Failure must leave |
| --- | --- | --- | --- |
| Device to server | Borehole identity, captured values, units, local queue state and server acknowledgement. | Matching borehole, interval depths, source files and validation state. | Unsent data visibly retained; an actionable error; no duplicate replay. |
| File to imported model | Original file, tested template, row/depth counts and explicit merge scope. | Correct units and intervals/curves, skipped-row explanation and retained provenance. | Original file and previous accepted data intact; failed parsing visible. |
| Geologist to reviewer | Correction reason, before/after data, source evidence and actor/time. | Changes persist after reload; history explains the actual changes; approval state is accurate. | A reviewable draft rather than a misleading final label. |
| Reviewer to downstream user | Chosen stage, range, sections, quality disposition and opened output file. | Export contents match scope and include no unapproved data under a final label. | A clear blocked/partial handover and an owner for the remaining defect. |

## Acceptance cases

Run these cases using the instructions and recording template in the parallel test pack. “Expected” describes the stakeholder contract; it does not assert that the current build passes.

| Case | Journey and actions | Expected outcome |
| --- | --- | --- |
| OPS-01 | Record Git SHA, API health, schema version, browser and fixture manifest before testing. | Both testers can identify their exact build and independent data stores. |
| CENT-01 | Sign in, paginate the Active list, find MGCA and open PBH-62. | Correct borehole identity; workbench loads with the agreed interval, curve and image counts. |
| FE-01 | Create a QA-labelled site borehole in the PWA and enter one approved-source interval. | Valid depths/units accepted; borehole/project/site binding preserved. |
| FE-02 | Disconnect the browser, save an interval, reload, reconnect and inspect the outbox. | Local data survives; offline access follows the agreed contract; server acknowledgement clears only successfully sent work. |
| FE-03 | Attach a photo online and verify it in the central source queue. | One acknowledged source file on the intended borehole; upload alone is not a depth-mapped core image. |
| FE-04 | Queue a photo offline, reopen, reconnect and retry after an interrupted acknowledgement. | Photo bytes and capture identity survive; one server source file per capture identity. |
| FE-05 | Repeat capture with invalid depths, missing fields and invalid percentages. | Clear validation; no invalid central observation silently created. |
| FE-06 | Test actual phone install, camera permission denial/acceptance, restart and low-connectivity use. | A usable capture/recovery path on each supported physical device. |
| HAND-01 | Leave central dashboard open while field creates a hole and submits an interval. | New work is discoverable through the documented notification/refresh path; receiver verifies persisted values. |
| IMP-01 | Upload Excel; test mapping; process; inspect counts; merge into a QA copy. | Correct interval count, source rows and depth range; unsupported layout fails explicitly. |
| IMP-02 | Map recovery metres/percent and RQD fraction/percent separately; compare known rows. | No percentage becomes a metre value; no extra scaling of an already normalized RQD value. |
| IMP-03 | Upload a real LAS file to its matching QA borehole; inspect curves, units and samples; merge. | Curve keys, units and depth extent match the file; existing lithology is preserved. |
| IMP-04 | Test append-only, overlapping replacement, repeated import and failed parsing on separate copies. | Predictable counts, no unintended overwrite, explicit failures and retained source audit. |
| IMP-05 | Process a known core photo/package with authoritative box/depth metadata. | Photo, depth range, original-image link and rendered aspect are correct; no guessed mapping. |
| LOG-01 | Zoom in/out, navigate the ruler and reset full depth. | Tracks remain aligned; displayed domain/range and selected interval agree. |
| LOG-02 | Open a mapped core strip and its original photo; compare aspect, depth and filename. | Correct loaded image, orientation/aspect and source association. |
| LOG-03 | Select a curve point and a lithology interval at a nearby depth. | Correct curve key/value/unit and containing interval; missing data stays explicit. |
| DISP-01 | Clone a layout, edit the clone, save and reload; cancel a second unsaved edit. | Clone persists, original remains available and cancelled changes do not persist. |
| COR-01 | Attempt correction without a reason; then save a reasoned QA annotation and reload. | Missing reason rejected; intended values and reason preserved and inspectable. |
| COR-02 | Inspect correction history, before/after values, actor/time and evidence references. | Reviewer can explain the actual change without mistaking unchanged fields for changes. |
| COR-03 | Exercise revision list/detail and restore on a dedicated copy if exposed. | New revision preserves history; original source is not overwritten; any API-only capability is labelled as such. |
| GEO-01 | Run validation and rule-based assistance; review missing curves/images and findings. | Findings are attributable and actionable; generation is not interpretation approval. |
| GEO-02 | Compare MGCA-08/09/11; change focus seam, Depth/RL alignment and reference. | Selected holes and gamma render; estimated RL/unknown coordinates remain labelled. |
| GEO-03 | Inspect Active and Historic using a genuinely approved QA fixture. | Historic membership follows approved-for-export workflow; Active is not described as realtime drilling. |
| MAP-01 | Inspect plotted holes, missing coordinates, basemap disconnection and the stated CRS. | Known coordinates locate the right holes; missing coordinates are not invented; external map failure does not block local logs. |
| EXP-01 | Export a draft with a chosen range/template; download and open it. | File opens; row count, columns, units, stages and range match the request. |
| EXP-02 | Request Approved final while at least one interval is field-submitted/unreviewed. | Request is blocked or excludes unapproved data; final label cannot disguise unreviewed observations. |
| EXP-03 | Reviewer approves a complete QA fixture, exports final, and a second person checks it. | Final scope and approval evidence agree; downstream reviewer can use the output. |
| OPS-02 | Restart the existing local services and verify database, uploads and exports. | Data persists; source/schema are unchanged; no new environment is silently substituted. |
| OPS-03 | Restore a snapshot into a separate disposable store and reopen the same records/images. | Recovery is demonstrated without replacing the working/original database. |
| REL-01 | Compare independent results and retest repaired failures before demo handover. | Each journey has evidence and an agreed disposition; blocked final approval is not presented as complete. |

## Sources and version

Test baseline: `strategy/reliance-enterprise-poc-20261123`, application revision `5c9aac699eac1e731205b270bab7913ba61b881d`, checked 30 November 2026. Behaviour must be rechecked after a source change. The local illustrated manual and execution ledger record actual outcomes; the expected outcomes above remain the acceptance contract.

Source pages at that revision: `docs/wiki/user-manual/borehole-workbench.md`, `docs/wiki/user-manual/field-pwa.md`, `docs/import-export-template-user-manual.md` and `docs/wiki/user-manual/uat-test-cases.md`. Runtime semantics were checked against `frontend/src/App.tsx`, `frontend/src/field/FieldPwaApp.tsx` and the actual local browser. The role/persona mapping describes work responsibilities; demo account privileges do not prove production access isolation.
