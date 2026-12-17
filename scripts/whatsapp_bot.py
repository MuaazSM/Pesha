"""WhatsApp bot: a worker sends a description of their work, the bot replies with the closest official codes.

Runs beside GoWA (github.com/aldinokemal/go-whatsapp-web-multidevice), which links a WhatsApp number and
forwards incoming messages to this script's webhook. The bot asks the running Pesha service (POST /api/search,
the same search as the website; no other model, no other call) and sends the answer back through GoWA's
POST /send/message. Standard library only.

Every word the bot sends is either a fixed string read from web/lib/strings.ts (English and Hindi, side by side),
an official NCO-2015 code and title, an e-Shram job role as published, or a job post exactly as the National
Career Service portal showed it (data/processed/jobs_ncs.csv), or a scheme's official name, link and the trade its
own page names (web/public/schemes.json), or an apprenticeship opening as the government portal lists it
(web/public/apprenticeships.json). Nothing is generated.

Environment:
  PESHA_URL            the Pesha service, default http://localhost:7860
  PUBLIC_URL           base for slip links in replies, default PESHA_URL
  GOWA_URL             the GoWA REST server, default http://localhost:3010 (scripts/run_whatsapp.sh)
  GOWA_BASIC_AUTH      "user:pass" if GoWA runs with --basic-auth
  GOWA_DEVICE_ID       sent as X-Device-Id when set
  GOWA_WEBHOOK_SECRET  GoWA's --webhook-secret; when set, unsigned or wrongly signed requests are refused
  BOT_PORT             port for the webhook, default 8765

Run: python scripts/whatsapp_bot.py   then start GoWA with --webhook="http://<this host>:8765/webhook".
"""

from __future__ import annotations

import base64
import csv
import hashlib
import hmac
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parent.parent
STRINGS_TS = ROOT / "web" / "lib" / "strings.ts"
JOBS_CSV = ROOT / "data" / "processed" / "jobs_ncs.csv"
JOBS_SHOWN = 2
SCHEMES_JSON = ROOT / "web" / "public" / "schemes.json"
APPRENTICESHIPS_JSON = ROOT / "web" / "public" / "apprenticeships.json"

MAX_CHARS = 500
FIRST_FAMILY_SHOWN = 3
OTHER_FAMILIES_SHOWN = 2
MIN_SECONDS_BETWEEN = 3.0
GREETINGS = {"hi", "hii", "hello", "hey", "namaste", "namaskar", "नमस्ते", "नमस्कार", "start", "help"}

_ENTRY = re.compile(r'^\s{2}([A-Z][A-Z0-9_]*):\s*\{\s*en:\s*"((?:[^"\\]|\\.)*)",\s*hi:\s*"((?:[^"\\]|\\.)*)"\s*\},\s*$', re.M)


def load_strings(path: Path = STRINGS_TS) -> dict[str, dict[str, str]]:
    """The interface's fixed strings, exactly as the website shows them."""
    table: dict[str, dict[str, str]] = {}
    for key, en, hi in _ENTRY.findall(path.read_text(encoding="utf-8")):
        table[key] = {"en": json.loads(f'"{en}"'), "hi": json.loads(f'"{hi}"')}
    return table


def both(strings: dict[str, dict[str, str]], key: str) -> str:
    """Hindi line, then English line."""
    return f"{strings[key]['hi']}\n{strings[key]['en']}"


def load_jobs(path: Path = JOBS_CSV) -> dict[str, list[dict[str, str]]]:
    """NCS job posts by family code (pipeline/build_jobs.py); empty when the file is missing."""
    jobs: dict[str, list[dict[str, str]]] = {}
    if path.is_file():
        with path.open(encoding="utf-8", newline="") as fh:
            for row in csv.DictReader(fh):
                jobs.setdefault(row["family_code"], []).append(row)
    return jobs


def load_schemes(path: Path = SCHEMES_JSON) -> dict[str, Any]:
    """Schemes by family (pipeline/build_schemes.py); empty when the file is missing."""
    if not path.is_file():
        return {"schemes": {}, "families": {}}
    return json.loads(path.read_text(encoding="utf-8"))


def load_apprenticeships(path: Path = APPRENTICESHIPS_JSON) -> dict[str, list[dict[str, str]]]:
    """Paid apprenticeship openings by family (pipeline/build_apprenticeships.py); empty when missing."""
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8")).get("families", {})


# ---------- Incoming messages ----------


def signature_ok(secret: str, body: bytes, header: str | None) -> bool:
    """GoWA signs the raw body with HMAC-SHA256 and sends `sha256=<hex>` in X-Hub-Signature-256."""
    if not secret:
        return True
    if not header or not header.startswith("sha256="):
        return False
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header.removeprefix("sha256="))


def incoming_text(event: dict[str, Any]) -> tuple[str, str, str] | None:
    """(chat_id, message_id, text) for a private text message from someone else, otherwise None."""
    if event.get("event") != "message":
        return None
    payload = event.get("payload") or {}
    chat_id = str(payload.get("chat_id") or "")
    text = str(payload.get("body") or "").strip()
    if payload.get("is_from_me") or not chat_id or not text:
        return None
    if not chat_id.endswith("@s.whatsapp.net"):  # groups (@g.us), status, newsletters: ignored
        return None
    return chat_id, str(payload.get("id") or ""), text[:MAX_CHARS]


# ---------- The reply ----------


def slip_link(public_url: str, code: str) -> str:
    return f"{public_url.rstrip('/')}/slip/?{urlencode({'code': code})}"


def format_reply(strings: dict[str, dict[str, str]], response: dict[str, Any], public_url: str,
                 jobs: dict[str, list[dict[str, str]]] | None = None, schemes: dict[str, Any] | None = None,
                 apprenticeships: dict[str, list[dict[str, str]]] | None = None) -> str:
    """The answer for one search: fixed strings, codes, official titles and e-Shram roles only."""
    state = response.get("state")
    results = response.get("results") or []
    if state == "empty":
        return both(strings, "MSG_EMPTY")
    if not results:
        return both(strings, "WORKER_NONE")

    lines: list[str] = [f"*{strings['WORKER_RESULT_HEAD']['hi']}*", strings["WORKER_RESULT_HEAD"]["en"], ""]
    notice = response.get("notice")
    if notice and notice != "MSG_EMPTY" and notice in strings:
        lines += [f"⚠ {both(strings, notice)}", ""]

    first, others = results[0], results[1:]
    picks = [(hit, first) for hit in first.get("occupations", [])[:FIRST_FAMILY_SHOWN]]
    picks += [(fam["occupations"][0], fam) for fam in others[:OTHER_FAMILIES_SHOWN] if fam.get("occupations")]
    for n, (hit, family) in enumerate(picks, start=1):
        lines.append(f"{n}. *{hit['code']}*  {hit['title']}")
        lines.append(f"   {family['family_code']} {family['family_title']}")
        eshram = hit.get("eshram")
        if eshram:
            lines.append(f"   {strings['TAG_ESHRAM']['hi']} / {strings['TAG_ESHRAM']['en']}: {eshram['job_role']}")
        lines.append(f"   {slip_link(public_url, hit['code'])}")
        lines.append("")

    named = (schemes or {}).get("families", {}).get(first["family_code"], [])
    if named:
        lines.append(f"*{strings['SCHEMES_HEAD']['hi']}*")
        lines.append(strings["SCHEMES_HEAD"]["en"])
        for entry in named:
            info = schemes["schemes"].get(entry["scheme"])
            if info:
                lines.append(f"• {info['name']} ({entry['trade']}) {info['url']}")
        lines.append(strings["SCHEMES_NOTE"]["hi"])
        lines.append("")

    posts = (jobs or {}).get(first["family_code"], [])[:JOBS_SHOWN]
    if posts:
        lines.append(f"*{strings['JOBS_HEAD']['hi']}*")
        lines.append(strings["JOBS_HEAD"]["en"])
        for post in posts:
            place = ", ".join(x for x in (post["employer"], post["location"]) if x)
            lines.append(f"• {post['title']} ({place}) {post['url']}")
        lines.append(strings["JOBS_NOTE"]["hi"])
        lines.append(f"{strings['JOBS_SEEN']['hi']} / {strings['JOBS_SEEN']['en']}: {posts[0]['seen_on']}")
        lines.append("")

    openings = (apprenticeships or {}).get(first["family_code"], [])[:1]
    if openings:
        lines.append(f"*{strings['APPR_HEAD']['hi']}*")
        lines.append(strings["APPR_HEAD"]["en"])
        for opening in openings:
            place = ", ".join(x for x in (opening["employer"], opening["location"]) if x)
            stipend = f" {strings['APPR_STIPEND']['en']}{opening['stipend']}" if opening.get("stipend") else ""
            lines.append(f"• {opening['title']} ({place}){stipend} {opening['url']}")
        lines.append("")

    for banner in response.get("banners") or []:
        if banner in strings and banner != "MSG_UNMEASURED":  # not shown to workers
            lines += [both(strings, banner), ""]
    lines += [both(strings, "WORKER_RESULT_SUB"), "", both(strings, "WORKER_HELP"), "", both(strings, "MSG_UNOFFICIAL")]
    return "\n".join(lines).strip()


def welcome(strings: dict[str, dict[str, str]]) -> str:
    return "\n\n".join(
        [
            f"*{strings['APP_NAME']['hi']}*\n{strings['APP_NAME']['en']}",
            both(strings, "WORKER_SUB"),
            f"{both(strings, 'WORKER_LABEL')}\n{strings['PLACEHOLDER']['hi']}",
            both(strings, "PRIVACY"),
        ]
    )


# ---------- Calls out: Pesha and GoWA ----------


def _post_json(url: str, body: dict[str, Any], headers: dict[str, str] | None = None, timeout: float = 20) -> Any:
    data = json.dumps(body, ensure_ascii=False).encode()
    request = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(request, timeout=timeout) as reply:
        return json.loads(reply.read().decode() or "null")


def pesha_search(pesha_url: str, q: str) -> dict[str, Any]:
    return _post_json(f"{pesha_url.rstrip('/')}/api/search", {"q": q, "compare": False})


def gowa_headers() -> dict[str, str]:
    headers: dict[str, str] = {}
    auth = os.environ.get("GOWA_BASIC_AUTH", "")
    if auth:
        headers["Authorization"] = "Basic " + base64.b64encode(auth.encode()).decode()
    device = os.environ.get("GOWA_DEVICE_ID", "")
    if device:
        headers["X-Device-Id"] = device
    return headers


def gowa_send(gowa_url: str, chat_id: str, message: str, reply_to: str = "") -> None:
    body: dict[str, Any] = {"phone": chat_id, "message": message}
    if reply_to:
        body["reply_message_id"] = reply_to
    _post_json(f"{gowa_url.rstrip('/')}/send/message", body, gowa_headers())


# ---------- Server ----------


class Bot:
    def __init__(self) -> None:
        self.strings = load_strings()
        self.jobs = load_jobs()
        self.schemes = load_schemes()
        self.apprenticeships = load_apprenticeships()
        self.pesha_url = os.environ.get("PESHA_URL", "http://localhost:7860")
        self.public_url = os.environ.get("PUBLIC_URL", self.pesha_url)
        self.gowa_url = os.environ.get("GOWA_URL", "http://localhost:3010")
        self.secret = os.environ.get("GOWA_WEBHOOK_SECRET", "")
        self._last: dict[str, float] = {}
        self._lock = threading.Lock()

    def too_soon(self, chat_id: str) -> bool:
        now = time.monotonic()
        with self._lock:
            if now - self._last.get(chat_id, -MIN_SECONDS_BETWEEN) < MIN_SECONDS_BETWEEN:
                return True
            self._last[chat_id] = now
            return False

    def answer(self, text: str) -> str:
        if text.casefold().strip(" !.?") in GREETINGS:
            return welcome(self.strings)
        try:
            return format_reply(self.strings, pesha_search(self.pesha_url, text), self.public_url, self.jobs, self.schemes,
                                self.apprenticeships)
        except urllib.error.HTTPError as error:
            return both(self.strings, "MSG_BUSY" if error.code == 429 else "MSG_SEARCH_FAILED")
        except (urllib.error.URLError, TimeoutError, ValueError):
            return both(self.strings, "MSG_SEARCH_FAILED")

    def handle(self, chat_id: str, message_id: str, text: str) -> None:
        if self.too_soon(chat_id):
            return
        try:
            gowa_send(self.gowa_url, chat_id, self.answer(text), message_id)
            print(f"replied ({len(text)} chars in)", flush=True)  # never log numbers or message text
        except (urllib.error.URLError, TimeoutError, ValueError) as error:
            print(f"send failed: {type(error).__name__}", file=sys.stderr, flush=True)


def make_handler(bot: Bot) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # health check
            self._reply(200, b"ok")

        def do_POST(self) -> None:
            if self.path.rstrip("/") != "/webhook":
                self._reply(404, b"not found")
                return
            body = self.rfile.read(min(int(self.headers.get("Content-Length") or 0), 1_000_000))
            if not signature_ok(bot.secret, body, self.headers.get("X-Hub-Signature-256")):
                self._reply(401, b"bad signature")
                return
            self._reply(200, b"ok")  # answer GoWA at once; search and reply in the background
            try:
                found = incoming_text(json.loads(body or b"{}"))
            except ValueError:
                return
            if found:
                threading.Thread(target=bot.handle, args=found, daemon=True).start()

        def _reply(self, status: int, data: bytes) -> None:
            self.send_response(status)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *_args: Any) -> None:  # no request logs: they would carry phone numbers
            return

    return Handler


def main() -> int:
    bot = Bot()
    port = int(os.environ.get("BOT_PORT", "8765"))
    print(f"whatsapp bot on :{port}/webhook -> Pesha {bot.pesha_url}, GoWA {bot.gowa_url}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", port), make_handler(bot)).serve_forever()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
