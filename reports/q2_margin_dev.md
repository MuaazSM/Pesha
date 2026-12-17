# Q2: top-1 vs top-2 dense margin for the ok/low state, dev only

## Pre-registered rule (fixed before anything was computed)

Data: dev only. Every gate row (all are dev) plus the E2 rows with `split == "dev"`; test-split rows are dropped
when the files are read, before the index or any vector is loaded. AI-written sets (S1, S2) are not used.
System: Full (dense + BM25, weighted RRF), shipped index and settings, stored query vectors only (no model call).

Scores per query: `top_dense` = the best family dense score (the score the shipped ok/low state uses);
`margin` = dense family-max score of the fused top-1 family minus that of the fused top-2 family.

Rule for margin m: a query is "ok" iff `top_dense >= T_low` and `margin >= m`; otherwise "low".
The row m = 0 is the shipped rule (no margin condition); it is the baseline for every comparison.
Grid: m in {0, 0.0025, 0.005, 0.0075, 0.01, 0.0125, 0.015, 0.02, 0.025, 0.03, 0.04, 0.05}.

For each m: share of queries marked ok, Hit@1 within ok, Hit@1 within low, and wrong-but-ok (top-1 wrong and ok).

Choice: m* = the largest m in the grid whose share of correct top-1 answers marked ok is at most
5 percentage points below the m = 0 share. Adopt m* only if m* > 0 and wrong-but-ok at m*
is at least 20% below wrong-but-ok at m = 0. Otherwise recommend not adopting.

## Results

Dev queries: 761 (gate 30, E2 dev 731). T_low = 0.7034 (config/thresholds.json, unchanged). Full system, stored query vectors.

| m | ok | ok share | Hit@1 within ok | Hit@1 within low | correct marked ok | wrong-but-ok |
|---|---|---|---|---|---|---|
| 0 | 704 / 761 | 92.5% | 81.2% | 49.1% | 572 (95.3%) | 132 |
| 0.0025 | 657 / 761 | 86.3% | 82.8% | 53.8% | 544 (90.7%) | 113 |
| 0.005 | 647 / 761 | 85.0% | 83.2% | 54.4% | 538 (89.7%) | 109 |
| 0.0075 | 638 / 761 | 83.8% | 83.2% | 56.1% | 531 (88.5%) | 107 |
| 0.01 | 623 / 761 | 81.9% | 84.6% | 52.9% | 527 (87.8%) | 96 |
| 0.0125 | 609 / 761 | 80.0% | 85.2% | 53.3% | 519 (86.5%) | 90 |
| 0.015 | 598 / 761 | 78.6% | 85.6% | 54.0% | 512 (85.3%) | 86 |
| 0.02 | 562 / 761 | 73.9% | 87.4% | 54.8% | 491 (81.8%) | 71 |
| 0.025 | 539 / 761 | 70.8% | 87.8% | 57.2% | 473 (78.8%) | 66 |
| 0.03 | 502 / 761 | 66.0% | 88.6% | 59.8% | 445 (74.2%) | 57 |
| 0.04 | 445 / 761 | 58.5% | 92.4% | 59.8% | 411 (68.5%) | 34 |
| 0.05 | 395 / 761 | 51.9% | 93.7% | 62.8% | 370 (61.7%) | 25 |

## Decision

m* = 0.0025. Wrong-but-ok 132 at m = 0, 113 at m* (fall 14.4%; required 20%). Ok share 92.5% at m = 0, 86.3% at m*.

Do not adopt: no margin meets the pre-registered rule. This report changes no code, config or threshold; adopting would be a separate task.
