import type {
  BoreholeListItem,
  BoreholeCreate,
  BoreholeAiSummary,
  BoreholeWorkbench,
  BoreholeStatus,
  CurveSampleWindow,
  DisplayLayout,
  ExportJob,
  ExportProfile,
  ExportSourceField,
  CorrelationAiSummary,
  CorrelationObservation,
  ExportReadiness,
  ImportProfile,
  LithologyInterval,
  LithologyIntervalPatchRequest,
  MobileBoreholeCreate,
  MobileFieldSubmissionCreate,
  MobileSubmissionOut,
  Permission,
  QualitySettings,
  QualitySettingsPayload,
  Role,
  RoleAccess,
  SourceFile,
  TemplateSampleInspection,
  TemplateTestResult,
  ValidationIssue,
  AiSuggestion,
  AuthSession,
  AuthToken,
  DiagnosticsHealth,
  User,
} from "./types";

const API_BASE = "/api";
const TOKEN_KEY = "geoworkbench.auth.token";

export class ApiError extends Error {
  status: number;
  /** Raw response body, kept for diagnostics. */
  body: string;

  constructor(status: number, body: string) {
    super(readableErrorMessage(status, body));
    this.name = "ApiError";
    this.status = status;
    this.body = body;
  }
}

/**
 * Turns a FastAPI error body into a sentence for the screen. Raw JSON such as
 * {"detail":"Invalid username or password"} used to be shown as-is on the sign-in pages.
 */
function readableErrorMessage(status: number, body: string): string {
  try {
    const parsed = JSON.parse(body) as { detail?: unknown };
    if (typeof parsed.detail === "string") return parsed.detail;
    if (Array.isArray(parsed.detail)) {
      return parsed.detail
        .map((item) => {
          const entry = item as { loc?: unknown[]; msg?: string };
          const field = Array.isArray(entry.loc) ? entry.loc.filter((part) => part !== "body").join(".") : "";
          return field ? `${field}: ${entry.msg ?? "invalid"}` : entry.msg ?? "Invalid request";
        })
        .join("; ");
    }
  } catch {
    // not JSON
  }
  if (body.trim()) return body.trim().slice(0, 300);
  if (status >= 500) return "The server is not available right now. Try again in a moment.";
  return `Request failed (${status}).`;
}

export function isUnauthorizedError(error: unknown): boolean {
  return error instanceof ApiError && error.status === 401;
}

export function getAuthToken(): string | null {
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setAuthToken(token: string | null): void {
  if (token) window.localStorage.setItem(TOKEN_KEY, token);
  else window.localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const token = getAuthToken();
  const response = await fetch(`${API_BASE}${url}`, {
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...init?.headers,
    },
    ...init,
  });
  if (!response.ok) {
    throw new ApiError(response.status, await response.text());
  }
  return response.json() as Promise<T>;
}

export function login(username: string, password: string): Promise<AuthToken> {
  return request<AuthToken>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
}

export function startEntraLogin(returnTo?: string): void {
  const query = returnTo ? `?return_to=${encodeURIComponent(returnTo)}` : "";
  window.location.assign(`${API_BASE}/auth/entra/login${query}`);
}

export function getCurrentSession(): Promise<AuthSession> {
  return request<AuthSession>("/auth/me");
}

export function logout(): Promise<{ status: string }> {
  return request<{ status: string }>("/auth/logout", { method: "POST" });
}

export function getDiagnosticsHealth(): Promise<DiagnosticsHealth> {
  return request<DiagnosticsHealth>("/diagnostics/health");
}

export function listRoles(): Promise<Role[]> {
  return request<Role[]>("/auth/roles");
}

export function createRole(payload: {
  key: string;
  label: string;
  description?: string | null;
  is_active?: number;
}): Promise<Role> {
  return request<Role>("/auth/roles", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateRole(roleKey: string, payload: Partial<Role>): Promise<Role> {
  return request<Role>(`/auth/roles/${roleKey}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function listPermissions(): Promise<Permission[]> {
  return request<Permission[]>("/auth/permissions");
}

export function getRoleAccess(roleKey: string): Promise<RoleAccess> {
  return request<RoleAccess>(`/auth/roles/${roleKey}/access`);
}

export function updateRoleAccess(roleKey: string, permissions: string[]): Promise<RoleAccess> {
  return request<RoleAccess>(`/auth/roles/${roleKey}/access`, {
    method: "PUT",
    body: JSON.stringify({ permissions }),
  });
}

export function listUsers(): Promise<User[]> {
  return request<User[]>("/auth/users");
}

export function createUser(payload: {
  username: string;
  display_name: string;
  role: string;
  password: string;
  email?: string | null;
  mobile_number?: string | null;
  is_active?: number;
}): Promise<User> {
  return request<User>("/auth/users", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function updateUser(userId: number, payload: Partial<User>): Promise<User> {
  return request<User>(`/auth/users/${userId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function deactivateUser(userId: number): Promise<User> {
  return request<User>(`/auth/users/${userId}`, { method: "DELETE" });
}

export function resetUserPassword(userId: number, newPassword: string): Promise<User> {
  return request<User>(`/auth/users/${userId}/reset-password`, {
    method: "POST",
    body: JSON.stringify({ new_password: newPassword }),
  });
}

export function updateCurrentUserPreferences(preferences: object): Promise<User> {
  return request<User>("/auth/me/preferences", {
    method: "PATCH",
    body: JSON.stringify({ preferences }),
  });
}

export function changePassword(currentPassword: string, newPassword: string): Promise<{ status: string }> {
  return request<{ status: string }>("/auth/password/change", {
    method: "POST",
    body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
  });
}

export function listBoreholes(): Promise<BoreholeListItem[]> {
  return request<BoreholeListItem[]>("/boreholes");
}

export function createBorehole(payload: BoreholeCreate): Promise<BoreholeListItem> {
  return request<BoreholeListItem>("/boreholes", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

/** Light workbench payload for overview screens: at most `sampleLimit` display samples per curve. */
export function getWorkbenchOverview(boreholeId: number, sampleLimit = 400): Promise<BoreholeWorkbench> {
  return request<BoreholeWorkbench>(`/boreholes/${boreholeId}/workbench?sample_limit=${sampleLimit}`);
}

export function getWorkbench(boreholeId: number, displayLayoutId?: number | null): Promise<BoreholeWorkbench> {
  const query = displayLayoutId ? `?display_layout_id=${displayLayoutId}` : "";
  return request<BoreholeWorkbench>(`/boreholes/${boreholeId}/workbench${query}`);
}

export function getCurveSampleWindow(
  boreholeId: number,
  curveKey: string,
  fromDepth: number,
  toDepth: number,
  maxSamples?: number | null,
  signal?: AbortSignal,
): Promise<CurveSampleWindow> {
  const params = new URLSearchParams({
    from_depth: String(fromDepth),
    to_depth: String(toDepth),
  });
  if (maxSamples !== undefined && maxSamples !== null) {
    params.set("max_samples", String(maxSamples));
  }
  return request<CurveSampleWindow>(
    `/boreholes/${boreholeId}/curves/${encodeURIComponent(curveKey)}/samples?${params.toString()}`,
    { signal },
  );
}

export function updateInterval(
  intervalId: string,
  patch: LithologyIntervalPatchRequest,
): Promise<LithologyInterval> {
  return request<LithologyInterval>(`/boreholes/intervals/${intervalId}`, {
    method: "PATCH",
    body: JSON.stringify(patch),
  });
}

export function listImportProfiles(): Promise<ImportProfile[]> {
  return request<ImportProfile[]>("/imports/profiles");
}

export function updateImportProfile(
  profileId: number,
  payload: Partial<Pick<ImportProfile, "name" | "description" | "mapping">>,
): Promise<ImportProfile> {
  return request<ImportProfile>(`/imports/profiles/${profileId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

/** Files stored against a borehole (uploads and registered sources), newest first. */
export function listSourceFiles(boreholeId: number): Promise<SourceFile[]> {
  return request<SourceFile[]>(`/imports/source-files?borehole_id=${boreholeId}`);
}

export function createImportProfile(
  payload: Pick<ImportProfile, "name" | "description" | "mapping">,
): Promise<ImportProfile> {
  return request<ImportProfile>("/imports/profiles", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function setImportProfileArchived(profileId: number, archived: boolean): Promise<ImportProfile> {
  return request<ImportProfile>(`/imports/profiles/${profileId}/archive`, {
    method: "POST",
    body: JSON.stringify({ archived }),
  });
}

async function postTemplateForm<T>(url: string, form: FormData): Promise<T> {
  const token = getAuthToken();
  const response = await fetch(`${API_BASE}${url}`, {
    method: "POST",
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    body: form,
  });
  if (!response.ok) {
    throw new ApiError(response.status, await response.text());
  }
  return response.json() as Promise<T>;
}

export function inspectTemplateSample(file: File): Promise<TemplateSampleInspection> {
  const form = new FormData();
  form.append("file", file);
  return postTemplateForm<TemplateSampleInspection>("/imports/profiles/inspect-sample", form);
}

export function testImportTemplate(
  file: File,
  mapping: Record<string, unknown>,
  boreholeCode: string | null,
): Promise<TemplateTestResult> {
  const form = new FormData();
  form.append("file", file);
  form.append("mapping", JSON.stringify(mapping));
  if (boreholeCode) form.append("borehole_code", boreholeCode);
  return postTemplateForm<TemplateTestResult>("/imports/profiles/test", form);
}

/** Readable message from an API failure; FastAPI errors arrive as {"detail": ...}. */
export function apiErrorMessage(error: unknown): string {
  if (!(error instanceof Error)) return "Request failed.";
  try {
    const parsed = JSON.parse(error.message) as { detail?: unknown };
    if (typeof parsed.detail === "string") return parsed.detail;
  } catch {
    // not JSON: fall through to the raw message
  }
  return error.message || "Request failed.";
}

export function runValidation(boreholeId: number): Promise<ValidationIssue[]> {
  return request<ValidationIssue[]>(`/validation/boreholes/${boreholeId}/run`, {
    method: "POST",
  });
}

export function generateAiSuggestions(boreholeId: number): Promise<AiSuggestion[]> {
  return request<AiSuggestion[]>(`/ai/boreholes/${boreholeId}/suggestions/generate`, {
    method: "POST",
  });
}

export function acceptAiSuggestion(suggestionId: number): Promise<AiSuggestion> {
  return request<AiSuggestion>(`/ai/suggestions/${suggestionId}/accept`, { method: "POST" });
}

export function updateAiSuggestionStatus(
  suggestionId: number,
  status: "open" | "accepted" | "rejected",
): Promise<AiSuggestion> {
  return request<AiSuggestion>(`/ai/suggestions/${suggestionId}`, {
    method: "PATCH",
    body: JSON.stringify({ status }),
  });
}

export function getBoreholeAiSummary(boreholeId: number): Promise<BoreholeAiSummary> {
  return request<BoreholeAiSummary>(`/ai/boreholes/${boreholeId}/summary`);
}

export function getAiProviderStatus(): Promise<Record<string, unknown>> {
  return request<Record<string, unknown>>("/ai/provider-status");
}

export function getCorrelationAiSummary(payload: {
  borehole_ids: number[];
  focus_seam?: string | null;
  align_mode?: "depth" | "rl" | string;
}): Promise<CorrelationAiSummary> {
  return request<CorrelationAiSummary>("/ai/correlation/summary", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getQualitySettings(): Promise<QualitySettings> {
  return request<QualitySettings>("/quality-settings/default");
}

export function updateQualitySettings(settings: QualitySettingsPayload): Promise<QualitySettings> {
  return request<QualitySettings>("/quality-settings/default", {
    method: "PUT",
    body: JSON.stringify({ settings }),
  });
}

export function resetQualitySettings(): Promise<QualitySettings> {
  return request<QualitySettings>("/quality-settings/default/reset", { method: "POST" });
}

export function createSourceFile(payload: {
  borehole_id: number | null;
  file_type: string;
  original_name: string;
  storage_path: string;
  file_metadata?: Record<string, unknown> | null;
}): Promise<SourceFile> {
  return request<SourceFile>("/imports/source-files", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function uploadSourceFile(payload: {
  borehole_id: number | null;
  file_type: string;
  file: File;
}): Promise<SourceFile> {
  const form = new FormData();
  form.append("file", payload.file);
  form.append("file_type", payload.file_type);
  if (payload.borehole_id !== null) {
    form.append("borehole_id", String(payload.borehole_id));
  }
  const token = getAuthToken();
  const response = await fetch(`${API_BASE}/imports/upload`, {
    method: "POST",
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    body: form,
  });
  if (!response.ok) {
    throw new ApiError(response.status, await response.text());
  }
  return response.json() as Promise<SourceFile>;
}

export function createMobileBorehole(payload: MobileBoreholeCreate): Promise<MobileSubmissionOut> {
  return request<MobileSubmissionOut>("/mobile/boreholes", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function submitMobileFieldData(payload: MobileFieldSubmissionCreate): Promise<MobileSubmissionOut> {
  return request<MobileSubmissionOut>("/mobile/field-submissions", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export async function uploadMobileFile(payload: {
  borehole_id: number | null;
  file_type: string;
  file: File;
  client_photo_id?: string;
  /** Optional photo depth; photos become core images on upload. */
  from_depth?: number | null;
  to_depth?: number | null;
}): Promise<{
  id: number;
  borehole_id: number | null;
  file_type: string;
  original_name: string;
  status: string;
}> {
  const form = new FormData();
  form.append("file", payload.file);
  form.append("file_type", payload.file_type);
  if (payload.borehole_id !== null) {
    form.append("borehole_id", String(payload.borehole_id));
  }
  if (payload.client_photo_id) {
    form.append("client_photo_id", payload.client_photo_id);
  }
  if (payload.from_depth !== null && payload.from_depth !== undefined) form.append("from_depth", String(payload.from_depth));
  if (payload.to_depth !== null && payload.to_depth !== undefined) form.append("to_depth", String(payload.to_depth));
  const token = getAuthToken();
  const response = await fetch(`${API_BASE}/mobile/uploads`, {
    method: "POST",
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
    body: form,
  });
  if (!response.ok) {
    throw new ApiError(response.status, await response.text());
  }
  return response.json() as Promise<{
    id: number;
    borehole_id: number | null;
    file_type: string;
    original_name: string;
    status: string;
  }>;
}

export function processSourceFile(sourceFileId: number): Promise<{
  source_file: SourceFile;
  source_import_id: number;
  summary: Record<string, unknown>;
}> {
  return request(`/imports/source-files/${sourceFileId}/process`, { method: "POST" });
}

export function updateDisplayLayout(
  layoutId: number,
  patch: Partial<DisplayLayout>,
): Promise<DisplayLayout> {
  return request<DisplayLayout>(`/boreholes/display-layouts/${layoutId}`, {
    method: "PATCH",
    body: JSON.stringify(patch),
  });
}

export function cloneDisplayLayout(layoutId: number, name?: string): Promise<DisplayLayout> {
  return request<DisplayLayout>(`/boreholes/display-layouts/${layoutId}/clone`, {
    method: "POST",
    body: JSON.stringify({ name }),
  });
}

export function deleteDisplayLayout(layoutId: number): Promise<DisplayLayout> {
  return request<DisplayLayout>(`/boreholes/display-layouts/${layoutId}`, {
    method: "DELETE",
  });
}

export function resetDisplayLayout(boreholeId: number): Promise<DisplayLayout> {
  return request<DisplayLayout>(`/boreholes/${boreholeId}/display-layout/reset`, {
    method: "POST",
  });
}

export function approveBoreholeForExport(boreholeId: number): Promise<BoreholeStatus> {
  return request<BoreholeStatus>(`/boreholes/${boreholeId}/approve-export`, {
    method: "POST",
  });
}

export function importSourceFileAsBorehole(sourceFileId: number): Promise<{
  source_file: SourceFile;
  borehole_id: number;
  borehole_code: string;
  summary: Record<string, unknown>;
}> {
  return request(`/imports/source-files/${sourceFileId}/import-borehole`, { method: "POST" });
}

export function mergeSourceFileIntoBorehole(
  sourceFileId: number,
  options?: {
    interval_mode?: string;
    curve_mode?: string;
    from_depth?: number | null;
    to_depth?: number | null;
    source_borehole_code?: string | null;
  },
): Promise<{
  source_file: SourceFile;
  borehole_id: number;
  status: string;
  summary: Record<string, unknown>;
}> {
  return request(`/imports/source-files/${sourceFileId}/merge`, {
    method: "POST",
    body: JSON.stringify(options ?? {}),
  });
}

export function getExportReadiness(boreholeId: number): Promise<ExportReadiness> {
  return request<ExportReadiness>(`/exports/boreholes/${boreholeId}/readiness`);
}

export function listExportProfiles(): Promise<ExportProfile[]> {
  return request<ExportProfile[]>("/exports/profiles");
}

export function updateExportProfile(
  profileId: number,
  payload: Partial<Pick<ExportProfile, "name" | "description" | "mapping">>,
): Promise<ExportProfile> {
  return request<ExportProfile>(`/exports/profiles/${profileId}`, {
    method: "PATCH",
    body: JSON.stringify(payload),
  });
}

export function createExportProfile(
  payload: {
    export_type: string;
    name: string;
    description: string | null;
    mapping: Record<string, unknown>;
  },
): Promise<ExportProfile> {
  return request<ExportProfile>("/exports/profiles", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function listExportSourceFields(): Promise<ExportSourceField[]> {
  return request<ExportSourceField[]>("/exports/profiles/source-fields");
}

export function setExportProfileArchived(
  profileId: number,
  archived: boolean,
  mapping: Record<string, unknown>,
): Promise<ExportProfile> {
  return request<ExportProfile>(`/exports/profiles/${profileId}`, {
    method: "PATCH",
    body: JSON.stringify({ mapping: { ...mapping, status: archived ? "archived" : "active" } }),
  });
}

export function listExportJobs(boreholeId: number): Promise<ExportJob[]> {
  return request<ExportJob[]>(`/exports/boreholes/${boreholeId}/jobs`);
}

export function createExportJob(
  boreholeId: number,
  payload:
    | string
    | {
        export_type: string;
        export_profile_id?: number | null;
        stage?: string | null;
        from_depth?: number | null;
        to_depth?: number | null;
        sections?: string[] | null;
      },
): Promise<ExportJob> {
  const body =
    typeof payload === "string"
      ? { export_type: payload }
      : payload;
  return request<ExportJob>(`/exports/boreholes/${boreholeId}/jobs`, {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export function exportDownloadUrl(exportJobId: number): string {
  return `${API_BASE}/exports/jobs/${exportJobId}/download`;
}

/**
 * Downloads an export file. The download route needs the bearer token, which a plain link cannot
 * send, so the file is fetched and handed to the browser as a blob.
 */
export async function downloadExportJob(exportJobId: number, fileName?: string | null): Promise<void> {
  const token = getAuthToken();
  const response = await fetch(exportDownloadUrl(exportJobId), {
    headers: token ? { Authorization: `Bearer ${token}` } : undefined,
  });
  if (!response.ok) {
    throw new ApiError(response.status, await response.text());
  }
  const blob = await response.blob();
  const disposition = response.headers.get("Content-Disposition") ?? "";
  const name = fileName || disposition.match(/filename="?([^";]+)"?/)?.[1] || `export-${exportJobId}`;
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function listCorrelationObservations(boreholeIds: number[]): Promise<CorrelationObservation[]> {
  const ids = boreholeIds.slice().sort((a, b) => a - b).join(",");
  return request<CorrelationObservation[]>(`/correlation/observations?borehole_ids=${encodeURIComponent(ids)}`);
}

export function createCorrelationObservation(payload: {
  borehole_ids: number[];
  text: string;
  observation_metadata?: Record<string, unknown> | null;
}): Promise<CorrelationObservation> {
  return request<CorrelationObservation>("/correlation/observations", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
