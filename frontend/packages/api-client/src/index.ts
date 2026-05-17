/**
 * NUREN API Client — unified typed HTTP + WebSocket client.
 *
 * Regenerate the strongly-typed schema with:
 *   pnpm gen:api
 * which writes `src/schema.ts` from the FastAPI OpenAPI document.
 */

/* ── Configuration ─────────────────────────────────────────────── */

export interface ApiConfig {
  baseUrl: string;
  getAccessToken?: () => string | null;
  getRefreshToken?: () => string | null;
  onUnauthorized?: () => void;
  onTokenRefreshed?: (tokens: { access_token: string; refresh_token: string }) => void;
  onError?: (error: ApiError) => void;
}

/* ── Request / Response types ──────────────────────────────────── */

export interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  headers?: Record<string, string>;
  asFormData?: FormData;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

/* ── DTOs ──────────────────────────────────────────────────────── */

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  role: string;
  user_token: string;
}

export interface TriageCase {
  case_id: string;
  patient_token: string;
  mts_level: string;
  urgency_score: number;
  spo2?: number;
  heart_rate?: number;
  respiratory_rate?: number;
  wait_minutes: number;
  active_alert: boolean;
  created_at: string;
}

export interface BiomarkerPoint {
  timestamp: string;
  value: number;
  metric: string;
  unit: string;
}

export interface AgentInfo {
  name: string;
  description: string;
  stage: string;
}

export interface CoordinatorResult {
  stage: string;
  agent_outputs: Record<string, unknown>;
  final_recommendation?: string;
  evidence_grade?: string;
}

export interface GovernanceMetric {
  metric_name: string;
  value: number;
  threshold: number;
  status: "ok" | "warning" | "critical";
}

export interface AuditEntry {
  id: string;
  action: string;
  user_token: string;
  timestamp: string;
  details: Record<string, unknown>;
}

/* ── API Error ─────────────────────────────────────────────────── */

export class ApiError extends Error {
  constructor(
    public status: number,
    public payload: unknown,
  ) {
    super(`API error ${status}`);
    this.name = "ApiError";
  }

  get detail(): string {
    if (typeof this.payload === "object" && this.payload !== null && "detail" in this.payload) {
      return String((this.payload as Record<string, unknown>).detail);
    }
    return this.message;
  }
}

/* ── API Client ────────────────────────────────────────────────── */

export class NurenApiClient {
  private config: ApiConfig;
  private refreshing: Promise<boolean> | null = null;

  constructor(config: ApiConfig) {
    this.config = {
      ...config,
      baseUrl: config.baseUrl.replace(/\/$/, ""),
    };
  }

  /* ── Core request ──────────────────────────────────────────── */

  async request<T = unknown>(path: string, opts: RequestOptions = {}): Promise<T> {
    const headers: Record<string, string> = {
      Accept: "application/json",
      ...(opts.headers ?? {}),
    };

    let body: BodyInit | undefined;
    if (opts.asFormData) {
      body = opts.asFormData;
    } else if (opts.body !== undefined) {
      headers["Content-Type"] = "application/json";
      body = JSON.stringify(opts.body);
    }

    const token = this.config.getAccessToken?.();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }

    const response = await fetch(`${this.config.baseUrl}${path}`, {
      method: opts.method ?? (body ? "POST" : "GET"),
      headers,
      body,
    });

    if (response.status === 401) {
      const refreshed = await this.tryRefresh();
      if (refreshed) {
        const newToken = this.config.getAccessToken?.();
        if (newToken) {
          headers.Authorization = `Bearer ${newToken}`;
          const retry = await fetch(`${this.config.baseUrl}${path}`, {
            method: opts.method ?? (body ? "POST" : "GET"),
            headers,
            body,
          });
          if (retry.ok) {
            const ct = retry.headers.get("content-type") ?? "";
            return (ct.includes("application/json") ? await retry.json() : await retry.text()) as T;
          }
        }
      }
      this.config.onUnauthorized?.();
    }

    const contentType = response.headers.get("content-type") ?? "";
    const payload: unknown = contentType.includes("application/json")
      ? await response.json()
      : await response.text();

    if (!response.ok) {
      const error = new ApiError(response.status, payload);
      this.config.onError?.(error);
      throw error;
    }

    return payload as T;
  }

  private async tryRefresh(): Promise<boolean> {
    if (this.refreshing) return this.refreshing;
    const refreshToken = this.config.getRefreshToken?.();
    if (!refreshToken) return false;

    this.refreshing = fetch(`${this.config.baseUrl}/api/v1/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    }).then(async (r) => {
      if (r.ok) {
        const tokens = await r.json();
        this.config.onTokenRefreshed?.(tokens);
        return true;
      }
      return false;
    });

    const result = await this.refreshing;
    this.refreshing = null;
    return result;
  }

  /* ── WebSocket helper ──────────────────────────────────────── */

  ws(path: string): WebSocket {
    const wsUrl = this.config.baseUrl.replace(/^http/, "ws");
    const token = this.config.getAccessToken?.();
    const url = token ? `${wsUrl}${path}?token=${token}` : `${wsUrl}${path}`;
    return new WebSocket(url);
  }

  /* ── Health ────────────────────────────────────────────────── */

  health() {
    return this.request<{ status: string; environment: string }>("/api/v1/health");
  }

  /* ── Auth ──────────────────────────────────────────────────── */

  login(username: string, password: string) {
    return this.request<AuthTokens>("/api/v1/auth/login", {
      method: "POST",
      body: { username, password },
    });
  }

  mfaVerify(code: string, sessionToken: string) {
    return this.request<AuthTokens>("/api/v1/auth/mfa/verify", {
      method: "POST",
      body: { code, session_token: sessionToken },
    });
  }

  mfaEnroll() {
    return this.request<{ secret: string; qr_code: string }>("/api/v1/auth/mfa/enroll", {
      method: "POST",
    });
  }

  refreshToken(refreshToken: string) {
    return this.request<{ access_token: string; refresh_token: string }>("/api/v1/auth/refresh", {
      method: "POST",
      body: { refresh_token: refreshToken },
    });
  }

  me() {
    return this.request<{ user_token: string; role: string; username: string }>("/api/v1/auth/me");
  }

  /* ── Patients ──────────────────────────────────────────────── */

  createPatient(data: Record<string, unknown>) {
    return this.request<{ patient_token: string }>("/api/v1/patients", {
      method: "POST",
      body: data,
    });
  }

  getPatient(token: string) {
    return this.request<Record<string, unknown>>(`/api/v1/patients/${token}`);
  }

  listPatients(params?: Record<string, string>) {
    const qs = params ? "?" + new URLSearchParams(params).toString() : "";
    return this.request<PaginatedResponse<Record<string, unknown>>>(`/api/v1/patients${qs}`);
  }

  /* ── Triage ────────────────────────────────────────────────── */

  triageAnalyze(patientToken: string, data: Record<string, unknown>) {
    return this.request<{ case_id: string; mts_level: string; urgency_score: number }>(
      "/api/v1/triage/analyze",
      { method: "POST", body: { patient_token: patientToken, ...data } },
    );
  }

  triageQueue() {
    return this.request<TriageCase[]>("/api/v1/triage/queue");
  }

  updatePriority(caseId: string, data: { urgency_score?: number; mts_level?: string }) {
    return this.request<TriageCase>(`/api/v1/triage/${caseId}/priority`, {
      method: "PATCH",
      body: data,
    });
  }

  triageWebSocket(): WebSocket {
    return this.ws("/api/v1/triage/ws/queue");
  }

  /* ── Ambulance ─────────────────────────────────────────────── */

  ambulanceCreateCase(data: Record<string, unknown>) {
    return this.request<{ case_id: string }>("/api/v1/ambulance/case", {
      method: "POST",
      body: data,
    });
  }

  ambulanceSync(data: Record<string, unknown>) {
    return this.request<{ synced: boolean }>("/api/v1/ambulance/sync", {
      method: "POST",
      body: data,
    });
  }

  ambulanceRouting(countryCode = "CO", lat = 4.65, lng = -74.08) {
    return this.request<{
      hospitals: Array<{ id: string; name: string; distance_km: number; available_beds: number }>;
    }>(`/api/v1/ambulance/routing?country_code=${countryCode}&lat=${lat}&lng=${lng}`);
  }

  /* ── Ward ──────────────────────────────────────────────────── */

  wardVitals(token: string) {
    return this.request<Record<string, unknown>>(`/api/v1/ward/${token}/vitals`);
  }

  wardTimeseries(token: string, params?: { metric?: string; from?: string; to?: string }) {
    const qs = params ? "?" + new URLSearchParams(params).toString() : "";
    return this.request<BiomarkerPoint[]>(`/api/v1/ward/${token}/timeseries${qs}`);
  }

  wardNews2(token: string) {
    return this.request<{ score: number; risk_level: string }>(`/api/v1/ward/${token}/news2`);
  }

  wardPredict(token: string) {
    return this.request<{ deterioration_risk: number; risk_factors: string[] }>(
      `/api/v1/ward/${token}/predict`,
      { method: "POST" },
    );
  }

  wardVitalsWebSocket(token: string): WebSocket {
    return this.ws(`/api/v1/ward/ws/vitals/${token}`);
  }

  /* ── Agents ────────────────────────────────────────────────── */

  listAgents() {
    return this.request<AgentInfo[]>("/api/v1/agents/list");
  }

  runCoordinator(stage: string, patientToken: string, payload: Record<string, unknown> = {}) {
    return this.request<CoordinatorResult>("/api/v1/agents/coordinator/run", {
      method: "POST",
      body: { stage, patient_token: patientToken, payload },
    });
  }

  /* ── FHIR ──────────────────────────────────────────────────── */

  fhirGet(type: string, id: string) {
    return this.request<Record<string, unknown>>(`/api/v1/fhir/${type}/${id}`);
  }

  fhirCreate(type: string, data: Record<string, unknown>) {
    return this.request<{ id: string }>(`/api/v1/fhir/${type}`, {
      method: "POST",
      body: data,
    });
  }

  fhirEverything(patientToken: string) {
    return this.request<Record<string, unknown>>(`/api/v1/fhir/Patient/${patientToken}/$everything`);
  }

  /* ── Voice ─────────────────────────────────────────────────── */

  voiceRecord(audioBase64: string) {
    return this.request<{ recording_id: string }>("/api/v1/voice/record", {
      method: "POST",
      body: { audio: audioBase64 },
    });
  }

  voiceTranscribe(recordingId: string) {
    return this.request<{ text: string }>("/api/v1/voice/transcribe", {
      method: "POST",
      body: { recording_id: recordingId },
    });
  }

  voiceSoap(transcript: string) {
    return this.request<{ soap_note: string }>("/api/v1/voice/soap", {
      method: "POST",
      body: { transcript },
    });
  }

  /* ── Governance ────────────────────────────────────────────── */

  governanceMetrics() {
    return this.request<GovernanceMetric[]>("/api/v1/governance/metrics");
  }

  governanceAuditRecent(limit = 20) {
    return this.request<AuditEntry[]>(`/api/v1/governance/audit/recent?limit=${limit}`);
  }

  governanceDecisions() {
    return this.request<Array<Record<string, unknown>>>("/api/v1/governance/decisions");
  }

  /* ── Gamification ──────────────────────────────────────────── */

  gamificationMe() {
    return this.request<{ points: number; badges: Array<{ id: string; label: string; earned_at: string }> }>(
      "/api/v1/gamification/me",
    );
  }

  gamificationTeam() {
    return this.request<Array<{ user_token: string; points: number }>>("/api/v1/gamification/team");
  }

  /* ── Admin ─────────────────────────────────────────────────── */

  adminCreateUser(data: Record<string, unknown>) {
    return this.request<{ user_token: string }>("/api/v1/admin/users", {
      method: "POST",
      body: data,
    });
  }

  adminListUsers() {
    return this.request<Array<Record<string, unknown>>>("/api/v1/admin/users");
  }

  adminSystemHealth() {
    return this.request<Record<string, unknown>>("/api/v1/admin/system/health");
  }
}

/* ── Factory ───────────────────────────────────────────────────── */

let defaultClient: NurenApiClient | null = null;

function resolveBaseUrl(url?: string): string {
  if (url) return url;
  try {
    const meta = import.meta as unknown as { env?: Record<string, string> };
    if (meta.env?.VITE_API_BASE_URL) return meta.env.VITE_API_BASE_URL;
  } catch { /* not a Vite environment */ }
  return "http://localhost:8000";
}

export function createApiClient(config: Partial<ApiConfig> = {}): NurenApiClient {
  return new NurenApiClient({
    baseUrl: resolveBaseUrl(config.baseUrl),
    ...config,
  });
}

export function getApiClient(): NurenApiClient {
  if (!defaultClient) {
    defaultClient = createApiClient();
  }
  return defaultClient;
}

export function setApiClient(client: NurenApiClient): void {
  defaultClient = client;
}

export function resetApiClient(): void {
  defaultClient = null;
}

/* ── React provider ───────────────────────────────────────────── */

export { ApiProvider, useApiClient } from "./provider";
