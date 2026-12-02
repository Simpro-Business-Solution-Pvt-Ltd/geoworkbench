import { useMemo } from "react";
import { keepPreviousData, useQueries, type UseQueryResult } from "@tanstack/react-query";

import { getCurveSampleWindow } from "../../../api/client";
import type { BoreholeWorkbench, CurveSampleWindow, DisplayTrack } from "../../../api/types";
import type { DepthSpan } from "../../core/depthDomain";
import { numericRendererSetting } from "../../core/rendererSettings";
import {
  curveWindowQueryIdentity,
  curveWindowQueryKey,
  resolveConfiguredCurves,
  shouldUseWindowedCurveSamples,
} from "./curveWindowData";

const DEFAULT_MAX_WINDOW_SAMPLES = 4000;

type UseCurveWindowDataArgs = {
  data: BoreholeWorkbench;
  track: DisplayTrack;
  visibleDepthSpan: DepthSpan;
};

export function useCurveWindowData({ data, track, visibleDepthSpan }: UseCurveWindowDataArgs) {
  const configuredCurves = useMemo(
    () => track.curves?.filter((curve) => curve.visible) ?? [],
    [track.curves],
  );
  const useWindowedSamples = shouldUseWindowedCurveSamples(track);
  // A log track is at most a few thousand pixels tall, so fetching every sample (80k+ for a full log, ~2.5 MB
  // per curve) only slowed loading. The server keeps each bucket minimum and maximum, so peaks survive.
  // Zooming in narrows the window and returns full resolution again.
  const maxSamples = numericRendererSetting(track, "maxWindowSamples", DEFAULT_MAX_WINDOW_SAMPLES);
  const identities = useMemo(
    () =>
      configuredCurves.map((curve) =>
        curveWindowQueryIdentity(data.id, curve.curveKey, visibleDepthSpan, maxSamples),
      ),
    [configuredCurves, data.id, maxSamples, visibleDepthSpan],
  );
  const queries = useQueries({
    queries: identities.map((identity) => ({
      queryKey: curveWindowQueryKey(identity),
      queryFn: ({ signal }: { signal: AbortSignal }) =>
        getCurveSampleWindow(
          identity.boreholeId,
          identity.curveKey,
          identity.fromDepth,
          identity.toDepth,
          identity.maxSamples,
          signal,
        ),
      enabled:
        useWindowedSamples &&
        data.curves.some((curve) => curve.key === identity.curveKey),
      placeholderData: keepPreviousData,
      staleTime: 5_000,
    })),
    combine: combineCurveWindows,
  });
  const windowsByCurveKey = useMemo(() => new Map(Object.entries(queries.windows)), [queries.windows]);

  // Memoised so the render model (polyline building over every sample) is not redone on unrelated re-renders.
  const curves = useMemo(
    () => resolveConfiguredCurves(data.curves, configuredCurves, windowsByCurveKey),
    [configuredCurves, data.curves, windowsByCurveKey],
  );

  return {
    configuredCurves,
    curves,
    isFetching: queries.isFetching,
    useWindowedSamples,
  };
}

// A module-level combine lets react-query keep the same result object until a window actually changes,
// so the curves and their render models are not rebuilt on every render.
function combineCurveWindows(results: UseQueryResult<CurveSampleWindow>[]) {
  const windows: Record<string, CurveSampleWindow> = {};
  for (const result of results) {
    if (result.data) windows[result.data.key] = result.data;
  }
  return { windows, isFetching: results.some((result) => result.isFetching) };
}
