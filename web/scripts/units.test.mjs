// Unit tests for pure TypeScript modules, run by Node's own type stripping (Node 22.18+): no test framework, no build.
// `node --test scripts/units.test.mjs` from web/. Only modules with type-only imports can be loaded this way.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const WEB = join(dirname(fileURLToPath(import.meta.url)), "..");
const load = (path) => import(pathToFileURL(join(WEB, path)).href);

// ---- /slip/?code= : which codes are looked up -------------------------------------------------------------

test("slip: every occupation code in the shipped index is looked up", async () => {
  const { isOccupationCode } = await load("app/slip/slipCode.ts");
  const records = readFileSync(join(WEB, "..", "data", "processed", "occupations.jsonl"), "utf8")
    .split("\n")
    .filter(Boolean)
    .map((line) => JSON.parse(line).code);
  assert.ok(records.length > 3000, "occupations.jsonl looks empty");
  const rejected = records.filter((code) => !isOccupationCode(code));
  assert.deepEqual(rejected, []);
});

test("slip: valid and unknown-but-well-formed codes are looked up (the API decides unknown)", async () => {
  const { isOccupationCode } = await load("app/slip/slipCode.ts");
  for (const code of ["7531.0100", "0000.0000", "9999.9999"]) assert.equal(isOccupationCode(code), true, code);
});

test("slip: missing and malformed codes are not looked up", async () => {
  const { isOccupationCode } = await load("app/slip/slipCode.ts");
  const bad = [null, "", " ", "7531", "7531.01", "7531.01000", "abc", "7531-0100", " 7531.0100", "7531.0100 ",
    "7531.0100/../x", "<script>", "७५३१.०१००", "7531.0100\n"];
  for (const code of bad) assert.equal(isOccupationCode(code), false, JSON.stringify(code));
});

test("slip: spaces and a trailing full stop or comma from a chat app are removed before the check", async () => {
  const { isOccupationCode, slipCode } = await load("app/slip/slipCode.ts");
  for (const raw of [" 7531.0100", "7531.0100 ", "7531.0100.", "7531.0100,", "(7531.0100)", "\t7531.0100\n"]) {
    const code = slipCode(raw);
    assert.equal(isOccupationCode(code), raw.startsWith("(") ? false : true, JSON.stringify(raw));
  }
  assert.equal(slipCode(null), null);
  for (const raw of ["abc", "7531", "7531.0100/../x", "<script>", "७५३१.०१००"]) {
    assert.equal(isOccupationCode(slipCode(raw)), false, JSON.stringify(raw));
  }
});

test("slip: only a 404 means 'no such occupation'", async () => {
  const { isNotFound } = await load("app/slip/slipCode.ts");
  assert.equal(isNotFound(404), true);
  for (const status of [undefined, 0, 400, 429, 500, 503]) assert.equal(isNotFound(status), false, String(status));
});

// ---- batch CSV download: bytes, encoding, columns, quoting --------------------------------------------------

const family = (code, title, occupations = []) => ({ family_code: code, family_title: title, occupations });
const ROWS = [
  {
    line: 1, text: "आमि দর্জি, জামাকাপড় সেলাই করি", status: "ok", embed_source: "cache",
    families: [family("7531", "Tailors, Dressmakers, Furriers and Hatters", [{ code: "7531.0500", title: "Shirt Maker" }]),
      family("7533", "Sewing, Embroidery and Related Workers"), family("7318", "Handicraft Workers in Textile")],
    eshram_codes: [{ code: "7531.0100", title: "Tailor, General", job_role: "Tailor", sector: "Apparel" }],
  },
  { line: 2, text: 'he said "darzi", then left', status: "low", embed_source: "api", families: [], eshram_codes: [] },
  { line: 3, text: "two\nlines, one cell", status: "degraded", embed_source: "keyword", families: [], eshram_codes: [] },
  { line: 4, text: "=HYPERLINK(\"x\")", status: "low", embed_source: "keyword", families: [], eshram_codes: [] },
  { line: 5, text: "", status: "skipped", embed_source: null, families: [], eshram_codes: [] },
];

/** Runs downloadCsv with the few browser objects it touches stubbed, and returns the Blob it saved. */
async function downloadedBlob(rows) {
  const { downloadCsv } = await load("app/batch/csv.ts");
  let saved = null;
  let clickedName = null;
  const realCreate = URL.createObjectURL;
  const hadDocument = "document" in globalThis;
  URL.createObjectURL = (blob) => {
    saved = blob;
    return "blob:test";
  };
  globalThis.document = {
    createElement: () => ({ click() { clickedName = this.download; }, remove() {} }),
    body: { appendChild() {} },
  };
  try {
    downloadCsv(rows, "nco-codes.csv");
  } finally {
    URL.createObjectURL = realCreate;
    if (!hadDocument) delete globalThis.document;
  }
  return { blob: saved, name: clickedName };
}

test("csv: the downloaded file starts with the UTF-8 byte-order mark EF BB BF", async () => {
  const { blob, name } = await downloadedBlob(ROWS);
  assert.equal(name, "nco-codes.csv");
  assert.match(blob.type, /^text\/csv;\s*charset=utf-8$/i);
  const bytes = new Uint8Array(await blob.arrayBuffer());
  assert.deepEqual([...bytes.slice(0, 3)], [0xef, 0xbb, 0xbf]);
  assert.notDeepEqual([...bytes.slice(3, 6)], [0xef, 0xbb, 0xbf], "BOM written twice");
});

test("csv: Indian scripts survive byte for byte; every row has 13 columns; quoting round-trips", async () => {
  const { parseCsv } = await load("app/batch/csv.ts");
  const { blob } = await downloadedBlob(ROWS);
  const text = new TextDecoder("utf-8", { fatal: true }).decode(await blob.arrayBuffer()); // strips the BOM
  const table = parseCsv(text).filter((row) => !(row.length === 1 && row[0] === ""));
  assert.equal(table.length, 1 + ROWS.length);
  for (const row of table) assert.equal(row.length, 13, JSON.stringify(row));
  assert.equal(table[0][0], "line");
  assert.equal(table[0][12], "embed_source");
  assert.equal(table[1][1], ROWS[0].text);
  assert.equal(table[1][3], "7531");
  assert.equal(table[1][5], "7531.0500 Shirt Maker");
  assert.equal(table[1][7], "7531.0100");
  assert.equal(table[2][1], ROWS[1].text, "doubled quotes must round-trip");
  assert.equal(table[3][1], ROWS[2].text, "a line break inside a cell must not split the row");
  assert.equal(table[4][1], "'" + ROWS[3].text, "formula guard");
  assert.equal(table[5][2], "skipped");
  assert.ok(text.endsWith("\r\n"));
});
