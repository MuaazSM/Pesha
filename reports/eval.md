# Evaluation

Family level. Hit@k: the gold family is among the top k families. Intervals are 95% Wilson intervals. Query vectors are the stored ones in eval/.

## E3: real people's job descriptions

not run: eval/e3.jsonl not present

## E2 test: NCO-2004 index titles

| System | Hit@1 | Hit@5 |
|---|---|---|
| BM25 | 77.4% (2496/3225; 95% CI 75.9–78.8) | 93.0% (2998/3225; 95% CI 92.0–93.8) |
| Dense | 72.5% (2338/3225; 95% CI 70.9–74.0) | 89.3% (2880/3225; 95% CI 88.2–90.3) |
| Full | 77.4% (2496/3225; 95% CI 75.9–78.8) | 92.6% (2985/3225; 95% CI 91.6–93.4) |

## E1: Hindi family names (e-Shram list)

Hindi names are hidden from the index for this set, so Full here is not the shipped product, and BM25 scores zero by construction.

not run: eval/e1.jsonl not present

## Gate (smoke set, written by us, not evidence)

| System | Hit@1 | Hit@5 |
|---|---|---|
| BM25 | 20.0% (6/30; 95% CI 9.5–37.3) | 33.3% (10/30; 95% CI 19.2–51.2) |
| Dense | 53.3% (16/30; 95% CI 36.1–69.8) | 76.7% (23/30; 95% CI 59.1–88.2) |
| Full | 50.0% (15/30; 95% CI 33.1–66.8) | 76.7% (23/30; 95% CI 59.1–88.2) |

## S1: AI-written job descriptions

Written and labelled by an AI assistant (Claude), not by workers or by us; the same assistant chose the gold families, so this is a stress test across scripts, not evidence.

| System | Hit@1 | Hit@5 |
|---|---|---|
| BM25 | 21.3% (13/61; 95% CI 12.9–33.1) | 34.4% (21/61; 95% CI 23.8–46.9) |
| Dense | 70.5% (43/61; 95% CI 58.1–80.5) | 90.2% (55/61; 95% CI 80.2–95.4) |
| Full | 70.5% (43/61; 95% CI 58.1–80.5) | 88.5% (54/61; 95% CI 78.2–94.3) |

## S2: the same jobs in 12 languages (AI-written)

The same 8 jobs described in 12 languages, written and labelled by an AI assistant (Claude), not by workers; it shows how results hold across languages and scripts, not evidence; 8 queries per language.

| System | Hit@1 | Hit@5 |
|---|---|---|
| BM25 | 8.3% (8/96; 95% CI 4.3–15.6) | 8.3% (8/96; 95% CI 4.3–15.6) |
| Dense | 72.9% (70/96; 95% CI 63.3–80.8) | 97.9% (94/96; 95% CI 92.7–99.4) |
| Full | 75.0% (72/96; 95% CI 65.5–82.6) | 97.9% (94/96; 95% CI 92.7–99.4) |

| Language | BM25 Hit@1 | BM25 Hit@5 | Dense Hit@1 | Dense Hit@5 | Full Hit@1 | Full Hit@5 |
|---|---|---|---|---|---|---|
| English | 8/8 | 8/8 | 5/8 | 8/8 | 7/8 | 8/8 |
| Hindi | 0/8 | 0/8 | 7/8 | 8/8 | 7/8 | 8/8 |
| Bengali | 0/8 | 0/8 | 7/8 | 8/8 | 7/8 | 8/8 |
| Marathi | 0/8 | 0/8 | 5/8 | 7/8 | 5/8 | 7/8 |
| Tamil | 0/8 | 0/8 | 5/8 | 8/8 | 5/8 | 8/8 |
| Telugu | 0/8 | 0/8 | 6/8 | 8/8 | 6/8 | 8/8 |
| Gujarati | 0/8 | 0/8 | 5/8 | 8/8 | 5/8 | 8/8 |
| Kannada | 0/8 | 0/8 | 4/8 | 8/8 | 4/8 | 8/8 |
| Malayalam | 0/8 | 0/8 | 6/8 | 7/8 | 6/8 | 7/8 |
| Punjabi | 0/8 | 0/8 | 7/8 | 8/8 | 7/8 | 8/8 |
| Odia | 0/8 | 0/8 | 6/8 | 8/8 | 6/8 | 8/8 |
| Urdu | 0/8 | 0/8 | 7/8 | 8/8 | 7/8 | 8/8 |
