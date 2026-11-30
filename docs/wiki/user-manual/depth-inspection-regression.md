# Depth cross-section regression guide

Checked on Geekom on 2026-11-30 with the production frontend at `http://127.0.0.1:4173` and the retained private QA database copy, schema `0017_source_file_photo_idempotency`. Record the strategy commit actually built. This change extends the earlier 31-case manual; it does not close its unrelated export, correction-history, offline or device findings.

## Independent repeat

Use your own database/assets copy and the [parallel developer setup](parallel-developer-test-pack.md). Do not mutate source boreholes for these cases. Screenshot/data evidence stays in the approved private delivery location.

| Case | Action | Expected |
| --- | --- | --- |
| DEP-01 | Open PBH-62 and click lithology at a depth inside an interval. | Card shows borehole, clicked depth, containing interval, all three curves, units, actual sample depths and offsets. PBH-62 curves in this snapshot are synthetic and labelled accordingly. |
| DEP-02 | Close with ×; click the same depth; close with Escape; reopen and click outside. | Each closure removes the card, preserves selected depth, and permits reopening. Clicking a curve uses clicked depth rather than its nearest sample's depth. |
| DEP-03 | Hover a curve, turn Tooltips off, then explicitly click a depth. Drag a range and reset Full depth. | Hover clears when leaving and respects tooltip mode; explicit inspection works with hover disabled; dragging zooms without opening a card. |
| DEP-04 | Open MGCA-08. Inspect inside imported LAS coverage and compare each card row with the raw point-window API or database. | Seven curves, source `las`; each value, unit and sample depth agrees with its source. Point windows return only raw neighbours rather than a whole log. At 627.425 m in the retained snapshot, the nearest samples are 627.420 m (Δ 0.005 m): density 2.38963 g/cc; gamma 106.85 API; resistivity 148.255 ohm.m. Record your own clicked depth. |
| DEP-05 | Inspect near MGCA-08's collar, before resistivity, point resistance and SP coverage. Open a QA borehole with no imported curves. | Three absent-coverage rows are explicit, never extrapolated or zero. The other borehole says no curves imported. Changing borehole closes the previous card. |
| DEP-06 | Induce one point-window failure only in your isolated browser/test harness. | That row says Could not load while other rows can resolve. Loading is visible; errors do not become measurements. |
| DEP-07 | Hover near the bottom edge, open the seven-curve card in both themes, resize to 430×932 and scroll its table. | Overlay remains inside viewport; × remains reachable; all rows are accessible through internal scrolling. Desktop resizing does not qualify a physical phone or installed PWA. |
| DEP-08 | Repeat unit tests for shared boundaries, interval gaps/final bottom, zero values, non-finite data, missing coverage and a large sample gap. | Boundary selects the lower interval; gaps remain empty; no interpolation/extrapolation is reported as measurement. A large nearest-sample offset remains visible. |
| DEP-09 | Change depth or close the card while point requests are pending; rapidly change viewport. | Unused requests abort. Reopening still resolves data; cancellation does not appear as a measurement or a persistent row error. |

## Geekom evidence and limits

Focused browser checks cover PBH-62, real imported MGCA-08 LAS curves and a QA field borehole without curves. Checks use an isolated Chrome context and the production preview. Automated tests and browser checks must be recorded against the final source revision in the private run manifest. The raw comparison is to retained imported database samples; this does not certify the original instruments or the correctness of source-file units/calibrations.

The point card makes one query per available curve when opened. Slow API responses remain visibly loading; it is not an instantaneous/offline contract. Hover uses plotted preview data and is labelled accordingly. No formula engine is enabled; its [implementation proposal](../architecture/formula-curves-proposal.md) is separate.

Viewport and point-window queries now pass the query library's AbortSignal to fetch, so unused requests are cancelled. The installed library is TanStack React Query 5.100.11; its [official v5 cancellation guide](https://tanstack.com/query/v5/docs/react/guides/query-cancellation), checked 2026-11-30, describes this behaviour. That live v5 guide is not a patch-specific snapshot. The cancellation path is covered by a client regression test and the local browser run.
