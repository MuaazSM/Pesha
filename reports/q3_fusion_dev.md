# Q3: weighted-RRF fusion weights, dev only

## Pre-registered rule (fixed before anything was computed)

Data: dev only. Every gate row (all are dev) plus the E2 rows with `split == "dev"`; test-split rows are dropped
when the files are read, before the index or any vector is loaded. AI-written sets (S1, S2) are not used.
System: Full (dense family-max + BM25, weighted RRF via `app.search.fuse.fuse`), shipped index, shipped BM25
documents and parameters, top_n from config, stored query vectors only (no model call).

Grid: w_bm25 in {0, 0.25, 0.5, 0.75, 1}, w_dense = 1, rrf_k in
{60}. The shipped cell is w_bm25 = 0.5, rrf_k = 60;
it is the baseline for every comparison.

Metrics per cell (family level): Hit@1, Hit@5 and MRR@5, on E2 dev and on the gate separately, and on the combined
dev set (gate + E2 dev).

Adopt a new w_bm25 only if, against the shipped 0.5, all three hold: combined-dev Hit@1 rises by at least
1.5 percentage points; combined-dev Hit@5 falls by no more than 0.5 points; gate
Hit@1 does not fall. If several cells qualify, take the one with the highest combined-dev Hit@1; an exact tie there
keeps 0.5 if 0.5 is among them, else the cell nearest 0.5 (then the smaller weight). If none qualifies, keep 0.5.
The report states the decision only; config is not changed here.

## Results

Dev queries: 761 (gate 30, E2 dev 731). Full system, stored query vectors. Hit counts in brackets.

| rrf_k | w_bm25 | dev Hit@1 | dev Hit@5 | dev MRR@5 | E2 dev Hit@1 | E2 dev Hit@5 | E2 dev MRR@5 | gate Hit@1 | gate Hit@5 | gate MRR@5 |
|---|---|---|---|---|---|---|---|---|---|---|
| 60 | 0 | 73.6% (560) | 91.2% (694) | 0.8073 | 74.4% (544) | 91.8% (671) | 0.8152 | 53.3% (16) | 76.7% (23) | 0.6150 |
| 60 | 0.25 | 77.8% (592) | 92.4% (703) | 0.8396 | 78.9% (577) | 93.0% (680) | 0.8495 | 50.0% (15) | 76.7% (23) | 0.5983 |
| 60 | 0.5 (shipped) | 78.8% (600) | 93.3% (710) | 0.8499 | 80.0% (585) | 94.0% (687) | 0.8604 | 50.0% (15) | 76.7% (23) | 0.5956 |
| 60 | 0.75 | 79.5% (605) | 93.7% (713) | 0.8540 | 80.7% (590) | 94.4% (690) | 0.8646 | 50.0% (15) | 76.7% (23) | 0.5956 |
| 60 | 1 | 79.1% (602) | 94.0% (715) | 0.8553 | 80.3% (587) | 94.7% (692) | 0.8660 | 50.0% (15) | 76.7% (23) | 0.5939 |

## Decision

Cells meeting all three conditions: none.

Keep w_bm25 = 0.5: no cell meets the pre-registered rule. This report changes no code or config; adopting would be a separate task.
