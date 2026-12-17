# Q4: order of occupations inside the right family, dev only

## Pre-registered rule (fixed before anything was computed)

Data: E2 rows with `split == "dev"` only; every other row is dropped as `eval/e2.jsonl` is read, before anything
else. Each dev row's NCO-2004 code is recovered exactly as the E2 builder (`pipeline/build_eval.py`) derives it:
walk `data/raw/index2004.csv` in order; keep a line when its code matches `NNNN.NN`, appears in the NCO-2015 title
table's `nco2004` column (`data/processed/occupations.jsonl`, `;`-separated cells), all matching 2015 occupations
are in one family, its title key is non-empty and is not the key of a 2015 title in that family; the first line per
key wins. Lines whose key splits to test are skipped. The recovered dev rows must equal the dev rows of
`eval/e2.jsonl` (same titles, same gold families, same order) or the run stops.

Rows measured: those whose 2004 code appears in the `nco2004` cell of exactly one 2015 occupation (the gold
occupation), and among them only those where the Full system (dense family-max + BM25, weighted RRF, shipped index
and config, stored query vectors, no model call) ranks the gold family first. AI-written sets are not used.

Orders of the gold family's occupations: the shipped order (occupation dense score = maximum over the occupation's
rows, ties by code, as `app/search/service.py`); baseline (a) code order (lowest code first); baseline (b) BM25
document-score order (one BM25 document per occupation, as the service's keyword order; ties by code).
Metrics: occupation Hit@1 and Hit@3 for each order, with 95% Wilson intervals; the share of measured rows
whose gold occupation is the family's catch-all (`is_catchall`).

No decision to change the product is taken here. The within-family order is called 'better than code order' only
if its Hit@1 exceeds code order's by at least 5 points with non-overlapping 95% Wilson intervals; otherwise the
product keeps saying the order is not measured as a pick.

## Results

E2 dev rows: 731. With a 2004 code that maps to exactly one 2015 occupation: 731. Of those, Full ranks the gold family first: 585 (the measured rows).

| Order | Hit@1 | Hit@3 |
|---|---|---|
| Shipped (occupation dense score) | 85.1% (498/585; 95% CI 82.0-87.8%) | 94.7% (554/585; 95% CI 92.6-96.2%) |
| Code order (lowest code first) | 11.6% (68/585; 95% CI 9.3-14.5%) | 29.1% (170/585; 95% CI 25.5-32.9%) |
| BM25 document score | 83.9% (491/585; 95% CI 80.7-86.7%) | 94.4% (552/585; 95% CI 92.2-96.0%) |

Gold occupation is the family's catch-all (`is_catchall`): 6.7% (39/585; 95% CI 4.9-9.0%).

## Pre-registered verdict

Shipped Hit@1 minus code-order Hit@1: +73.5 points.

The within-family order is better than code order under the pre-registered rule.
This report changes no code or config.
