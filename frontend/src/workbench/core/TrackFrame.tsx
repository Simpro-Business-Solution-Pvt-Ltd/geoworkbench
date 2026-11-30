import { type CSSProperties, type MouseEvent, type PointerEvent, type ReactNode } from "react";

import type { BoreholeWorkbench, DisplayTrack } from "../../api/types";
import type { LogTrackContext } from "./logTrackContext";
import type { DepthScale } from "./depthScale";
import { emptyTrackObject, type TrackObject, type TrackPointerEvent } from "./trackObject";
import { objectForTrackPointerEvent, shouldEmitTrackPointerEvent } from "./trackInteractionPolicy";
import { isTrackHeaderTarget, resolveTrackPointerFromClient } from "./trackPointerMapping";

type Props = {
  data: BoreholeWorkbench;
  track: DisplayTrack;
  context?: LogTrackContext;
  scale?: DepthScale;
  children: ReactNode;
  headerDetail?: ReactNode;
  className?: string;
  widthStyle?: number | string;
  hitTest?: (args: { depth: number; localX: number; localY: number }) => TrackObject | null;
  onTrackEvent?: (event: TrackPointerEvent) => void;
};

export function TrackFrame({
  data,
  track,
  context,
  scale: explicitScale,
  children,
  headerDetail,
  className,
  widthStyle,
  hitTest,
  onTrackEvent: explicitOnTrackEvent,
}: Props) {
  const scale = context?.scale ?? explicitScale;
  const onTrackEvent = context?.dispatchTrackEvent ?? explicitOnTrackEvent;
  const resolvedWidth = context ? context.widthForTrack(track) : (widthStyle ?? track.width);
  const headerHeight = context?.headerHeight;
  const headerStyle: CSSProperties | undefined = headerHeight ? { height: headerHeight } : undefined;
  const bodyStyle: CSSProperties | undefined = headerHeight ? { top: headerHeight } : undefined;

  function emit(type: TrackPointerEvent["type"], event: MouseEvent<HTMLDivElement> | PointerEvent<HTMLDivElement>) {
    if (!scale || !onTrackEvent) return;
    if (isTrackHeaderTarget(event.target)) return;
    if (!shouldEmitTrackPointerEvent(track, type)) return;
    const body = event.currentTarget.querySelector<HTMLElement>(".track-body");
    const bounds = body?.getBoundingClientRect() ?? event.currentTarget.getBoundingClientRect();
    const pointer = context?.resolvePointerFromClient(event.clientX, event.clientY, bounds);
    const { localX, localY, depth } = pointer
      ? { localX: pointer.localX, localY: pointer.localY, depth: pointer.depth }
      : resolveTrackPointerFromClient(scale, event.clientX, event.clientY, bounds);
    const fallbackObject = emptyTrackObject(depth);
    const hitObject = hitTest?.({ depth, localX, localY }) ?? fallbackObject;
    const resolvedObject = objectForTrackPointerEvent(track, type, hitObject, fallbackObject);
    const object = resolvedObject.kind === "curve-sample"
      ? { ...resolvedObject, pointerX: event.clientX, pointerY: event.clientY }
      : resolvedObject;
    onTrackEvent({
      type,
      trackId: track.id,
      trackType: track.type,
      depth,
      localX,
      localY,
      object,
      nativeEvent: event,
    });
  }

  return (
    <div
      className={`track ${className ?? ""}`}
      data-track-id={track.id}
      data-track-type={track.type}
      style={{ width: resolvedWidth }}
      onPointerDown={(event) => {
        if (event.button !== 0) return;
        if (isTrackHeaderTarget(event.target)) return;
        event.currentTarget.setPointerCapture(event.pointerId);
        emit("dragstart", event);
      }}
      onPointerMove={(event) => emit(event.buttons === 1 ? "drag" : "hover", event)}
      onPointerUp={(event) => {
        if (event.button !== 0) return;
        emit("dragend", event);
        if (event.currentTarget.hasPointerCapture(event.pointerId)) {
          event.currentTarget.releasePointerCapture(event.pointerId);
        }
      }}
      onPointerCancel={(event) => {
        if (event.currentTarget.hasPointerCapture(event.pointerId)) {
          event.currentTarget.releasePointerCapture(event.pointerId);
        }
      }}
      onContextMenu={(event) => {
        event.preventDefault();
        emit("contextmenu", event);
      }}
    >
      <div className="track-title" style={headerStyle}>
        <span className="track-title-text" title={track.title}>
          {track.title}
        </span>
        {headerDetail}
      </div>
      <div className="track-body" style={bodyStyle}>{children}</div>
      <span className="sr-only">{data.code}</span>
    </div>
  );
}
