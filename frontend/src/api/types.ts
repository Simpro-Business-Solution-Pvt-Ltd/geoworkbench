export type BoreholeListItem = {
  id: number;
  code: string;
  title: string;
  total_depth: number;
  workflow_status: string;
  site_code: string;
  project_code: string;
  coordinates?: {
    system: string;
    x: number;
    y: number;
    x_label: string;
    y_label: string;
  } | null;
};

export type BoreholeCreate = {
  project_code: string;
  project_name?: string | null;
  site_code: string;
  site_name?: string | null;
  borehole_code: string;
  title?: string | null;
  total_depth?: number;
  state?: string | null;
  workflow_status?: string;
  coalgrid_easting?: number | null;
  coalgrid_northing?: number | null;
  utm_easting?: number | null;
  utm_northing?: number | null;
  reduced_level?: number | null;
  water_level?: number | null;
  coordinate_system?: string | null;
};

export type User = {
  id: number;
  username: string;
  display_name: string;
  role: string;
  email: string | null;
  auth_provider: string;
  mobile_number: string | null;
  is_active: number;
  failed_login_count: number;
  locked_until: string | null;
  last_login_at: string | null;
  preferences: Record<string, unknown> | null;
};

export type Role = {
  key: string;
  label: string;
  description: string | null;
  is_system: number;
  is_active: number;
};

export type Permission = {
  key: string;
  label: string;
  description: string;
  category: string;
};

export type RoleAccess = {
  role_key: string;
  permissions: string[];
};

export type AuthToken = {
  token: string;
  user: User;
  expires_at: string;
  /** Access Matrix permission keys of the user. */
  permissions?: string[];
};

export type AuthSession = {
  user: User;
  expires_at: string;
  client_type: string;
  permissions?: string[];
};

export type DiagnosticsHealth = {
  status: string;
  service: string;
  checked_at: string;
  database: { status: string; detail: string };
  cache?: {
    status: "ok" | "disabled" | "degraded" | string;
    enabled: boolean;
    hits: number;
    misses: number;
    errors: number;
    writes: number;
    invalidations: number;
    detail?: string;
  };
  ai: { provider: string; model: string };
  uploads: string;
  exports: string;
  observability: {
    request_timing_header: string;
    otel_ready: boolean;
  };
};

export type BoreholeStatus = {
  id: number;
  code: string;
  workflow_status: string;
  message: string;
};

export type LithologyInterval = {
  id: string;
  source_row: number | null;
  from_depth: number;
  to_depth: number;
  lithology_code: string | null;
  lithology_label: string;
  display_color: string | null;
  logged_color: string | null;
  seam_name: string | null;
  recovery: number | null;
  recovery_percent: number | null;
  rqd: number | null;
  structural_features: string | null;
  remark: string | null;
  image_box: number | null;
  image_file: string | null;
  attributes?: Record<string, unknown> | null;
};

export type LithologyIntervalPatchRequest = {
  change_reason: string;
  lithology_code?: string;
  lithology_label?: string;
  seam_name?: string;
  remark?: string;
  from_depth?: number;
  to_depth?: number;
  recovery?: number;
  recovery_percent?: number;
  rqd?: number;
  logged_color?: string;
  structural_features?: string;
  evidence_core_photo_id?: string;
  evidence_curve_key?: string;
  evidence_depth?: number;
};

export type SeamInterval = {
  id: string;
  name: string;
  from_depth: number;
  to_depth: number;
  thickness: number | null;
  lithology_code: string | null;
  lithology_label: string | null;
  image_box: number | null;
  attributes?: Record<string, unknown> | null;
};

export type CurveSample = {
  depth: number;
  value: number;
};

export type Curve = {
  id: number;
  key: string;
  label: string;
  unit: string;
  source_type: string;
  color: string;
  curve_metadata?: Record<string, unknown> | null;
  samples: CurveSample[];
};

export type CurveSampleWindow = {
  borehole_id: number;
  curve_id: number;
  key: string;
  from_depth: number;
  to_depth: number;
  full_sample_count: number;
  window_sample_count: number;
  returned_sample_count: number;
  display_mode: string;
  samples: CurveSample[];
};

export type CoreImage = {
  box_number: number;
  name: string;
  file_path: string;
  from_depth: number | null;
  to_depth: number | null;
  depth_source?: string | null;
  url: string;
  original_url: string;
  strip_url: string | null;
  strip_preview_url?: string | null;
  strip_metadata?: Record<string, unknown> | null;
  image_metadata?: Record<string, unknown> | null;
};

export type DisplayLayout = {
  id: number;
  name: string;
  mode: string;
  settings: {
    schemaVersion?: number;
    mode?: string;
    regions?: Record<string, string[]>;
    grid?: DisplayGrid;
    widgets?: Record<string, DisplayWidget>;
  };
};

export type DisplayGrid = {
  columns: number;
  rowHeight: number;
  items: DisplayGridItem[];
};

export type DisplayGridItem = {
  widgetId: string;
  x: number;
  y: number;
  w: number;
  h: number;
};

export type DisplayWidget = {
  type: string;
  title: string;
  tracks?: DisplayTrack[];
  metric?: "total_depth" | "interval_count" | "curve_count" | "corebox_count" | string;
  sourceWidgetId?: string;
  settings?: Record<string, unknown>;
};

export type DisplayTrack = {
  id: string;
  type: string;
  title: string;
  visible: boolean;
  width: number;
  header?: {
    visible?: boolean;
    showTitle?: boolean;
    height?: number;
  };
  interaction?: {
    tooltipEnabled?: boolean;
    contextMenuEnabled?: boolean;
    selectable?: boolean;
  };
  renderer?: Record<string, unknown>;
  curves?: Array<{
    curveKey: string;
    label: string;
    unit: string;
    color: string;
    visible: boolean;
    tooltipEnabled?: boolean;
    lineStyle?: "solid" | "dashed" | "dotted" | string;
    scale: { mode: string; min: number; max: number };
  }>;
  valueField?: "recovery_percent" | "rqd";
  unit?: string;
  min?: number;
  max?: number;
  valueMultiplier?: number;
  color?: string;
};

export type ValidationIssue = {
  id: number;
  code: string;
  severity: "error" | "warning" | "info" | string;
  message: string;
  from_depth: number | null;
  to_depth: number | null;
  entity_type: string | null;
  entity_id: string | null;
  status: string;
  issue_metadata: Record<string, unknown> | null;
};

export type AiSuggestion = {
  id: number;
  validation_issue_id: number | null;
  suggestion_type: string;
  title: string;
  rationale: string;
  recommended_action: string;
  confidence: number | null;
  status: string;
  provider: string;
  from_depth: number | null;
  to_depth: number | null;
  entity_type: string | null;
  entity_id: string | null;
  patch: Record<string, unknown> | null;
  evidence: Record<string, unknown> | null;
};

export type BoreholeAiSummary = {
  borehole_id: number;
  title: string;
  summary: string;
  metrics: Record<string, unknown>;
};

export type CorrelationAiSummary = {
  title: string;
  summary: string;
  metrics: Record<string, unknown>;
};

export type ValidationRuleConfig = {
  code: string;
  label: string;
  description: string;
  enabled: boolean;
  severity: "error" | "warning" | "info" | string;
};

export type QualitySettingsPayload = {
  validation: {
    rules: ValidationRuleConfig[];
  };
  ai_suggestions: {
    enabled: boolean;
    refresh_validation_before_suggestions: boolean;
    group_curve_coverage: boolean;
    include_info_codes: string[];
  };
  ai_summary: {
    use_local_llm_when_available: boolean;
    max_rule_findings: number;
    max_tokens: number;
    temperature: number;
    geologist_approval_note: string;
    system_prompt: string;
    user_prompt_template: string;
  };
};

export type QualitySettings = {
  key: string;
  settings: QualitySettingsPayload;
  updated_at: string | null;
};

export type SourceImport = {
  id: number;
  import_type: string;
  source_name: string;
  status: string;
  summary: Record<string, unknown> | null;
};

export type FieldSubmission = {
  id: number;
  submission_type: string;
  status: string;
  submitted_by: string | null;
  payload: Record<string, unknown> | null;
};

export type CorrectionAudit = {
  id: number;
  interval_id: string;
  entity_type: string;
  changed_by: string;
  changed_at: string;
  change_reason: string | null;
  evidence_reference: Record<string, unknown> | null;
  before_values: Record<string, unknown>;
  after_values: Record<string, unknown>;
};

export type SourceFile = {
  id: number;
  borehole_id: number | null;
  source_import_id: number | null;
  file_type: string;
  original_name: string;
  storage_path: string;
  status: string;
  file_metadata: Record<string, unknown> | null;
};

export type ImportProfile = {
  id: number;
  name: string;
  profile_type: string;
  description: string | null;
  mapping: Record<string, unknown>;
  builtin?: boolean;
};

export type TemplateSampleSheet = {
  name: string;
  max_row: number;
  rows: Array<Array<string | number | boolean | null>>;
};

export type TemplateSampleInspection = {
  sheets: TemplateSampleSheet[];
};

export type TemplateTestResult = {
  template: Record<string, unknown>;
  profile: {
    message?: string;
    headers?: string[];
    summary: {
      lithology_interval_count: number;
      seam_interval_count: number;
      min_depth: number | null;
      max_depth: number | null;
      borehole_row_counts: Record<string, number>;
      skipped_rows: number;
      dictionary_review_count: number;
    };
    sample_rows: Array<{
      source_row: number;
      from_depth: number;
      to_depth: number;
      lithology_source: string;
      normalized_code: string;
      seam_name: string | null;
    }>;
    warnings: string[];
  };
};

export type ExportReadiness = {
  borehole_id: number;
  ready: boolean;
  status: string;
  checks: Array<{
    key: string;
    label: string;
    status: "pass" | "warning" | "fail" | string;
    detail: string;
  }>;
  counts: Record<string, number>;
};

export type ExportJob = {
  id: number;
  borehole_id: number;
  export_type: string;
  status: string;
  file_path: string;
  file_name: string;
  summary: Record<string, unknown> | null;
};

export type ExportProfile = {
  id: number;
  name: string;
  export_type: string;
  description: string | null;
  mapping: Record<string, unknown>;
  builtin: boolean;
};

export type ExportSourceField = {
  key: string;
  label: string;
  unit: string | null;
  group: string | null;
};

export type CorrelationObservation = {
  id: number;
  correlation_key: string;
  borehole_ids: number[];
  text: string;
  created_by: string;
  created_at: string;
  observation_metadata: Record<string, unknown> | null;
};

export type MobileRuntimeParameter = {
  name: string;
  value: string;
  unit?: string | null;
};

export type MobileLithologyInterval = {
  from_depth: number;
  to_depth: number;
  lithology_code?: string | null;
  lithology_label?: string | null;
  logged_color?: string | null;
  seam_name?: string | null;
  recovery?: number | null;
  recovery_percent?: number | null;
  rqd?: number | null;
  structural_features?: string | null;
  remark?: string | null;
};

export type MobileBoreholeCreate = {
  project_code: string;
  project_name: string;
  site_code: string;
  site_name?: string | null;
  borehole_code: string;
  title?: string | null;
  total_depth: number;
  state?: string | null;
  current_depth?: number | null;
  coalgrid_easting?: number | null;
  coalgrid_northing?: number | null;
  utm_easting?: number | null;
  utm_northing?: number | null;
  reduced_level?: number | null;
  water_level?: number | null;
  coordinate_system?: string | null;
};

export type MobileFieldSubmissionCreate = {
  borehole_id: number;
  submission_type?: string;
  submitted_by?: string | null;
  status?: string;
  current_depth?: number | null;
  lithology_intervals: MobileLithologyInterval[];
  runtime_parameters: MobileRuntimeParameter[];
  remarks?: string | null;
  payload?: Record<string, unknown> | null;
  apply_to_log?: boolean;
  /** Stable id of the device outbox item; resending it is an idempotent replay. */
  client_submission_id?: string | null;
  /** Device capture moment, wall clock with local offset (e.g. "2026-11-25T09:30:00+05:30"). */
  device_captured_at?: string | null;
  /** IANA timezone of the device at capture (e.g. "Asia/Kolkata"). */
  device_timezone?: string | null;
};

export type MobileSubmissionOut = {
  borehole: BoreholeListItem;
  field_submission_id: number | null;
  message: string;
  /** Server receipt time for the submission. */
  server_received_at: string | null;
  /** Echoed device capture metadata ("captured X, received Y" without a round trip). */
  device_captured_at: string | null;
  device_timezone: string | null;
  /** Open validation issues on the borehole after this submission (0 = clean). */
  validation_issue_count: number;
};

export type BoreholeWorkbench = {
  id: number;
  code: string;
  title: string;
  state: string | null;
  total_depth: number;
  closure_note: string | null;
  source_workbook: string | null;
  source_sheet: string | null;
  workflow_status: string;
  attributes?: Record<string, unknown> | null;
  lithology_intervals: LithologyInterval[];
  seam_intervals: SeamInterval[];
  curves: Curve[];
  core_images: CoreImage[];
  layout: DisplayLayout | null;
  display_layouts?: DisplayLayout[];
  validation_issues: ValidationIssue[];
  ai_suggestions: AiSuggestion[];
  source_imports: SourceImport[];
  field_submissions: FieldSubmission[];
  source_files: SourceFile[];
  correction_audits?: CorrectionAudit[];
};
