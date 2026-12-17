// CSV in and out, entirely in the browser. Nothing here is uploaded.
import type { BatchRow } from "@/lib/batch";

/** RFC 4180-style parse: quoted fields may hold commas, line breaks and doubled quotes. */
export function parseCsv(input: string): string[][] {
  const text = input.charCodeAt(0) === 0xfeff ? input.slice(1) : input;
  const rows: string[][] = [];
  let row: string[] = [];
  let field = "";
  let quoted = false;
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (quoted) {
      if (ch === '"') {
        if (text[i + 1] === '"') {
          field += '"';
          i++;
        } else {
          quoted = false;
        }
      } else {
        field += ch;
      }
    } else if (ch === '"' && field === "") {
      quoted = true;
    } else if (ch === ",") {
      row.push(field);
      field = "";
    } else if (ch === "\n" || ch === "\r") {
      if (ch === "\r" && text[i + 1] === "\n") i++;
      row.push(field);
      rows.push(row);
      row = [];
      field = "";
    } else {
      field += ch;
    }
  }
  if (field !== "" || row.length > 0) {
    row.push(field);
    rows.push(row);
  }
  return rows;
}

const HEADER_NAMES = new Set(["text", "description"]);

/** The first column of each data row, with the spreadsheet row it came from. */
export interface CsvLines {
  /** First-column text per data row; line breaks inside a quoted cell become spaces. */
  lines: string[];
  /** 1-based spreadsheet row of each entry in `lines`. A header row, when present, is row 1. */
  rows: number[];
}

/** The first column of every row, without a header row named text or description. */
export function firstColumn(input: string): CsvLines {
  const parsed = parseCsv(input);
  const skip = parsed.length > 0 && HEADER_NAMES.has((parsed[0][0] ?? "").trim().toLowerCase()) ? 1 : 0;
  const lines: string[] = [];
  const rows: number[] = [];
  for (let i = skip; i < parsed.length; i++) {
    lines.push((parsed[i][0] ?? "").replace(/\r\n|\r|\n/g, " "));
    rows.push(i + 1); // each parsed record is one spreadsheet row, even if a quoted cell spans lines
  }
  return { lines, rows };
}

const COLUMNS = [
  "line",
  "text",
  "status",
  "family_code",
  "family_title",
  "occupation_code",
  "occupation_title",
  "eshram_codes",
  "eshram_code_if_single",
  "family_2_code",
  "family_2_title",
  "family_3_code",
  "family_3_title",
  "embed_source",
];

// OWASP CSV injection guidance: a cell that starts with one of these could be run as a formula by a
// spreadsheet program, so it gets a leading apostrophe. Applied to every cell, user text or not.
const FORMULA_START = new Set(["=", "+", "-", "@", "\t", "\r"]);

/** The value with a leading apostrophe if its first character could start a spreadsheet formula. */
export function guardFormula(value: string): string {
  return value.length > 0 && FORMULA_START.has(value[0]) ? `'${value}` : value;
}

/** One CSV cell: formula guard first, then RFC 4180 quoting. */
export function cell(value: string | number | null | undefined): string {
  const s = guardFormula(value === null || value === undefined ? "" : String(value));
  return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
}

/** Every e-Shram code of the top family, code order, as "code job_role" joined by " | " (as published). */
function eshramCodesCell(row: BatchRow): string {
  return row.eshram_codes.map((e) => `${e.code} ${e.job_role}`).join(" | ");
}

/** The results as CSV text, official titles exactly as returned (apart from the formula guard in `cell`). */
export function resultsCsv(rows: BatchRow[]): string {
  const lines = [COLUMNS.join(",")];
  for (const row of rows) {
    const [f1, f2, f3] = row.families;
    const occ = f1?.occupations[0];
    lines.push(
      [
        row.line,
        row.text,
        row.status,
        f1?.family_code,
        f1?.family_title,
        occ?.code,
        occ?.title,
        eshramCodesCell(row),
        row.eshram_codes.length === 1 ? row.eshram_codes[0].code : "",
        f2?.family_code,
        f2?.family_title,
        f3?.family_code,
        f3?.family_title,
        row.embed_source,
      ]
        .map(cell)
        .join(","),
    );
  }
  return lines.join("\r\n") + "\r\n";
}

/** Saves the CSV as a UTF-8 file with a byte-order mark, so spreadsheet programs read Indian scripts correctly. */
export function downloadCsv(rows: BatchRow[], filename: string): void {
  const blob = new Blob(["﻿", resultsCsv(rows)], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 0);
}
