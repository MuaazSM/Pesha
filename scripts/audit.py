"""One-model audit (PRD §9.3): exits 1 if any check fails. Prints one line per check.

Never prints the value of PARAM2_API_KEY, or any part of it; for a leak it prints only the file path.
"""
from __future__ import annotations

import ast
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
SELF = "scripts/audit.py"

BANNED_MODULES = ["openai", "anthropic", "cohere", "sentence_transformers", "langchain", "faiss", "chromadb",
                  "fasttext", "langdetect", "lingua", "spacy", "nltk", "sklearn"]
# Distribution names that differ from the module name.
DIST_NAMES = {"sklearn": ["scikit-learn"], "sentence_transformers": ["sentence-transformers"],
              "lingua": ["lingua-language-detector"], "faiss": ["faiss-cpu", "faiss-gpu"]}
BANNED_STRINGS = ["/v1/rerank", "/v1/score", "chat/completions", ".generate("]
HEAVY = ["torch", "transformers"]
NOT_ON_SERVER = ["beautifulsoup4", "pdfplumber", "pypdfium2"]

# PRD §9.2 web-build row.
WEB_DEPENDENCIES = {"next": "16.5.2", "react": "19.3.1", "react-dom": "19.3.1"}
WEB_DEV_DEPENDENCIES = {"typescript": "5.9.3", "@types/react": "19.3.4", "@types/react-dom": "19.3.0",
                        "@types/node": "26.6.12"}

# PRD §9.3, exactly.
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data:; font-src 'self'; connect-src 'self'")
REPO_URL = "https://github.com/MuaazSM/Pesha"
NCS_JOBS = "https://ncs.gov.in/job-listing"

Result = tuple[bool, str]  # (passed, detail)


def tracked_files() -> list[str]:
    out = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"], cwd=ROOT,
                         capture_output=True, check=True).stdout.decode("utf-8")
    return sorted({p for p in out.split("\0") if p and (ROOT / p).is_file()})


def norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def lock_packages() -> set[str]:
    path = ROOT / "requirements.lock"
    names: set[str] = set()
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\s*([A-Za-z0-9][A-Za-z0-9._-]*)", line)
            if m and not line.lstrip().startswith("#"):
                names.add(norm(m.group(1)))
    return names


def python_imports(path: Path) -> set[str]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
    except (SyntaxError, UnicodeDecodeError):
        return set()
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            found.add(node.module.split(".")[0])
    return found


def find_in_files(files: list[str], needles: list[str]) -> list[str]:
    encoded = [n.encode("utf-8") for n in needles]
    return [p for p in files if p != SELF and any(n in (ROOT / p).read_bytes() for n in encoded)]


def check_banned_modules(files: list[str]) -> Result:
    importable = [m for m in BANNED_MODULES if _importable(m)]
    locked = lock_packages()
    named = [m for m in BANNED_MODULES if norm(m) in locked or any(norm(d) in locked for d in DIST_NAMES.get(m, []))]
    problems = [f"importable: {m}" for m in importable] + [f"in requirements.lock: {m}" for m in named]
    return not problems, "; ".join(problems)


def _importable(module: str) -> bool:
    try:
        return importlib.util.find_spec(module) is not None
    except (ImportError, ValueError):
        return False


def check_banned_strings(files: list[str]) -> Result:
    hits = find_in_files(files, BANNED_STRINGS)
    return not hits, "in: " + ", ".join(hits)


def check_no_planning_links(files: list[str]) -> Result:
    # A link: markdown target, href/src/url(), or a URL that points into docs-local/.
    link = re.compile(r"\]\(\s*<?[^)\s]*docs-local|(?:href|src)\s*=\s*[\"']?[^\"'\s>]*docs-local|url\(\s*[\"']?[^)]*docs-local"
                      r"|https?://\S*docs-local", re.IGNORECASE)
    hits = []
    for p in files:
        if p == SELF:
            continue
        data = (ROOT / p).read_bytes()
        if b"docs-local" in data and link.search(data.decode("utf-8", errors="ignore")):
            hits.append(p)
    return not hits, "in: " + ", ".join(hits)


def check_web_package() -> Result:
    path = ROOT / "web" / "package.json"
    if not path.is_file():
        return True, "skip (not present)"
    pkg = json.loads(path.read_text(encoding="utf-8"))
    problems = []
    for field, allowed in (("dependencies", WEB_DEPENDENCIES), ("devDependencies", WEB_DEV_DEPENDENCIES)):
        have = pkg.get(field, {})
        for name, version in have.items():
            if name not in allowed:
                problems.append(f"{field}: {name} not allowed")
            elif version != allowed[name]:
                problems.append(f"{field}: {name} is {version}, expected {allowed[name]}")
    for field in ("peerDependencies", "optionalDependencies"):
        problems += [f"{field}: {n} not allowed" for n in pkg.get(field, {})]
    return not problems, "; ".join(problems)


def check_httpx_scope(files: list[str]) -> Result:
    hits = [p for p in files if p.startswith("app/") and p.endswith(".py") and p != "app/embed/api.py"
            and "httpx" in python_imports(ROOT / p)]
    return not hits, "imported in: " + ", ".join(hits)


def check_no_heavy(files: list[str]) -> Result:
    problems = []
    for p in files:
        if p.endswith(".py") and p != SELF:
            for mod in sorted(set(HEAVY) & python_imports(ROOT / p)):
                problems.append(f"{mod} imported in {p}")
    pyproject = ROOT / "pyproject.toml"
    if pyproject.is_file():
        text = pyproject.read_text(encoding="utf-8")
        problems += [f"{h} named in pyproject.toml" for h in HEAVY if re.search(rf"(?<![A-Za-z0-9_]){h}(?![A-Za-z0-9_])", text, re.I)]
    locked = lock_packages()
    problems += [f"{h} named in requirements.lock" for h in HEAVY if h in locked]
    return not problems, "; ".join(problems)


def check_lock_build_only() -> Result:
    locked = lock_packages()
    named = [n for n in NOT_ON_SERVER if n in locked]
    return not named, "in requirements.lock: " + ", ".join(named)


def check_dockerignore() -> Result:
    path = ROOT / ".dockerignore"
    if not path.is_file():
        return False, ".dockerignore is missing"
    lines = {ln.strip() for ln in path.read_text(encoding="utf-8").splitlines()}
    missing = []
    if ".env" not in lines:
        missing.append(".env")
    if not ({"docs-local/", "docs-local", "/docs-local/", "/docs-local"} & lines):
        missing.append("docs-local/")
    return not missing, "missing: " + ", ".join(missing)


META_NOTRANSLATE = re.compile(r"<meta\s+[^>]*name=[\"']google[\"'][^>]*content=[\"']notranslate[\"']"
                              r"|<meta\s+[^>]*content=[\"']notranslate[\"'][^>]*name=[\"']google[\"']", re.I)
HTML_TRANSLATE = re.compile(r"<html\b[^>]*\btranslate=[\"']no[\"']", re.I)
# src/href in any case; CSS url( in lower case only, so JavaScript's `new URL("...")` (a feature check in the
# Next.js runtime, not a resource load) is not mistaken for a stylesheet reference.
EXTERNAL = re.compile(r"(?P<attr>\b(?i:src|href)\s*=\s*|(?<![A-Za-z])url\(\s*)[\"']?(?P<url>(?:https?:)?//[^\s\"')>]+)")
TEXT_SUFFIXES = {".html", ".htm", ".css", ".js", ".mjs", ".txt", ".json", ".svg", ".xml", ".webmanifest"}


def allowed_external(attr: str, url: str) -> bool:
    if not attr.lower().startswith("href"):
        return False
    if url == NCS_JOBS or url.startswith(NCS_JOBS + "/"):
        return True  # links to job posts on the National Career Service portal
    host = urlparse(url).hostname or ""
    if url.startswith("https://") and (host.endswith((".gov.in", ".nic.in")) or host == "maandhan.in"):
        return True  # links to official scheme pages
    return url == REPO_URL or url.startswith((REPO_URL + "#", REPO_URL + "/", REPO_URL + "?"))


def check_web_out() -> Result:
    out = ROOT / "web" / "out"
    if not out.is_dir():
        return True, "skip (not present)"
    problems = []
    index = out / "index.html"
    if not index.is_file():
        problems.append("out/index.html missing")
    else:
        html = index.read_text(encoding="utf-8", errors="ignore")
        if not HTML_TRANSLATE.search(html):
            problems.append('out/index.html lacks translate="no"')
        if not META_NOTRANSLATE.search(html):
            problems.append("out/index.html lacks the notranslate meta")
    for path in sorted(out.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for m in EXTERNAL.finditer(text):
            if not allowed_external(m.group("attr"), m.group("url")):
                problems.append(f"other host referenced in web/out/{path.relative_to(out).as_posix()}: {m.group('url')[:80]}")
                break
    return not problems, "; ".join(problems)


def check_csp() -> Result:
    source = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "CSP" for t in node.targets):
            try:
                value = ast.literal_eval(node.value)
            except ValueError:
                return False, "CSP in app/main.py is not a plain string"
            return value == CSP, "CSP in app/main.py differs from PRD 9.3"
    return False, "no CSP constant in app/main.py"


def check_key_not_tracked(files: list[str]) -> Result:
    key = os.environ.get("PARAM2_API_KEY", "")
    if not key:
        return True, "skip (PARAM2_API_KEY not set)"
    needle = key.encode("utf-8")
    hits = [p for p in files if needle in (ROOT / p).read_bytes()]
    return not hits, "key value found in: " + ", ".join(hits)  # paths only, never the value


def run_checks() -> list[tuple[str, Result]]:
    files = tracked_files()
    return [
        ("banned modules not importable, not in requirements.lock", check_banned_modules(files)),
        ("no /v1/rerank, /v1/score, chat/completions, .generate( in tracked files", check_banned_strings(files)),
        ("no tracked file links to docs-local/", check_no_planning_links(files)),
        ("web/package.json matches the PRD 9.2 web-build row", check_web_package()),
        ("httpx imported only in app/embed/api.py", check_httpx_scope(files)),
        ("torch and transformers absent", check_no_heavy(files)),
        ("requirements.lock has no beautifulsoup4, pdfplumber, pypdfium2", check_lock_build_only()),
        (".dockerignore lists .env and docs-local/", check_dockerignore()),
        ("web/out: notranslate, no other hosts", check_web_out()),
        ("CSP in app/main.py equals PRD 9.3", check_csp()),
        ("PARAM2_API_KEY value in no tracked file", check_key_not_tracked(files)),
    ]


def main() -> int:
    failed = 0
    for name, (passed, detail) in run_checks():
        if passed:
            print(f"pass  {name}" + (f" [{detail}]" if detail.startswith("skip") else ""))
        else:
            failed += 1
            print(f"FAIL  {name}: {detail}")
    print(f"{failed} check(s) failed" if failed else "all checks passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
