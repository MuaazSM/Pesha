# Evaluation

Family level. Hit@k: the gold family is among the top k families. Intervals are 95% Wilson intervals. Query vectors are the stored ones in eval/.

## E3: real people's job descriptions

not run: eval/e3.jsonl not present

## E2 test: NCO-2004 index titles

| System | Hit@1 | Hit@5 |
|---|---|---|
| BM25 | 53.1% (2023/3811; 95% CI 51.5–54.7) | 89.6% (3414/3811; 95% CI 88.6–90.5) |
| Dense | 38.3% (1460/3811; 95% CI 36.8–39.9) | 67.4% (2570/3811; 95% CI 65.9–68.9) |
| Full | 44.3% (1689/3811; 95% CI 42.8–45.9) | 77.9% (2968/3811; 95% CI 76.5–79.2) |

## E1: Hindi family names (e-Shram list)

Hindi names are hidden from the index for this set, so Full here is not the shipped product, and BM25 scores zero by construction.

not run: eval/e1.jsonl not present

## Gate (smoke set, written by us, not evidence)

| System | Hit@1 | Hit@5 |
|---|---|---|
| BM25 | 20.0% (6/30; 95% CI 9.5–37.3) | 33.3% (10/30; 95% CI 19.2–51.2) |
| Dense | 53.3% (16/30; 95% CI 36.1–69.8) | 76.7% (23/30; 95% CI 59.1–88.2) |
| Full | 50.0% (15/30; 95% CI 33.1–66.8) | 76.7% (23/30; 95% CI 59.1–88.2) |
