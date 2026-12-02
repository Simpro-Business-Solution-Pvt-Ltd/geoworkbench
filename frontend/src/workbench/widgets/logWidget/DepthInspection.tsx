import { useEffect, useId, useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { useQueries } from "@tanstack/react-query";

import { getCurveSampleWindow } from "../../../api/client";
import type { BoreholeWorkbench } from "../../../api/types";
import { curveWindowQueryKey } from "../../tracks/curve/curveWindowData";
import { curveUnitWarnings, formatReading, intervalAtDepth, readingAtDepth } from "../../core/depthInspectionModel";
import { useUserPreferences } from "../../../preferences/preferencesStore";
import { convertCurveReading, curveDisplayUnit, formatDepthFixed, formatDepthRange, toDisplayDepth } from "../../../preferences/userPreferences";

type Props = {
  data: BoreholeWorkbench;
  depth: number;
  anchor: { x: number; y: number };
  onClose: () => void;
};

export function DepthInspection({ data, depth, anchor, onClose }: Props) {
  const panel = useRef<HTMLElement>(null);
  const close = useRef<HTMLButtonElement>(null);
  const titleId = useId();
  const [position, setPosition] = useState({ left: 12, top: 12 });
  const preferences = useUserPreferences();
  const interval = intervalAtDepth(data.lithology_intervals, depth);
  const queries = useQueries({
    queries: data.curves.map((curve) => ({
      queryKey: curveWindowQueryKey({ boreholeId: data.id, curveKey: curve.key, fromDepth: depth, toDepth: depth, maxSamples: null }),
      // A zero-width window returns raw neighbouring samples, never a whole log or a rendered interpolation.
      queryFn: ({ signal }: { signal: AbortSignal }) => getCurveSampleWindow(data.id, curve.key, depth, depth, null, signal),
      staleTime: 5_000,
      retry: false,
    })),
  });

  useLayoutEffect(() => {
    const previous = document.activeElement;
    close.current?.focus({ preventScroll: true });
    return () => {
      if (panel.current?.contains(document.activeElement) && previous instanceof HTMLElement && previous.isConnected) {
        previous.focus({ preventScroll: true });
      }
    };
  }, []);

  useEffect(() => {
    function key(event: KeyboardEvent) {
      if (event.key === "Escape" && !event.defaultPrevented) {
        event.preventDefault();
        onClose();
      }
    }
    function outside(event: PointerEvent) {
      if (event.target instanceof Node && !panel.current?.contains(event.target)) onClose();
    }
    document.addEventListener("keydown", key);
    document.addEventListener("pointerdown", outside);
    return () => {
      document.removeEventListener("keydown", key);
      document.removeEventListener("pointerdown", outside);
    };
  }, [onClose]);

  useLayoutEffect(() => {
    const element = panel.current;
    if (!element) return;
    function place() {
      if (!element) return;
      const { width, height } = element.getBoundingClientRect();
      const left = anchor.x + width + 16 < window.innerWidth ? anchor.x + 12 : anchor.x - width - 12;
      setPosition({
        left: Math.max(12, Math.min(left, window.innerWidth - width - 12)),
        top: Math.max(12, Math.min(anchor.y - 24, window.innerHeight - height - 12)),
      });
    }
    place();
    const observer = new ResizeObserver(place);
    observer.observe(element);
    window.addEventListener("resize", place);
    return () => { observer.disconnect(); window.removeEventListener("resize", place); };
  }, [anchor.x, anchor.y]);

  return createPortal(
    <section ref={panel} className="depth-inspection" role="dialog" aria-modal="false" aria-labelledby={titleId} style={position}>
      <header className="depth-inspection-header">
        <div><small>{data.code}</small><h3 id={titleId}>Depth cross-section <span>{formatDepthFixed(depth, preferences, 3)}</span></h3></div>
        <button ref={close} type="button" aria-label="Close depth cross-section" onClick={onClose}>×</button>
      </header>
      <div className="depth-inspection-body">
        {interval ? (
          <div className="depth-inspection-interval">
            <i style={{ background: interval.display_color ?? "#80909b" }} />
            <div><strong>{interval.lithology_label}</strong><span>{formatDepthRange(interval.from_depth, interval.to_depth, preferences)} · {interval.lithology_code || "No code"}{interval.seam_name ? ` · Seam ${interval.seam_name}` : ""}</span></div>
          </div>
        ) : <p className="depth-inspection-empty">No lithology interval at this depth.</p>}
        <p className="depth-inspection-help">Nearest measured samples. Sample depth and offset are shown; values are not interpolated.</p>
        {data.curves.length ? (
          <table className="depth-inspection-table">
            <caption>All {data.curves.length} available curves</caption>
            <thead><tr><th>Curve</th><th>Value</th><th>Unit</th><th>Sample {preferences.depthUnit}</th></tr></thead>
            <tbody>{data.curves.map((curve, index) => {
              const query = queries[index];
              const reading = query.data ? readingAtDepth(query.data.samples, depth) : null;
              const shown = reading ? convertCurveReading(reading.sample.value, curve.unit, preferences) : null;
              const warnings = curveUnitWarnings(curve);
              return <tr key={curve.key}>
                <th scope="row"><span>{curve.label}</span><small>{curve.key} · {curve.source_type}</small></th>
                {query.isError ? <td colSpan={3}>Could not load</td> : !query.data ? <td colSpan={3}>Loading…</td> : !reading ? <td colSpan={3}>No sample coverage</td> : <>
                  <td title={`Stored: ${reading.sample.value} ${curve.unit ?? ""}`}>{formatReading(shown?.value ?? reading.sample.value)}</td>
                  <td>
                    {curveDisplayUnit(curve.unit, preferences) || "—"}
                    {warnings.length > 0 && <span className="unit-warning" title={warnings.join("\n")} aria-label={warnings.join(" ")}> ⚠</span>}
                  </td>
                  <td>{toDisplayDepth(reading.sample.depth, preferences).toFixed(3)}<small>Δ {toDisplayDepth(reading.distance, preferences).toFixed(3)}</small></td>
                </>}
              </tr>;
            })}</tbody>
          </table>
        ) : <p className="depth-inspection-empty">No curves imported for this borehole.</p>}
      </div>
      <footer>Click another depth to inspect it · Esc or × to close</footer>
    </section>, document.body,
  );
}
