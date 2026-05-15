/**
 * Hand-rolled minimal API client.
 *
 * Once the backend is running, regenerate the strongly-typed schema with:
 *   pnpm gen:api
 * which writes `src/schema.ts` containing every endpoint and DTO inferred
 * from the FastAPI OpenAPI document.
 */

export interface ApiClientOptions {
  baseUrl?: string;
  getAccessToken?: () => string | null;
  onUnauthorized?: () => void;
}

export interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  headers?: Record<string, string>;
  asFormData?: FormData;
}

export class NurenApiClient {
  private readonly baseUrl: string;
  private readonly getAccessToken?: () => string | null;
  private readonly onUnauthorized?: () => void;

  constructor(opts: ApiClientOptions = {}) {
    this.baseUrl = (opts.baseUrl ?? "http://localhost:8000").replace(/\/$/, "");
    this.getAccessToken = opts.getAccessToken;
    this.onUnauthorized = opts.onUnauthorized;
  }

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
    const token = this.getAccessToken?.();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }

    const response = await fetch(`${this.baseUrl}${path}`, {
      method: opts.method ?? (body ? "POST" : "GET"),
      headers,
      body,
    });

    if (response.status === 401) {
      this.onUnauthorized?.();
    }

    const contentType = response.headers.get("content-type") ?? "";
    const payload = contentType.includes("application/json")
      ? await response.json()
      : await response.text();

    if (!response.ok) {
      throw new ApiError(response.status, payload);
    }
    return payload as T;
  }

  health() {
    return this.request<{ status: string }>("/api/v1/health");
  }

  login(username: string, password: string) {
    return this.request<{ access_token: string; refresh_token: string; role: string; user_token: string }>(
      "/api/v1/auth/login",
      { method: "POST", body: { username, password } },
    );
  }

  listAgents() {
    return this.request("/api/v1/agents/list");
  }

  runCoordinator(stage: string, patient_token: string, payload: Record<string, unknown> = {}) {
    return this.request("/api/v1/agents/coordinator/run", {
      method: "POST",
      body: { stage, patient_token, payload },
    });
  }

  triageQueue() {
    return this.request("/api/v1/triage/queue");
  }

  routing(country_code = "CO", lat = 4.65, lng = -74.08) {
    return this.request(
      `/api/v1/ambulance/routing?country_code=${country_code}&lat=${lat}&lng=${lng}`,
    );
  }

  governanceMetrics() {
    return this.request("/api/v1/governance/metrics");
  }
}

export class ApiError extends Error {
  constructor(public status: number, public payload: unknown) {
    super(`API error ${status}`);
    this.name = "ApiError";
  }
}
