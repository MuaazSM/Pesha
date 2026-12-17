// Checks on the built static site (run after `next build` with `node --test scripts/check-build.mjs`).
// Page settings keep the browser's own translation and spelling models out; the site may reach no other host;
// every string key used by a component exists with English and Hindi text.
import { test } from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { dirname, extname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const WEB = join(dirname(fileURLToPath(import.meta.url)), "..");
const OUT = join(WEB, "out");
const ALLOWED_EXTERNAL_HREFS = new Set(["https://github.com/MuaazSM/Pesha", "https://github.com/MuaazSM/Pesha#readme"]);
// Links (never loads) to job posts on the government's National Career Service portal, shown with each family.
const NCS_JOBS = "https://ncs.gov.in/job-listing";
// Links (never loads) to official scheme pages: https on a .gov.in or .nic.in host, or maandhan.in.
const isOfficialSite = (url) => {
  try {
    const u = new URL(url);
    return u.protocol === "https:" && (/\.(gov|nic)\.in$/.test(u.hostname) || u.hostname === "maandhan.in");
  } catch {
    return false;
  }
};
const TEXT_EXTENSIONS = new Set([".html", ".js", ".css", ".txt", ".json", ".svg", ".xml", ".webmanifest", ".map"]);
const SKIP_DIRS = new Set(["node_modules", ".next", "out", "scripts", "public"]);

function walk(dir, keep) {
  const files = [];
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) {
      if (!SKIP_DIRS.has(name) || dir !== WEB) files.push(...walk(path, keep));
    } else if (keep(path)) {
      files.push(path);
    }
  }
  return files;
}

function read(path) {
  return readFileSync(path, "utf8");
}

const isExternal = (url) => /^(?:[a-z][a-z0-9+.-]*:)?\/\//i.test(url.trim());

function externalReferences(text) {
  const found = [];
  // HTML attributes and their compiled JS form: src="…", href='…', href:"…", src:`…`
  // and the escaped form inside inline flight data: \"href\":\"…\"
  const attr = /\b(src|href|srcset|action|poster)\\?["']?\s*[=:]\s*\\?["'`]?([^"'`\\\s>]*)/gi;
  for (const m of text.matchAll(attr)) {
    if (isExternal(m[2])) found.push({ kind: m[1].toLowerCase(), url: m[2] });
  }
  // CSS url(...) is lowercase; case-sensitive so the JS URL constructor (new URL("…")) is not mistaken for it.
  const cssUrl = /(?<![A-Za-z0-9_$.])url\(\s*\\?["']?([^"')\\\s]+)/g;
  for (const m of text.matchAll(cssUrl)) {
    if (isExternal(m[1])) found.push({ kind: "url", url: m[1] });
  }
  const cssImport = /@import\s+["']([^"']+)/gi;
  for (const m of text.matchAll(cssImport)) {
    if (isExternal(m[1])) found.push({ kind: "import", url: m[1] });
  }
  return found;
}

function stringTable() {
  const source = read(join(WEB, "lib", "strings.ts"));
  const entry = /^\s{2}([A-Z][A-Z0-9_]*):\s*\{\s*en:\s*"((?:[^"\\]|\\.)*)",\s*hi:\s*"((?:[^"\\]|\\.)*)"\s*\},\s*$/gm;
  const table = new Map();
  for (const m of source.matchAll(entry)) table.set(m[1], { en: m[2], hi: m[3] });
  return table;
}

function usedKeys() {
  const files = walk(WEB, (p) => p.endsWith(".tsx"));
  const keys = new Map();
  // t("KEY"), str("KEY", …), message="KEY", and any quoted KEY_LIKE literal (keys passed through props or maps).
  const pattern = /["'`]([A-Z][A-Z0-9]*_[A-Z0-9_]+)["'`]/g;
  for (const file of files) {
    for (const m of read(file).matchAll(pattern)) {
      if (!keys.has(m[1])) keys.set(m[1], relative(WEB, file));
    }
  }
  return keys;
}

test("the built pages exist", () => {
  assert.ok(existsSync(join(OUT, "index.html")), "out/index.html is missing");
  assert.ok(existsSync(join(OUT, "search", "index.html")), "out/search/index.html is missing");
  assert.ok(existsSync(join(OUT, "slip", "index.html")), "out/slip/index.html is missing");
  assert.ok(existsSync(join(OUT, "browse", "index.html")), "out/browse/index.html is missing");
  assert.ok(existsSync(join(OUT, "batch", "index.html")), "out/batch/index.html is missing");
});

test("both pages switch off browser translation", () => {
  for (const page of ["index.html", join("search", "index.html"), join("slip", "index.html"), join("browse", "index.html"),
    join("batch", "index.html")]) {
    const html = read(join(OUT, page));
    assert.match(html, /<html[^>]*\blang="en"/, `${page}: <html lang="en"> missing`);
    assert.match(html, /<html[^>]*\btranslate="no"/, `${page}: translate="no" missing`);
    assert.match(html, /<meta\s+name="google"\s+content="notranslate"\s*\/?>/, `${page}: notranslate meta missing`);
  }
});

test("the built search page switches off spell-checking", () => {
  const html = read(join(OUT, "search", "index.html"));
  // HTML attribute names are case-insensitive; React writes spellCheck="false".
  assert.match(html, /spellcheck="false"/i, "search page: spellcheck=\"false\" missing");
  assert.match(html, /autocorrect="off"/i, "search page: autocorrect=\"off\" missing");
  assert.match(html, /autocapitalize="off"/i, "search page: autocapitalize=\"off\" missing");
  const landing = read(join(OUT, "index.html"));
  assert.match(landing, /spellcheck="false"/i, "landing page: spellcheck=\"false\" missing");
  const batch = read(join(OUT, "batch", "index.html"));
  assert.match(batch, /spellcheck="false"/i, "batch page: spellcheck=\"false\" missing");
});

test("no file in out/ points to another host, except the README, repository, NCS job and official scheme links", () => {
  const files = walk(OUT, (p) => TEXT_EXTENSIONS.has(extname(p)));
  assert.ok(files.length > 0, "out/ has no text files");
  const problems = [];
  for (const file of files) {
    for (const ref of externalReferences(read(file))) {
      if (ref.kind === "href" && ALLOWED_EXTERNAL_HREFS.has(ref.url)) continue;
      if (ref.kind === "href" && (ref.url === NCS_JOBS || ref.url.startsWith(`${NCS_JOBS}/`))) continue;
      if (ref.kind === "href" && isOfficialSite(ref.url)) continue;
      problems.push(`${relative(OUT, file)}: ${ref.kind} ${ref.url}`);
    }
  }
  assert.deepEqual(problems, [], `external references:\n${problems.join("\n")}`);
});

test("every string key used in a component exists with English and Hindi text", () => {
  const table = stringTable();
  assert.ok(table.size > 0, "no entries parsed from lib/strings.ts");
  const problems = [];
  for (const [key, file] of usedKeys()) {
    const entry = table.get(key);
    if (!entry) problems.push(`${file}: ${key} is not in strings.ts`);
    else if (!entry.en.trim() || !entry.hi.trim()) problems.push(`${key}: empty English or Hindi`);
  }
  assert.deepEqual(problems, [], problems.join("\n"));
});

test("every strings.ts entry has English and Hindi text", () => {
  const empty = [...stringTable()].filter(([, v]) => !v.en.trim() || !v.hi.trim()).map(([k]) => k);
  assert.deepEqual(empty, []);
});

test("every line of the STRINGS table is in the checked format", () => {
  const lines = read(join(WEB, "lib", "strings.ts")).split("\n").filter((l) => /^\s{2}[A-Z][A-Z0-9_]*:/.test(l));
  assert.equal(stringTable().size, lines.length);
});

test("both built pages carry the EN | हिं toggle, and the page starts in English", () => {
  for (const page of ["index.html", join("search", "index.html")]) {
    const html = read(join(OUT, page));
    assert.match(html, /<button[^>]*\blang="en"[^>]*>EN<\/button>/, `${page}: EN toggle button missing`);
    assert.match(html, /<button[^>]*\blang="hi"[^>]*>हिं<\/button>/, `${page}: हिं toggle button missing`);
    assert.match(html, /<html[^>]*\blang="en"/, `${page}: the built page must start with lang="en"`);
  }
});

test("components read strings through the language context, not the English-only t()", () => {
  const offenders = walk(WEB, (p) => p.endsWith(".tsx"))
    .filter((file) => /import\s*\{[^}]*\bt\b[^}]*\}\s*from\s*"@\/lib\/strings"/.test(read(file)))
    .map((file) => relative(WEB, file))
    // app/layout.tsx uses the English t() for the static page metadata, where no React context exists.
    .filter((file) => file !== join("app", "layout.tsx"));
  assert.deepEqual(offenders, [], `use useI18n().t in: ${offenders.join(", ")}`);
});

test("localStorage is only touched inside try/catch", () => {
  const source = read(join(WEB, "lib", "i18n.tsx"));
  const uses = source.match(/localStorage\./g) ?? [];
  assert.ok(uses.length > 0, "i18n.tsx does not use localStorage");
  for (const m of source.matchAll(/localStorage\./g)) {
    const before = source.slice(0, m.index);
    const lastTry = before.lastIndexOf("try {");
    const lastCatch = before.lastIndexOf("} catch");
    assert.ok(lastTry > lastCatch, `localStorage use at offset ${m.index} is outside a try block`);
  }
});

test("official titles and descriptions are marked lang=\"en\"", () => {
  const checks = [
    ["components/FamilyCard.tsx", /<h3[^>]*lang="en"/],
    ["components/OccupationRow.tsx", /className=\{styles\.description\} lang="en"/],
    ["components/OccupationRow.tsx", /className=\{styles\.title\} lang="en"/],
  ];
  for (const [file, pattern] of checks) assert.match(read(join(WEB, file)), pattern, `${file}: ${pattern}`);
});
