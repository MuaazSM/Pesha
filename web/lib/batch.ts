// POST /api/batch: types and the same-origin fetch helper. Shapes mirror app/routes/batch.py.
import { ApiError } from "./api";
import type { FamilyResult } from "./types";

export const BATCH_MAX_LINES = 200;

export type BatchStatus = "ok" | "low" | "degraded" | "skipped";
export type BatchSource = "api" | "cache" | "keyword";

export interface BatchRow {
  /** 1-based position of the line in the request. */
  line: number;
  /** The line as sent. */
  text: string;
  status: BatchStatus;
  embed_source: BatchSource | null;
  /** The top three families, same shape as /api/search results. */
  families: FamilyResult[];
}

export interface BatchResponse {
  rows: BatchRow[];
  n_ok: number;
  /** Rows with status low or degraded. */
  n_check: number;
}

export function needsCheck(status: BatchStatus): boolean {
  return status === "low" || status === "degraded";
}

export async function batch(lines: string[], signal?: AbortSignal): Promise<BatchResponse> {
  const response = await fetch("/api/batch", {
    method: "POST",
    credentials: "same-origin",
    cache: "no-store",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ lines }),
    signal,
  });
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
  return (await response.json()) as BatchResponse;
}
