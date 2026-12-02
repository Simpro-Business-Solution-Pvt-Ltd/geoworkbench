import { tickStep, ticks } from "d3-array";
import { format } from "d3-format";

export type DepthTick = {
  depth: number;
  label: string;
  major: boolean;
};

function formatDepth(depth: number, step: number, unitLabel: string): string {
  const safeStep = Math.abs(step) || 1;
  const decimals = safeStep < 1 ? Math.min(3, Math.ceil(-Math.log10(safeStep))) : safeStep < 10 ? 1 : 0;
  return `${format(`.${decimals}f`)(depth)}${unitLabel}`;
}

export function generateDepthTicks(args: {
  fromDepth: number;
  toDepth: number;
  targetPixelSpacing: number;
  pixelsPerMeter: number;
  /** Display units per metre (3.28 for feet). Ticks fall on round numbers of the display unit. */
  unitFactor?: number;
  unitLabel?: string;
}): DepthTick[] {
  const factor = args.unitFactor ?? 1;
  const unitLabel = args.unitLabel ?? "m";
  // Rounded so 30.48 m reads as exactly 100 ft rather than 99.9999 ft and keeps its end tick.
  const fromDisplay = Number((args.fromDepth * factor).toFixed(6));
  const toDisplay = Number((args.toDepth * factor).toFixed(6));
  const span = Math.max(0.001, args.toDepth - args.fromDepth);
  const targetTickCount = Math.max(2, Math.ceil((span * Math.max(0.001, args.pixelsPerMeter)) / args.targetPixelSpacing));
  const minorStep = Math.abs(tickStep(fromDisplay, toDisplay, targetTickCount)) || 1;
  const majorStep = minorStep * 5;
  const ticks: DepthTick[] = [];

  for (const displayDepth of ticksForRange(fromDisplay, toDisplay, targetTickCount)) {
    const roundedDisplay = Number(displayDepth.toFixed(4));
    const major = Math.abs((roundedDisplay / majorStep) - Math.round(roundedDisplay / majorStep)) < 0.0001;
    ticks.push({
      depth: factor === 1 ? roundedDisplay : roundedDisplay / factor,
      label: formatDepth(roundedDisplay, minorStep, unitLabel),
      major,
    });
    if (ticks.length > span * 10 + 1000) break;
  }

  return ticks;
}

function ticksForRange(fromDepth: number, toDepth: number, targetTickCount: number) {
  const values = ticks(fromDepth, toDepth, targetTickCount);
  if (values.length > 0) return values;
  return [fromDepth, toDepth];
}
