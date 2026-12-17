"""NCS job posts: the fixed title rules, the filters and the output rows. No network."""
from __future__ import annotations

from pipeline.build_jobs import MAX_PER_FAMILY, build, family_for

TITLES = {code: f"family {code}" for code in ["5131", "8332", "8322", "9621", "7531", "8153", "5120", "9412", "5414", "9112"]}


def post(ncs_id, title, **extra):
    return {"id": str(ncs_id), "title": title, "employer": "E", "location": "L", "experience": "0 - 2 years",
            "seen_on": "2026-12-17", **extra}


def test_rules_read_the_posts_own_title_specific_first():
    assert family_for("Heavy Truck Driver") == "8332"
    assert family_for("Delivery Driver") == "9621"
    assert family_for("Driver for Home") == "8322"
    assert family_for("Sewing Machine Operator") == "8153"
    assert family_for("TAILOR - DESIGNER") == "7531"
    assert family_for("Kitchen Helper") == "9412"
    assert family_for("Commis Chef") == "5120"
    assert family_for("Security Guard") == "5414"
    assert family_for("Housekeeping Staff") == "9112"
    assert family_for("Branch Sales Manager") is None


def test_posts_with_phone_numbers_in_the_title_are_left_out():
    assert family_for("Driver needed call 9876543210") is None


def test_rows_keep_the_post_as_published_and_link_to_ncs():
    rows = build([post(3126748, "Porter Driver"), post(3126748, "Porter Driver")], TITLES)
    assert rows == [{
        "family_code": "8322", "family_title": "family 8322", "ncs_id": "3126748", "title": "Porter Driver",
        "employer": "E", "location": "L", "experience": "0 - 2 years",
        "url": "https://ncs.gov.in/job-listing/applying?id=3126748", "seen_on": "2026-12-17",
    }]


def test_unknown_family_bad_id_and_the_cap():
    assert build([post("abc", "Cook")], TITLES) == []
    assert build([post(1, "Welder")], TITLES) == []  # 7212 is not in this test's family table
    many = build([post(i, "Cook", employer=f"E{i}") for i in range(1, MAX_PER_FAMILY + 10)], TITLES)
    assert len(many) == MAX_PER_FAMILY
    assert [r["ncs_id"] for r in many] == [str(i) for i in range(1, MAX_PER_FAMILY + 1)]  # NCS order kept


def test_posts_for_work_abroad_are_left_out():
    assert family_for("Commis Chef Singapore") is None
    assert family_for("Security Guard Dubai") is None
    assert family_for("Chokidar") == "5414"
    assert family_for("House Keeping Staff") == "9112"


def test_the_same_post_from_one_employer_is_kept_once():
    rows = build([post(3, "Truck Driver"), post(2, "Truck Driver"), post(1, "Truck Driver", employer="Other")], TITLES)
    assert [r["ncs_id"] for r in rows] == ["3", "1"]


def test_food_and_beverage_service_posts_are_waiters():
    assert family_for("FNB Associate / FNB Captains") == "5131"
    assert family_for("F&B Service Associate") == "5131"
