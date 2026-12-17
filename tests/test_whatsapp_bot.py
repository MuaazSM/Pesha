"""WhatsApp bot: message filtering, webhook signatures and the reply text. No network."""
from __future__ import annotations

import hashlib
import hmac
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("whatsapp_bot", ROOT / "scripts" / "whatsapp_bot.py")
bot = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bot)

STRINGS = bot.load_strings()


def message(body="darzi hoon", chat="919800000000@s.whatsapp.net", from_me=False):
    return {"event": "message", "payload": {"id": "M1", "chat_id": chat, "body": body, "is_from_me": from_me}}


def family(code, title, hits):
    return {"family_code": code, "family_title": title, "occupations": hits}


def hit(code, title, role=None):
    return {"code": code, "title": title, "eshram": {"job_role": role, "sector": "x"} if role else None}


def test_reads_the_fixed_strings_from_the_website():
    for key in ["APP_NAME", "WORKER_RESULT_HEAD", "MSG_UNOFFICIAL", "PRIVACY", "MSG_LOW", "TAG_ESHRAM"]:
        assert STRINGS[key]["en"] and STRINGS[key]["hi"]


def test_only_private_text_from_others_is_answered():
    assert bot.incoming_text(message()) == ("919800000000@s.whatsapp.net", "M1", "darzi hoon")
    assert bot.incoming_text(message(from_me=True)) is None
    assert bot.incoming_text(message(chat="1203630@g.us")) is None
    assert bot.incoming_text(message(body="   ")) is None
    assert bot.incoming_text({"event": "message.ack", "payload": {}}) is None


def test_long_messages_are_cut_to_the_search_limit():
    assert len(bot.incoming_text(message(body="a" * 900))[2]) == bot.MAX_CHARS


def test_signature():
    body = b'{"event":"message"}'
    good = "sha256=" + hmac.new(b"s3", body, hashlib.sha256).hexdigest()
    assert bot.signature_ok("s3", body, good)
    assert not bot.signature_ok("s3", body, "sha256=00")
    assert not bot.signature_ok("s3", body, None)
    assert bot.signature_ok("", body, None)  # no secret configured


def test_reply_holds_codes_titles_roles_and_slip_links_only():
    response = {
        "state": "ok", "notice": None, "banners": ["MSG_UNMEASURED"],
        "results": [
            family("7531", "Tailors, Dressmakers, Furriers and Hatters",
                   [hit("7531.0100", "Tailor, General", "Tailor - General"), hit("7531.0200", "Shirt Maker")]),
            family("7533", "Sewing, Embroidery and Related Workers", [hit("7533.0100", "Sewer, Hand")]),
        ],
    }
    text = bot.format_reply(STRINGS, response, "https://pesha.example")
    assert "*7531.0100*  Tailor, General" in text
    assert "Tailor - General" in text
    assert "https://pesha.example/slip/?code=7531.0100" in text
    assert "7533.0100" in text
    assert STRINGS["MSG_UNMEASURED"]["en"] not in text  # reported by the API, not shown to workers
    assert STRINGS["MSG_UNOFFICIAL"]["hi"] in text
    assert "darzi" not in text  # the worker's words are never echoed into links


def test_low_confidence_and_empty_states():
    low = {"state": "low", "notice": "MSG_LOW", "banners": [], "results": [family("9111", "x", [hit("9111.0100", "y")])]}
    assert STRINGS["MSG_LOW"]["en"] in bot.format_reply(STRINGS, low, "http://h")
    assert bot.format_reply(STRINGS, {"state": "empty", "results": []}, "http://h") == bot.both(STRINGS, "MSG_EMPTY")
    assert bot.format_reply(STRINGS, {"state": "ok", "results": []}, "http://h") == bot.both(STRINGS, "WORKER_NONE")


def test_greeting_gets_the_welcome_without_a_search(monkeypatch):
    called = []
    monkeypatch.setattr(bot, "pesha_search", lambda *a: called.append(a))
    assert STRINGS["WORKER_LABEL"]["hi"] in bot.Bot().answer("Namaste!")
    assert called == []


def test_failed_search_says_so(monkeypatch):
    def boom(*_a):
        raise bot.urllib.error.URLError("down")

    monkeypatch.setattr(bot, "pesha_search", boom)
    assert bot.Bot().answer("darzi") == bot.both(STRINGS, "MSG_SEARCH_FAILED")


def test_jobs_for_the_first_family_are_listed_with_their_ncs_links():
    response = {"state": "ok", "notice": None, "banners": [],
                "results": [family("7531", "Tailors", [hit("7531.0100", "Tailor, General")])]}
    jobs = {"7531": [{"title": "TAILOR - DESIGNER", "employer": "DHARMIK VASTAR BHANDAR", "location": "panipat",
                      "url": "https://ncs.gov.in/job-listing/applying?id=3109344", "seen_on": "2026-12-17"}]}
    text = bot.format_reply(STRINGS, response, "http://h", jobs)
    assert "TAILOR - DESIGNER (DHARMIK VASTAR BHANDAR, panipat) https://ncs.gov.in/job-listing/applying?id=3109344" in text
    assert STRINGS["JOBS_NOTE"]["hi"] in text
    assert STRINGS["JOBS_HEAD"]["en"] not in bot.format_reply(STRINGS, response, "http://h", {})


def test_schemes_that_name_the_work_are_listed():
    response = {"state": "ok", "notice": None, "banners": [],
                "results": [family("7531", "Tailors", [hit("7531.0100", "Tailor, General")])]}
    schemes = {"schemes": {"pmv": {"name": "PM Vishwakarma", "url": "https://pmvishwakarma.gov.in/", "for_whom": ""}},
               "families": {"7531": [{"scheme": "pmv", "trade": "Tailor (Darzi)"}]}}
    text = bot.format_reply(STRINGS, response, "http://h", {}, schemes)
    assert "PM Vishwakarma (Tailor (Darzi)) https://pmvishwakarma.gov.in/" in text


def test_one_paid_apprenticeship_is_listed():
    response = {"state": "ok", "notice": None, "banners": [],
                "results": [family("7212", "Welders", [hit("7212.0100", "Welder")])]}
    openings = {"7212": [{"title": "Welder (Gas and Electric)", "employer": "AT India", "location": "Bidadi, Karnataka",
                          "stipend": "6800-20000", "url": "https://www.apprenticeshipindia.gov.in/apprenticeship/opportunity-view/x"}]}
    text = bot.format_reply(STRINGS, response, "http://h", {}, {}, openings)
    assert "Welder (Gas and Electric) (AT India, Bidadi, Karnataka) Stipend a month, ₹6800-20000" in text
