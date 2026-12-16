"""Q1: the `lexical_eshram` flag appends e-Shram job roles to BM25 documents only (fixtures, no network, no key).

Fixture: 9003.0200 "Harvest Picker" has the e-Shram roles "Fixture Harvest Worker" (S.No 2) and
"Fixture Fruit Picker" (S.No 3); the word "fruit" is in no NCO title, family title or description.
"""
from __future__ import annotations

import dataclasses

import numpy as np
import pytest

from app.search import lexical
from app.search.normalize import tokens
from app.settings import get_settings
from app.state import Index
from evalkit import systems

WORD = "fruit"
CODE = "9003.0200"


def _settings(flag: bool):
    return dataclasses.replace(get_settings(), lexical_eshram=flag)


def test_flag_defaults_to_false_when_absent_from_config():
    assert get_settings().lexical_eshram is False


def test_roles_are_appended_as_published_in_sno_order(fixture_data_root):
    roles = lexical.eshram_roles(fixture_data_root / "data" / "processed" / "eshram.jsonl")
    assert roles[CODE] == ["Fixture Harvest Worker", "Fixture Fruit Picker"]
    occ = {"code": CODE, "title": "Harvest Picker", "family_title": "Fixture Farm Labourers", "description": ""}
    assert lexical.occupation_doc(occ, roles[CODE]) == (
        "Harvest Picker Fixture Farm Labourers Fixture Harvest Worker Fixture Fruit Picker")
    assert lexical.occupation_doc(occ) == "Harvest Picker Fixture Farm Labourers"


def test_missing_eshram_file_leaves_documents_unchanged(tmp_path):
    occs = [{"code": CODE, "title": "Harvest Picker", "family_title": "F", "description": ""}]
    assert lexical.occupation_docs(occs, tmp_path, True) == lexical.occupation_docs(occs, tmp_path, False)


@pytest.mark.parametrize("flag", [False, True])
def test_service_bm25_finds_the_role_word_only_with_the_flag(flag):
    index = Index(_settings(flag))
    doc = index.bm25.doc_scores(tokens(WORD))
    fam = index.bm25.scores(tokens(WORD))
    occ_i = index.occ_index[CODE]
    fam_i = index.family_index["9003"]
    if flag:
        assert doc[occ_i] > 0 and int(np.argmax(doc)) == occ_i
        assert fam[fam_i] > 0 and int(np.argmax(fam)) == fam_i
    else:
        assert not doc.any() and not fam.any()


@pytest.mark.parametrize("flag", [False, True])
def test_eval_bm25_finds_the_role_word_only_with_the_flag(flag):
    index = systems.load_index(_settings(flag))
    fam = index.bm25.scores(tokens(WORD))
    if flag:
        assert index.families[int(np.argmax(fam))] == "9003" and fam.max() > 0
    else:
        assert not fam.any()
