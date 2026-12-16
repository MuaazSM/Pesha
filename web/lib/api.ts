// Same-origin API client. Every request goes to this site's own /api routes; nothing else is fetched.
import type {
  ConfirmRequest,
  EvalReport,
  HealthResponse,
  OccupationRecord,
  RelatedResponse,
  SearchRequest,
  SearchResponse,
} from "./types";

export class ApiError extends Error {
  constructor(public status: number, public code: string) {
    super(code);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, { credentials: "same-origin", cache: "no-store", ...init });
  if (!response.ok) {
    let code = "internal";
    try {
      const body = await response.json();
      code = body?.error?.code ?? code;
    } catch {
      // body was not JSON; keep the generic code
    }
    throw new ApiError(response.status, code);
  }
  return (await response.json()) as T;
}

export function search(body: SearchRequest, signal?: AbortSignal): Promise<SearchResponse> {
  return request<SearchResponse>("/api/search", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
    signal,
  });
}

/** Log that the person chose this occupation for this query. Sends the query and the code, nothing else. */
export function confirm(body: ConfirmRequest): Promise<{ ok: boolean }> {
  return request<{ ok: boolean }>("/api/confirm", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ q: body.q, code: body.code }),
  });
}

export function occupation(code: string): Promise<OccupationRecord> {
  return request<OccupationRecord>(`/api/occupation/${encodeURIComponent(code)}`);
}

export function related(familyCode: string): Promise<RelatedResponse> {
  return request<RelatedResponse>(`/api/related/${encodeURIComponent(familyCode)}`);
}

export function health(): Promise<HealthResponse> {
  return request<HealthResponse>("/api/health");
}

export function evalReport(): Promise<EvalReport> {
  return request<EvalReport>("/api/eval");
}
