"""Title-table parsing: by cell, empty NCO 2004 stays empty, no column shift."""
from __future__ import annotations

from pipeline.scrape_titles import COLUMNS, parse_rows

HTML = """
<html><body>
<table class="table">
<thead><tr><th>S.No.</th><th>Occupational Title</th><th>NCO 2015</th><th>NCO 2004</th>
<th>Division</th><th>Sub Division</th><th>Group</th><th>Family</th></tr></thead>
<tbody>
<tr><td>1</td><td>Chief Executive</td><td>1111.0100</td><td>1114.10</td><td>Managers</td>
<td>Legislators and Senior Officials</td><td>Legislators</td><td>Legislators</td></tr>
<tr><td>2</td><td>  Hotel
   Manager </td><td>1411.0100</td><td></td><td>Managers</td>
<td>Hospitality Managers</td><td>Hotel Managers</td><td>Hotel Managers</td></tr>
</tbody></table>
</body></html>
"""


def test_parses_all_rows_with_eight_columns():
    rows = parse_rows(HTML)
    assert len(rows) == 2
    assert list(rows[0]) == COLUMNS


def test_empty_nco2004_stays_empty_and_columns_do_not_shift():
    row = parse_rows(HTML)[1]
    assert row["nco2004"] == ""
    assert row["nco2015"] == "1411.0100"
    assert row["division"] == "Managers"
    assert row["sub_division"] == "Hospitality Managers"
    assert row["family"] == "Hotel Managers"


def test_whitespace_is_collapsed_in_titles():
    assert parse_rows(HTML)[1]["title"] == "Hotel Manager"


def test_page_without_table_has_no_rows():
    assert parse_rows("<html><body><p>nothing</p></body></html>") == []


def test_rows_from_several_tables_on_one_page_are_all_read():
    rows = parse_rows(HTML + HTML)
    assert len(rows) == 4
