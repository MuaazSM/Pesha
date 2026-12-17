// POST /api/batch: types and the same-origin fetch helper. Shapes mirror app/routes/batch.py.
import { ApiError } from "./api";
import type { EshramBest, FamilyResult } from "./types";

export const BATCH_MAX_LINES = 200;
/** Longest line the server accepts, in characters (Unicode code points), the same limit as /api/search. */
export const BATCH_MAX_CHARS = 500;

export type BatchStatus = "ok" | "low" | "degraded" | "skipped";
export type BatchSource = "api" | "cache" | "keyword";

export interface BatchRow {
  /** From the server: 1-based position of the line in the request. After `withSourceLines`: the row the user gave. */
  line: number;
  /** The line as sent. */
  text: string;
  status: BatchStatus;
  embed_source: BatchSource | null;
  /** The top three families, same shape as /api/search results. */
  families: FamilyResult[];
  /** The top family's `eshram_best`; null when the row was skipped or that family has no e-Shram occupation. */
  eshram_best: EshramBest | null;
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

/** Length in Unicode code points, as the server counts it (Python len), not UTF-16 units. */
export function charCount(text: string): number {
  return Array.from(text).length;
}

/** The source line numbers of the lines the server would reject as too long. */
export function tooLongLines(lines: string[], sourceLines: number[]): number[] {
  const over: number[] = [];
  lines.forEach((line, i) => {
    if (charCount(line) > BATCH_MAX_CHARS) over.push(sourceLines[i]);
  });
  return over;
}

/** The response with each row's `line` replaced by the source row number of the line sent at that position. */
export function withSourceLines(response: BatchResponse, sourceLines: number[]): BatchResponse {
  return {
    ...response,
    rows: response.rows.map((row) => ({ ...row, line: sourceLines[row.line - 1] ?? row.line })),
  };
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
