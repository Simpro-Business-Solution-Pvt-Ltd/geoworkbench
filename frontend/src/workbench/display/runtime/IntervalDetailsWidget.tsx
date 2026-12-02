import { useEffect, useMemo, useState } from "react";

import { useWorkbenchStore } from "../workbenchStore";
import {
  correctionChangePreview,
  correctionFieldSummary,
  intervalStageLabel,
  isCorrectedInterval,
} from "./correctionDisplay";
import { FloatingIntervalEditor } from "./FloatingIntervalEditor";
import { buildBoreholeMetadata, MetadataField } from "./intervalMetadata";
import { RuntimeWidgetFrame } from "./RuntimeWidgetFrame";
import type { DisplayRuntimeProps } from "./runtimeTypes";
import { intervalAtDepth as findIntervalAtDepth } from "../../core/depthInspectionModel";
import { useUserPreferences } from "../../../preferences/preferencesStore";
import { useCan } from "../../../auth/permissionsStore";
import { formatDepthFixed, formatDepthRange } from "../../../preferences/userPreferences";

/** Runtime parameters captured with a field interval in the PWA, e.g. "Water level: 8.2 m · Drilling status: Drilling". */
function runtimeParameterText(attributes: Record<string, unknown> | null | undefined): string | null {
  const parameters = attributes?.runtime_parameters;
  if (!Array.isArray(parameters) || !parameters.length) return null;
  return parameters
    .map((item) => {
      const parameter = item as { name?: unknown; value?: unknown; unit?: unknown };
      const unit = parameter.unit ? ` ${String(parameter.unit)}` : "";
      return `${String(parameter.name ?? "")}: ${String(parameter.value ?? "")}${unit}`;
    })
    .join(" · ");
}

function metadataText(attributes: Record<string, unknown> | null | undefined, key: string): string {
  const value = attributes?.[key];
  if (value === null || value === undefined || value === "") return "-";
  return String(value);
}

function formatAuditTime(value: string): string {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}

function auditFieldSummary(audit: { after_values: Record<string, unknown> }): string {
  return correctionFieldSummary(audit);
}

export function IntervalDetailsWidget({ title, ...props }: DisplayRuntimeProps & { title: string }) {
  const selectedDepth = useWorkbenchStore((state) => state.selectedDepth);
  const preferences = useUserPreferences();
  const canEdit = useCan("workspace.edit");
  const setSelectedInterval = useWorkbenchStore((state) => state.setSelectedInterval);
  const intervalAtDepth = useMemo(() => {
    if (selectedDepth === null) return null;
    return findIntervalAtDepth(props.data.lithology_intervals, selectedDepth);
  }, [props.data.lithology_intervals, selectedDepth]);
  const coreImageAtDepth = useMemo(() => {
    if (selectedDepth === null) return null;
    return (
      props.data.core_images.find(
        (image) =>
          image.from_depth !== null &&
          image.to_depth !== null &&
          image.from_depth <= selectedDepth &&
          image.to_depth >= selectedDepth,
      ) ?? null
    );
  }, [props.data.core_images, selectedDepth]);
  const interval = selectedDepth !== null ? intervalAtDepth : props.selectedInterval;
  const coreImage = selectedDepth !== null ? coreImageAtDepth : props.selectedCoreImage;
  const correctionAudits = useMemo(
    () => (interval ? (props.data.correction_audits ?? []).filter((audit) => audit.interval_id === interval.id) : []),
    [interval, props.data.correction_audits],
  );
  const latestCorrection = correctionAudits[0] ?? null;
  const boreholeMetadata = buildBoreholeMetadata(props.data);
  const [editorOpen, setEditorOpen] = useState(false);

  useEffect(() => {
    if (selectedDepth === null || props.selectedInterval?.id === intervalAtDepth?.id) return;
    setSelectedInterval(intervalAtDepth);
  }, [intervalAtDepth, props.selectedInterval?.id, selectedDepth, setSelectedInterval]);

  return (
    <>
      <RuntimeWidgetFrame title={title}>
        {!interval && (
          <div className="empty">
            {selectedDepth !== null
              ? `No lithology interval at ${formatDepthFixed(selectedDepth, preferences)}.`
              : "Select an interval or curve point."}
          </div>
        )}
        {interval && (
          <>
            <div className={`interval-card ${isCorrectedInterval(interval) ? "corrected" : ""}`}>
              <small>
                {selectedDepth !== null ? `Ruler depth ${formatDepthFixed(selectedDepth, preferences)}` : "Selected interval"} ·{" "}
                {selectedDepth !== null ? "containing interval" : "stored selection"}
              </small>
              <strong>
                {formatDepthRange(interval.from_depth, interval.to_depth, preferences)}
              </strong>
              <span>
                {interval.lithology_code} · {interval.lithology_label}
              </span>
              <small>
                {intervalStageLabel(interval)} · source row {interval.source_row ?? "-"}
              </small>
            </div>
            <div className={`correction-status-card ${isCorrectedInterval(interval) ? "corrected" : ""}`}>
              <div>
                <span>Interpretation stage</span>
                <strong>{intervalStageLabel(interval)}</strong>
              </div>
              <div>
                <span>Latest correction</span>
                <strong>
                  {latestCorrection
                    ? `${auditFieldSummary(latestCorrection)} · ${formatAuditTime(latestCorrection.changed_at)}`
                    : "No manual correction saved"}
                </strong>
              </div>
              {latestCorrection && <small>{correctionChangePreview(latestCorrection)}</small>}
            </div>
            <div className="field-grid">
              <MetadataField label="Thickness" value={formatDepthFixed(interval.to_depth - interval.from_depth, preferences)} />
              <MetadataField label="Data stage" value={intervalStageLabel(interval)} />
              <MetadataField label="Stage source" value={metadataText(interval.attributes, "stage_source_type")} />
              <MetadataField label="Logged color" value={interval.logged_color || "-"} />
              <MetadataField label="Seam" value={interval.seam_name || "-"} />
              <MetadataField
                label="Recovery"
                value={`${interval.recovery ?? "-"} m ${interval.recovery_percent ? `(${interval.recovery_percent}%)` : ""}`}
              />
              <MetadataField label="RQD" value={interval.rqd !== null ? `${Math.round(interval.rqd * 100)}%` : "-"} />
              <MetadataField label="Core box" value={coreImage ? `Box ${coreImage.box_number}` : "-"} />
              <MetadataField label="Features" value={interval.structural_features || "-"} full />
              <MetadataField label="Remarks" value={interval.remark || "-"} full />
              {runtimeParameterText(interval.attributes) && (
                <MetadataField label="Runtime parameters (field)" value={runtimeParameterText(interval.attributes) ?? "-"} full />
              )}
              <MetadataField
                label="Source"
                value={`${props.data.source_workbook || "-"} · sheet ${props.data.source_sheet || "-"} · row ${interval.source_row ?? "-"}`}
                full
              />
            </div>
            {coreImage && (
              <button
                type="button"
                className="core-preview"
                onClick={() => props.onSelectImage(coreImage)}
              >
                <img src={coreImage.url} alt={`Corebox ${coreImage.box_number}`} />
                <span>
                  Corebox {coreImage.box_number} ·{" "}
                  {coreImage.from_depth !== null && coreImage.to_depth !== null
                    ? formatDepthRange(coreImage.from_depth, coreImage.to_depth, preferences)
                    : "depth not mapped"}
                </span>
              </button>
            )}
            <div className="interval-actions">
              {canEdit && (
                <button
                  type="button"
                  onClick={() => {
                    setSelectedInterval(interval);
                    setEditorOpen(true);
                  }}
                >
                  Edit correction
                </button>
              )}
            </div>
            <details className="metadata-collapsible">
              <summary>Borehole metadata</summary>
              <div className="field-grid metadata-grid">
                {boreholeMetadata.map((item) => (
                  <MetadataField key={item.label} label={item.label} value={item.value} />
                ))}
              </div>
            </details>
            <details className="metadata-collapsible">
              <summary>Correction history</summary>
              {correctionAudits.length === 0 && <div className="empty compact-empty">No saved corrections for this interval.</div>}
              {correctionAudits.slice(0, 5).map((audit) => (
                <div key={audit.id} className="audit-row">
                  <strong>{auditFieldSummary(audit)}</strong>
                  <span>
                    {audit.changed_by} · {formatAuditTime(audit.changed_at)}
                  </span>
                  <small>{correctionChangePreview(audit)}</small>
                </div>
              ))}
            </details>
          </>
        )}
      </RuntimeWidgetFrame>
      {interval && editorOpen && (
        <FloatingIntervalEditor
          interval={interval}
          intervalSaving={props.intervalSaving}
          onClose={() => setEditorOpen(false)}
          onSaveInterval={(patch) => {
            props.onSaveInterval(interval.id, patch);
            setEditorOpen(false);
          }}
        />
      )}
    </>
  );
}
