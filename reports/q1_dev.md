# Q1: e-Shram job roles in the keyword (BM25) channel, dev only

Change tested: with `lexical_eshram = true` in `config/config.toml`, every e-Shram job role listed for an occupation
code in `data/processed/eshram.jsonl` (as published, in S.No order) is appended to that occupation's BM25 document.
Family keyword scores are the maximum over the family's occupation documents, so families gain the same text.
The dense views and `index/` are unchanged.

Measured with stored query vectors only (`EMBED_BACKEND=cache`), through `evalkit.systems`. Dev data only: the
gate set (every row is dev) and the E2 dev split. No test-split number was computed for this decision.

| Set | n | System | Hit@1 off | Hit@1 on | Hit@5 off | Hit@5 on |
|---|---|---|---|---|---|---|
| Gate | 30 | BM25 | 6 | 6 | 10 | 10 |
| Gate | 30 | Full | 15 | 15 | 23 | 23 |
| E2 dev | 731 | BM25 | 589 | 587 | 683 | 683 |
| E2 dev | 731 | Full | 585 | 586 | 687 | 686 |

Counts are queries whose gold family is in the top 1 or top 5.

## Decision

Rule (fixed before measuring): turn the flag on only if Full Hit@1 on E2 dev, Full Hit@5 on E2 dev and Full Hit@5
on the gate all hold or rise, and at least one rises.

Full Hit@5 on E2 dev drops from 687 to 686, so the rule is not met. `lexical_eshram` stays `false`. The
shipped search and `reports/eval.*` are unchanged; no rerun of `make eval` or `make calibrate` is needed.
