"""scripts/readme_tables.py on a temporary README; scripts/check_live.py against an httpx.MockTransport."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import httpx
import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"


def load_script(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


readme_tables = load_script("readme_tables")
check_live = load_script("check_live")

README = "# T\n<!-- EVAL:START -->\nold\n<!-- EVAL:END -->\ntext\n<!-- LIVE:START -->\nold\n<!-- LIVE:END -->\nend\n"


def test_readme_tables_replaces_blocks(tmp_path):
    readme, eval_md, live = tmp_path / "README.md", tmp_path / "eval.md", tmp_path / "live.json"
    readme.write_text(README, encoding="utf-8")
    eval_md.write_text("| a | b |\n|---|---|\n| 1 | 2 |\n", encoding="utf-8")
    live.write_text(json.dumps({"host": "example.org", "n": 6, "median_ms": 410, "p90_ms": 900}), encoding="utf-8")
    readme_tables.update_readme(readme, eval_md, live)
    out = readme.read_text(encoding="utf-8")
    assert "| a | b |\n|---|---|\n| 1 | 2 |" in out
    assert "median 410 ms, p90 900 ms" in out and "example.org" in out
    assert "old" not in out and out.startswith("# T\n") and out.endswith("end\n")
    readme_tables.update_readme(readme, eval_md, live)
    assert readme.read_text(encoding="utf-8") == out  # idempotent


def test_readme_tables_keeps_live_block_without_timing(tmp_path):
    readme, eval_md = tmp_path / "README.md", tmp_path / "eval.md"
    readme.write_text(README, encoding="utf-8")
    eval_md.write_text("TABLE\n", encoding="utf-8")
    readme_tables.update_readme(readme, eval_md, tmp_path / "missing.json")
    out = readme.read_text(encoding="utf-8")
    assert "TABLE" in out and "<!-- LIVE:START -->\nold\n<!-- LIVE:END -->" in out


@pytest.mark.parametrize("missing", ["<!-- EVAL:START -->", "<!-- LIVE:END -->"])
def test_readme_tables_fails_on_missing_marker(tmp_path, missing):
    readme, eval_md = tmp_path / "README.md", tmp_path / "eval.md"
    readme.write_text(README.replace(missing, ""), encoding="utf-8")
    eval_md.write_text("TABLE\n", encoding="utf-8")
    before = readme.read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="marker"):
        readme_tables.update_readme(readme, eval_md, tmp_path / "none.json")
    assert readme.read_text(encoding="utf-8") == before


CHIPS = {"gate-01": "q one", "gate-13": "q two", "gate-17": "q three", "gate-22": "press wala",
         "gate-24": "maid", "gate-25": "delivery boy"}


def make_root(tmp_path: Path) -> Path:
    (tmp_path / "eval").mkdir()
    (tmp_path / "reports").mkdir()
    rows = [{"id": k, "text": v} for k, v in CHIPS.items()] + [{"id": "gate-02", "text": "other"}]
    (tmp_path / "eval" / "gate.jsonl").write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    return tmp_path


def fake_server(seen: list[str], *, api_source: str = "api", n_results: int = 5, html: bool = True):
    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/api/health":
            return httpx.Response(200, json={"status": "ok", "version": "t", "embed_backend": "api",
                                             "api_key_present": True, "example_query": "press wala"})
        if path == "/api/search":
            q = json.loads(request.content)["q"]
            seen.append(q)
            source = api_source if q.startswith(check_live.NEVER_SEEN_PREFIX) else "cache"
            return httpx.Response(200, json={"embed_source": source, "results": [{}] * n_results,
                                             "timing_ms": {"total": 100 + len(seen)}})
        if path in ("/", "/search/"):
            return httpx.Response(200, headers={"content-type": "text/html"},
                                  text="<!doctype html><html></html>" if html else "{}")
        return httpx.Response(404)
    return handler


def run_check(tmp_path, handler) -> int:
    client = httpx.Client(base_url="http://testserver", transport=httpx.MockTransport(handler))
    return check_live.run("http://testserver", client=client, root=make_root(tmp_path))


def test_check_live_passes_and_writes_timing(tmp_path):
    seen: list[str] = []
    assert run_check(tmp_path, fake_server(seen)) == 0
    new = [q for q in seen if q.startswith(check_live.NEVER_SEEN_PREFIX)]
    assert len(new) == 1 and new[0].split()[-1].isdigit()
    assert [q for q in seen if q not in new] == ["press wala"] + list(CHIPS.values())
    timing = json.loads((tmp_path / "reports" / "live_timing.json").read_text(encoding="utf-8"))
    assert timing["host"] == "testserver" and timing["n"] == 6
    assert timing["median_ms"] > 0 and timing["p90_ms"] >= timing["median_ms"]


@pytest.mark.parametrize("kwargs", [{"api_source": "cache"}, {"n_results": 3}, {"html": False}])
def test_check_live_fails(tmp_path, kwargs):
    assert run_check(tmp_path, fake_server([], **kwargs)) == 1


def test_check_live_fails_when_health_down(tmp_path):
    assert run_check(tmp_path, lambda request: httpx.Response(503)) == 1
