import { useCallback, useMemo } from "react";

import type { BoreholeWorkbench, DisplayTrack } from "../../../api/types";
import type { LogTrackContext } from "../../core/logTrackContext";
import { numericRendererSetting } from "../../core/rendererSettings";
import { TrackFrame } from "../../core/TrackFrame";
import { useWorkbenchStore } from "../../display/workbenchStore";
import { buildCurveSampleHit, curveHitBelongsToTrack } from "./curveHitTestModel";
import type { TrackObject } from "../../core/trackObject";
import { buildCurveRenderModels, strokeDasharray } from "./curveRenderModel";
import { useCurveWindowData } from "./useCurveWindowData";
import { CurveHoverTooltip } from "./CurveHoverTooltip";
import { curveUnitWarnings } from "../../core/depthInspectionModel";
import { useUserPreferences } from "../../../preferences/preferencesStore";
import { convertCurveReading } from "../../../preferences/userPreferences";

type Props = {
  data: BoreholeWorkbench;
  track: DisplayTrack;
  context: LogTrackContext;
};

export function CurveTrack({ data, track, context }: Props) {
  const { scale } = context;
  const tooltipsEnabled = useWorkbenchStore((state) => state.tooltipsEnabled);
  const hiddenRuntimeCurves = useWorkbenchStore((state) => state.hiddenRuntimeCurves);
  const depthInspectionOpen = useWorkbenchStore((state) => state.depthInspectionOpen);
  const preferences = useUserPreferences();
  const { configuredCurves, curves } = useCurveWindowData({
    data,
    track,
    visibleDepthSpan: context.visibleDepthSpan,
  });
  const runtimeVisibleConfiguredCurves = useMemo(
    () => configuredCurves.filter((curve) => !hiddenRuntimeCurves[curve.curveKey]),
    [configuredCurves, hiddenRuntimeCurves],
  );
  const runtimeVisibleCurves = useMemo(
    () => curves.filter((curve) => !hiddenRuntimeCurves[curve.curve.key]),
    [curves, hiddenRuntimeCurves],
  );
  const renderModels = useMemo(
    () =>
      buildCurveRenderModels(runtimeVisibleCurves, scale, {
        minYPixelSpacing: numericRendererSetting(track, "minYPixelSpacing", 1.5),
      }),
    [runtimeVisibleCurves, scale, track],
  );
  // Only the track that owns the hovered sample re-renders on hover; the others select null and stay put.
  const hit = useWorkbenchStore(
    useCallback(
      (state: { hoveredObject: TrackObject | null }) =>
        curveHitBelongsToTrack(state.hoveredObject, runtimeVisibleCurves) ? state.hoveredObject : null,
      [runtimeVisibleCurves],
    ),
  );
  const previewSamples = (hit?.relatedSamples ?? (hit ? [hit] : []))
    .filter((item) => runtimeVisibleConfiguredCurves.some((config) => config.curveKey === item.curve.key && config.tooltipEnabled !== false));

  return (
    <TrackFrame
      data={data}
      track={track}
      context={context}
      className="curve-track"
      headerDetail={
        <div className="curve-header-stack">
          {configuredCurves.map((curve) => {
            // Scale ends and unit follow the density and hole-size preferences; the plot itself is unchanged.
            const storedUnit = data.curves.find((item) => item.key === curve.curveKey)?.unit ?? curve.unit;
            const min = convertCurveReading(curve.scale.min, storedUnit, preferences);
            const max = convertCurveReading(curve.scale.max, storedUnit, preferences);
            const stored = data.curves.find((item) => item.key === curve.curveKey);
            const warnings = stored ? curveUnitWarnings(stored) : [];
            return (
            <div key={curve.curveKey} className="curve-header-row">
              <span className="curve-header-min">{formatScaleValue(min.value)}</span>
              <span className="curve-header-line">
                <i style={{ background: curve.color }} />
                <b style={{ color: hiddenRuntimeCurves[curve.curveKey] ? "var(--gw-muted)" : curve.color }}>
                  {curve.label}
                </b>
                <small>{min.unit || curve.unit}</small>
                {warnings.length > 0 && <small className="unit-warning" title={warnings.join("\n")} aria-label={warnings.join(" ")}>⚠</small>}
              </span>
              <span className="curve-header-max">{formatScaleValue(max.value)}</span>
            </div>
            );
          })}
        </div>
      }
      hitTest={({ depth }) => buildCurveSampleHit(runtimeVisibleCurves, scale, depth)}
    >
      <svg className="curve-svg" preserveAspectRatio="none" viewBox="0 0 100 100">
        {renderModels.map((model) => {
          return (
            <polyline
              key={model.curveKey}
              points={model.polylinePoints}
              fill="none"
              stroke={model.color}
              strokeWidth="0.8"
              strokeDasharray={strokeDasharray(model.lineStyle)}
              vectorEffect="non-scaling-stroke"
            />
          );
        })}
      </svg>
      {tooltipsEnabled && !depthInspectionOpen && track.interaction?.tooltipEnabled !== false && hit && previewSamples.length > 0 && (
        <CurveHoverTooltip data={data} hit={hit} samples={previewSamples} />
      )}
    </TrackFrame>
  );
}

function formatScaleValue(value: number) {
  if (Math.abs(value) >= 100) return value.toFixed(0);
  if (Math.abs(value) >= 10) return value.toFixed(1).replace(/\.0$/, "");
  return value.toFixed(2).replace(/\.?0+$/, "");
}
