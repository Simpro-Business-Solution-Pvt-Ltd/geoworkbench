# Formula curves: bounded implementation proposal

Status: proposal for domain review; no formula engine or formula editor is implemented by the depth-inspection change. Checked 2026-11-30 against strategy baseline `0e9e15b906632633be7829574a6ec0bf42a31975` and the accompanying depth-inspection patch. The application source before this patch is `5c9aac699eac1e731205b270bab7913ba61b881d`.

## Feasibility and existing components

A first calculated curve is practical as a bounded feature. The existing `Curve` and `CurveSample` tables already store a curve key, label, unit, source type, JSON metadata and depth/value samples (`backend/app/db/models.py`). The API exposes that metadata (`backend/app/domains/boreholes/schemas.py`, `frontend/src/api/types.ts`). Existing track configuration, the curve catalogue, window queries and CSV/LAS export provide integration points. This is a source inspection finding, not proof that an arbitrary new source type will pass every import, display and export path.

There is no expression parser, formula definition lifecycle, dependency invalidation or formula editor in the inspected application. Existing metrics in `frontend/src/workbench/metrics/` calculate summaries; they do not create persisted user-defined curves. Reuse curve display/storage while adding an explicit calculation contract and tests. No Paperclip, agent or scheduler changes are needed.

## Recommended first delivery

Implement one saved formula producing one derived curve from existing measured curves on the same borehole. Start with arithmetic, constants and a small approved function list; evaluate a parsed expression tree with bounded size/work. Do not execute arbitrary JavaScript/Python or use unrestricted `eval`. Curve references should be quoted, for example `curve("density")`, so imported names such as `16N` are unambiguous.

Use an explicit output name, key, unit, reference depth grid and named parameters. A useful engineering proof is `curve("density") * 1000`, converting a confirmed `g/cc` source to `kg/m³`. That example is a unit conversion, not a geological interpretation. Domain formulas, coefficients and acceptable ranges need geologist approval before their results are used as evidence.

1. Preview a bounded depth range and show input units, input sample depths, valid/missing counts and calculation errors before saving.
2. Evaluate raw source samples on the chosen reference curve's measured depth grid. The first release should require matching source depths within an explicit tolerance. Missing/unmatched inputs remain missing; no extrapolation, nearest-sample substitution or implicit interpolation. Never calculate from decimated screen data.
3. Persist the derived curve separately with `source_type="formula"` and metadata for the expression, parameters and their units, source curve identities and sample revisions/fingerprints, reference grid, alignment policy, engine version, author and calculation time. Keep imported measurements intact. Only finite successful values belong in the current non-null `CurveSample.value` column; persist gap/error counts and affected ranges separately in calculation metadata.
4. Add the result through the existing curve picker and renderer. Label it **Calculated** in the catalogue and depth card. Inspection must distinguish a calculated value from a measured sample; the current card's measured-sample wording must be updated as part of formula delivery.
5. Save a versioned formula definition/calculation record and support explicit recalculation. Source replacement or edits mark results stale; stale results must be visible and excluded from accepted exports until recalculated or explicitly dispositioned. The exact persistence/migration design is still to be agreed; a JSON field alone does not provide this lifecycle.

Division by zero, invalid logarithm/square root, non-finite output, LAS null sentinels and absent inputs produce explicit gaps/errors, never zero or infinity. Start with explicit reviewed units and known conversions; do not claim automatic dimensional analysis. Never infer a gamma cps-to-API calibration from the curve label.

## Delivery slices and acceptance

| Slice | Scope | Evidence required |
| --- | --- | --- |
| Calculation and preview | Versioned definition, safe parser, bounded evaluator, reference grid, explicit units and preview endpoint/UI. | Hand-calculated aligned examples; zero and negative values; mismatched grids; gaps; division/domain errors; rejected unsupported syntax; repeatable results on large logs. |
| Persist and use | Save/recalculate result, source invalidation, calculated/stale badges, existing track integration and reviewed exports. | Reopen/reload; distinguish raw and calculated readings; source change marks stale; CSV/LAS values, units, missing values and accompanying lineage agree with preview. |

Keep cross-formula dependency graphs, automatic unit inference, arbitrary scripts, advanced resampling, multi-borehole formulas and live streaming recalculation for later work. They materially expand the engine and validation scope.

The initial feature needs no additional model or GPU memory. It is deterministic numerical work in the application. A one-curve proof is a small vertical slice; production acceptance still depends on agreed domain examples, missing-data/alignment rules, export lineage and measured performance. No delivery-time or scientific-validity claim has been established by this assessment.

## Source and version record

- Local source baseline and files are identified above. Additional inspected paths: `backend/app/domains/boreholes/service.py` (`curve_sample_window`), `backend/app/domains/exports/service.py` (curve CSV/LAS export), `frontend/src/workbench/tracks/curve/` (rendering/window data) and `frontend/src/workbench/core/depthInspectionModel.ts` (this patch's measured depth lookup).
- Installed frontend: React/React DOM 19.2.6, Vite 6.4.2, Vitest 3.2.7. Checked 2026-11-30. The React primary documentation for [createPortal](https://react.dev/reference/react-dom/createPortal) and [useLayoutEffect](https://react.dev/reference/react/useLayoutEffect) supports the inspection overlay's positioning outside clipped tracks. The documentation site currently identifies React 19.3, so it is not an exact 19.2.6 documentation snapshot; the installed APIs were also compiled and exercised locally.
- No parser dependency has been selected or installed. Review the maintained upstream documentation and license of any proposed library at implementation time. Scientific formula selection and realistic performance limits remain unverified.
