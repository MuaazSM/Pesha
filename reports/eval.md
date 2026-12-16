# Evaluation

Family level. Hit@k: the gold family is among the top k families. Intervals are 95% Wilson intervals. Query vectors are the stored ones in eval/.

## E3: real people's job descriptions

not run: eval/e3.jsonl not present

## E2 test: NCO-2004 index titles

not run: eval/e2.jsonl not present

## E1: Hindi family names (e-Shram list)

Hindi names are hidden from the index for this set, so Full here is not the shipped product, and BM25 scores zero by construction.

not run: eval/e1.jsonl not present

## Gate (smoke set, written by us, not evidence)

| System | Hit@1 | Hit@5 |
|---|---|---|
| BM25 | 20.0% (6/30; 95% CI 9.5–37.3) | 33.3% (10/30; 95% CI 19.2–51.2) |
| Dense | 53.3% (16/30; 95% CI 36.1–69.8) | 76.7% (23/30; 95% CI 59.1–88.2) |
| Full | 50.0% (15/30; 95% CI 33.1–66.8) | 76.7% (23/30; 95% CI 59.1–88.2) |
