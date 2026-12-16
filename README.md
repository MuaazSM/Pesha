# Pesha: NCO occupation finder

पेशा (pesha) means "occupation".

**Example: `ragpicker`** (try it in the Compare view; answered from the stored query vectors)

| | Top families |
|---|---|
| Keyword search (BM25) | *no results* (the word is not in any official title or description) |
| This tool | **9611 Garbage and Recycling Collectors**, 8151, 9321, 8171, 8122 |

The tool marks this answer "may not fit" (its score is below the calibrated threshold), so it asks the user to
read the official description before choosing. One example shows how the tool behaves; the evaluation below is the
evidence.

## 1. What it is

The National Classification of Occupations 2015 (NCO-2015) gives every occupation in India an 8-digit code and a
formal English title. Workers describe their work in their own words and their own language. The person recording it
has to turn that description into one official entry, and keyword lookups only work when the words happen to match.

**Pesha:** a worker's own description of their job, in their own language, returns the right official NCO-2015
occupation with its code and the government's own description.

Pesha uses one AI model, BharatGen's
[Param 2 Embedding](https://huggingface.co/bharatgenai/Param2-Embedding-1.4B), and nothing else. Every title and
description it shows is the official text as published: nothing is generated, summarised, reworded or translated.
It is an unofficial tool, not a government document.

## 2. Try it

- Live demo: not deployed yet; run it locally with `make run` (see [Run it](#6-run-it)).
- Example queries: `press wala`, `खेत में मजदूरी`, `tailor`.
- Recording: not made yet.

Under every result list, one line says where the answer came from: the Param 2 API, a Param 2 vector computed
earlier for that exact text (the cache), or keyword search only with no model used.

## 3. Results

E3 (real people's one-line job descriptions, our lead set) is not yet measured: its labels have not been made, so
there is no E3 number anywhere in this README. E2 is not run: the NCO-2004 index PDF could not be downloaded from the
listed URL. E1 is not run: no Hindi family list was ingested. The only numbers below are from the gate, 30 queries we
wrote ourselves; they are a smoke test, not evidence.

The block between the markers is copied verbatim from [`reports/eval.md`](reports/eval.md) by `make readme`; no number
in it is typed by hand.

<!-- EVAL:START -->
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
<!-- EVAL:END -->

**Method, in plain words.**

1. Every official title, description and family description is turned into a vector by Param 2 once, at build time.
2. A query is turned into a vector the same way (with a fixed instruction), and families are ranked by their closest vector.
3. Separately, plain keyword search (BM25, a counting formula, not a model) ranks the same official text.
4. The two rankings are merged by rank (reciprocal rank fusion, fixed weights), and results are grouped by 4-digit family.
5. Hit@1 and Hit@5 ask whether the correct family is first, or in the top five; intervals are 95% Wilson intervals.

**What "Full" means.** E3 and E2 are run against exactly what is shipped, so "Full" is the product. E1 hides the Hindi
names it is testing, so its "Full" is **not** the shipped product, and BM25 scores zero on it by construction.

The query instruction was chosen on the gate (30 queries we wrote ourselves) after the documents were embedded;
documents are embedded with no instruction, so the choice changes only how queries are embedded. The comparison is in
[`reports/gate.json`](reports/gate.json). Whether fusion beats dense search alone has not yet been checked on E3.

## 4. Every model call

Param 2 Embedding is the only model. Every call goes through the Param 2 event API from `app/embed/api.py`; these are
all the places that use it:

| Call | Where | When | Input | Instruction |
|---|---|---|---|---|
| C1 | `pipeline/embed_docs.py` | build | each view text | none |
| C2 | `app/embed/api.py` from `/api/search` | run, only on a cache miss | the user's query | `Q_INSTR` |
| C3 | `pipeline/embed_queries.py` | build | gate, E1, E2, E3, S1, chips | `Q_INSTR` |
| C3 (gate) | `pipeline/gate.py`, through `embed_queries` | build, once, to choose `Q_INSTR` | the 30 gate queries | both candidate instructions in `config/config.toml` (`q_instr`, `q_instr_alt`) |
| T1 | `scripts/smoke.py` (`make smoke`) | before any build, to check API access | synthetic texts such as `smoke test text batch 3` (no user or official text) | `Q_INSTR` |

No model weights are downloaded or run anywhere, on the server or on a laptop.

**Not used:** any LLM, any other embedding model, any reranker (including the model server's rerank and score
endpoints), language identification, speech, OCR, translation, spell-checking. Script detection is a Unicode-range
rule and keyword ranking is BM25; both are formulas, not models. The web page sets `translate="no"`, a
`notranslate` meta tag and `spellcheck="false"` on the search box so the browser does not bring in its own
translation or spelling models.

**Dependencies.** These are the **direct dependencies**; the full pinned run-time set is in
[`requirements.lock`](requirements.lock), which the Docker image installs from.

| Group | Direct dependencies | Installed on the server |
|---|---|---|
| run time | fastapi 0.168.1, uvicorn 0.58.0, pydantic 2.14.4, numpy 2.5.5, rank-bm25 0.2.2, httpx 0.29.0 | yes |
| extra `build` | beautifulsoup4 4.15.0, pdfplumber 0.11.11 | **no** |
| web build (`web/package.json`) | next 16.5.2, react 19.3.1, react-dom 19.3.1; dev: typescript 5.9.3, @types/react 19.3.4, @types/react-dom 19.3.0, @types/node 26.6.12 | only the built static files (`web/out/`) |
| extra `test` | pytest 9.2.0 | no |

`web/package-lock.json` is committed and the image's first stage builds the site with `npm ci`; Node does not ship in
the final image. There is no UI kit, icon font, analytics or font CDN: fonts are OFL files in `web/public/fonts/`.
`pdfplumber` pulls in `pypdfium2`, a native binary, which is why the build group stays out of the image.

**What the checks show, and what they do not.**

- `make audit` runs `scripts/audit.py`, which fails if any of `openai, anthropic, cohere, sentence_transformers,
  langchain, faiss, chromadb, fasttext, langdetect, lingua, spacy, nltk, sklearn` can be imported in the run-time
  environment or appears in `requirements.lock`; if the model server's rerank or score endpoints, a chat-completions
  path or a text-generation call appear in any tracked file other than the audit itself; and if any file in
  `web/out/` references a host other than its own origin in a `src`, `href` or `url(...)` (links to the README and the repository are the only allowed external `href`s). It checks names and
  strings; it does not prove what code does at run time.
- `tests/test_egress.py` (also run by `make audit`) records every socket connection while search runs against a stub
  embedder and asserts none leaves the machine. **This is a test of the paths it exercises, not a proof**; it does
  not cover the image build. In production the only outbound host is `PARAM2_API_BASE`.
- Every response sends `Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline'; style-src
  'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'`. Next.js's static export needs
  inline bootstrap scripts, so `'unsafe-inline'` is allowed for scripts and styles; every source is still this
  origin only.

## 5. Data

| Source | Location | Used for | Status |
|---|---|---|---|
| NCO-2015 title table | https://dge.gov.in/nat?page=0 to `page=6` | codes, titles, hierarchy (source of truth) | ingested |
| Volume II-A | https://dge.gov.in/sites/default/files/2024-05/National_Classification_of_Occupations_Vol_II-A-2015.pdf | descriptions, Divisions 1 to 5 | ingested |
| Volume II-B | https://dge.gov.in/sites/default/files/2024-05/National_Classification_of_Occupations_Vol_II-B-2015.pdf | descriptions, Divisions 6 to 9 | ingested |
| NCO-2004 alphabetical index | https://dge.gov.in/dge/sites/default/files/2023-07/AlphabeticalIndex.pdf, no longer served; we use the Internet Archive copy of that address captured on 13 December 2024: https://web.archive.org/web/20241213092149/https://dge.gov.in/dge/sites/default/files/2023-07/AlphabeticalIndex.pdf (SHA-256 `563bcd3559d683905589d50f6a66292ecb600a31ba1d4f2cab0e959db2858e92`) | E2 | ingested |
| e-Shram family list | https://register.eshram.gov.in/assets/file/NCO-codes5.pdf | E1 and a Hindi family-name view | not used: the file served on 17 December 2026 has no Hindi text (`pipeline/load_hindi.py` finds 0 Devanagari characters), so E1 and the Hindi view are not built |

**Date ingested:** 17 December 2026 (from `git log` of `data/processed/occupations.jsonl`).

**Counts** (from [`data/processed/coverage.json`](data/processed/coverage.json)): 3,447 rows read from the title
table; 10 duplicate rows dropped; 3,437 occupations in 373 families. 3,431 occupations have an official description
and 370 families have a family description. 825 occupations carry Qualification Pack details. 17 occupation
descriptions and 64 family descriptions were dropped because their code is not in the title table. 0 occupations have
a Hindi name, so the Hindi view is not in the index.

**Snapshot.** We ingested what the title table listed on the date above; any later change to the published table is
not included.

**Credit.** All titles, codes and descriptions are NCO-2015, published by the Directorate General of Employment,
Ministry of Labour and Employment, Government of India. They are shown as published.

**How live queries are answered.** The server first looks for an exact match of the normalised query text in the
cache: vectors that Param 2 computed at build time (C3) for the gate, evaluation and example queries. On a cache miss
it sends the query to the Param 2 event API (C2). No weights run anywhere. A cached answer is labelled on screen
"Answered with a Param 2 vector computed earlier for this exact text."; an API answer is labelled "Answered with Param
2 Embedding, through BharatGen's API."

**If API access ends.** Cached queries still answer in full. Every other query gets keyword results only, with the
notice "Meaning search is unavailable right now. Showing keyword matches only." and the source line "Answered by
keyword search only. No model was used."

**Live timing.** Measured against a local server (host `localhost:7860`), with answers served from the cache. This is
not hosted latency; the median query time on a deployed server is not measured.

<!-- LIVE:START -->
Live check against `localhost:7860`: median 7 ms, p90 7 ms over 6 example queries (total time per request).
<!-- LIVE:END -->

## 6. Run it

Requires Python 3.12 and Node (for the web build).

```sh
make setup        # virtual environment, run-time + build + test dependencies
cp .env.example .env   # then fill in PARAM2_API_BASE, PARAM2_API_KEY, PARAM2_API_MODEL
make web          # build the static site into web/out/
make run          # http://localhost:7860
```

The key is read from the environment only; it is never sent to the browser, logged or committed. Without a key, set
`EMBED_BACKEND=cache`: cached queries answer in full and others get labelled keyword results.

Reproduce the evaluation from committed files, with no key and no model: `make eval`, then `make readme`.
Other commands: `make test`, `make audit`, `make smoke` (checks API access), `make titles`, `make parse`,
`make ingest`, `make evalsets`, `make e3`, `make index` (C1), `make cache` (C3), `make gate`, `make calibrate`,
`make lock`, `make image`, `make check-live`.

## 7. Limits

- **E3 is not measured.** Until it is, there is no evidence of accuracy on real people's descriptions; the gate
  numbers are our own queries.
- **Ten failures:** not run ([`reports/failures.md`](reports/failures.md)); they need E3 or E2.
- **Confidence threshold.** The low-confidence line is calibrated on the gate queries only, because the E2 dev split
  does not exist. The share of E3 in `ok` and accuracy inside `ok` and `low` are not measured.
- **Scripts.** A query in any script other than Latin or Devanagari shows "We have not yet measured accuracy for this
  script." Accuracy on Latin and Devanagari queries from real people is not measured either (that is E3).
- **No Hindi family names** are in the index (see Data).

## 8. What we did not verify

- e-Shram's own search: we have not tested it and make no claim about it. The only comparison here is plain keyword
  search (BM25) over the same official text.
- Languages beyond Hindi and English: not measured.
