import { useLayoutEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";

import type { BoreholeWorkbench } from "../../../api/types";
import { formatReading, intervalAtDepth } from "../../core/depthInspectionModel";
import type { CurveSampleTrackObject } from "./curveHitTestModel";

type Sample = NonNullable<CurveSampleTrackObject["relatedSamples"]>[number];

export function CurveHoverTooltip({ data, hit, samples }: {
  data: BoreholeWorkbench;
  hit: CurveSampleTrackObject;
  samples: Sample[];
}) {
  const panel = useRef<HTMLDivElement>(null);
  const [position, setPosition] = useState({ left: 12, top: 12 });
  const depth = hit.pointerDepth ?? hit.depth;
  const interval = intervalAtDepth(data.lithology_intervals, depth);
  const x = hit.pointerX ?? 0;
  const y = hit.pointerY ?? 0;

  useLayoutEffect(() => {
    const element = panel.current;
    if (!element) return;
    function place() {
      if (!element) return;
      const { width, height } = element.getBoundingClientRect();
      setPosition({
        left: Math.max(12, Math.min(x + 14, window.innerWidth - width - 12)),
        top: Math.max(12, Math.min(y + 14, window.innerHeight - height - 12)),
      });
    }
    place();
    const observer = new ResizeObserver(place);
    observer.observe(element);
    window.addEventListener("resize", place);
    return () => { observer.disconnect(); window.removeEventListener("resize", place); };
  }, [x, y]);

  return createPortal(
    <div ref={panel} role="tooltip" className="curve-tooltip compact" style={position}>
      <b>Depth {depth.toFixed(3)} m</b>
      <p>{interval ? `${interval.lithology_label} · ${interval.from_depth}–${interval.to_depth} m` : "No lithology interval"}</p>
      <table><thead><tr><th>Curve</th><th>Value</th><th>Sample m</th></tr></thead><tbody>
        {samples.slice(0, 4).map((item) => <tr key={item.curve.key}>
          <th scope="row">{item.curve.label}<small>{item.curve.unit}</small></th>
          <td>{formatReading(item.sample.value)}</td><td>{item.sample.depth.toFixed(3)}</td>
        </tr>)}
      </tbody></table>
      <small>{samples.length > 4 ? `+${samples.length - 4} more · ` : ""}Plot preview · click depth for raw readings</small>
    </div>, document.body,
  );
}
