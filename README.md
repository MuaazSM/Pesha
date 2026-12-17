# Pesha: NCO occupation finder

पेशा (pesha) means "occupation".

**Live demo:** https://pesha-taupe.vercel.app/ (search, worker page with slip and jobs, browse, batch). The problem:
workers describe their work in their own words and language, but registrations need one of 3,437 official NCO-2015
occupations, published in formal English. Keyword lookup works only when the worker's words happen to match that title.

**Headline result (E3):** on 43 descriptions of real people's work in 12 languages, the right occupation family is in
the top five for 83.7% (36/43); keyword search finds 0. Keyword search scores zero here because the official text is
English and the queries are not, so no word can match; on English official titles (E2) the two tie at 77.4%.

> **Note for judges (17 December 2026):** Param 2 API access may end after the contest window. If it does, the example
> searches still answer in full: their Param 2 vectors were computed earlier and are stored in `eval/`.

**Index:** 7,241 official texts embedded with Param 2 (`index/texts.jsonl`): one title text per occupation, one
description text per occupation that has a description, and one text per family, for 3,437 occupations in 373 families.

**Slides:** [`Pesha_deck.pdf`](Pesha_deck.pdf) (also as [`Pesha_deck.pptx`](Pesha_deck.pptx)), eight slides with a user story, by Muaaz & Vaishnavi.

**Where things are (BharatGen's checklist layout → this repo):** `src` → [`app/`](app) (API and search) and
[`web/`](web) (front end) · `evaluation` → [`reports/eval.md`](reports/eval.md),
[`reports/e3_outputs.md`](reports/e3_outputs.md) (every test query and what Pesha and keyword search returned),
[`eval/`](eval) (query sets and labels) and [`evalkit/`](evalkit) (scoring code) · `requirements.txt` → [`requirements.txt`](requirements.txt)
(pins in `requirements.lock`) and [`web/package.json`](web/package.json) · `extra` → [`Pesha_deck.pdf`](Pesha_deck.pdf),
[`reports/screens/`](reports/screens) · [`.env.example`](.env.example) has variable names only; `.env` is in `.gitignore`.

**A worker describes their job in their own words, in any Indian language. Pesha returns the official NCO-2015
occupation, with its code and the government's own description.** One worker at a time, or two hundred from a
spreadsheet. It says when it is not sure.

| Who uses it | What they do with it |
|---|---|
| Registration desks (e-Shram, CSC operators, labour offices) | type what the worker says, copy the official code into the form, print a slip for the worker |
| NGOs, unions, researchers, survey teams | paste a list or open a CSV of descriptions and download codes for every line; lines marked "check" go to a person |
| Workers and job seekers, on their own phone | type their work in their own words on the **Find my code** page or send it to the **WhatsApp** number, pick their occupation, keep the code as a slip, and see real job posts, paid apprenticeships and government schemes for that work, from official portals |

**Any Indian language in.** The official texts are in English. Param 2 Embedding matches meaning across languages,
so a description in Tamil, Bengali or Urdu can still find them, where keyword search cannot match a single word.
On E3, 43 descriptions of real people's work in 12 languages, the right family is first for 39.5% (17/43) and in
the top five for 83.7% (36/43); keyword search finds none of them (below). That is too few lines to give a number for
any one language. The S2 language check further down uses sentences an AI assistant wrote, so it shows behaviour, not
accuracy.

**What is measured, and what is not**

| | Result | Source |
|---|---|---|
| Official NCO-2004 index titles (E2 test, 3,225 titles) | right family first 77.4%, in the top five 92.6% | [`reports/eval.md`](reports/eval.md) |
| Order of occupations inside the right family (E2 dev, 585 titles) | right occupation first 85.1%, in the top three 94.7% | [`reports/q4_occupation_dev.md`](reports/q4_occupation_dev.md) |
| Descriptions of real people's work, 12 languages (E3, 43 lines) | right family first 39.5%, in the top five 83.7%; keyword search 0% | [Results](#3-results) |
| Descriptions an AI assistant wrote in 12 languages (S1, S2) | shown below as behaviour, **not evidence** | [Results](#3-results) |

**Example: `courier ke parcel ghar ghar deliver karta hoon`** ("I deliver courier parcels door to door"; try it in
the Compare view). From [`reports/first_screen.md`](reports/first_screen.md), written by `make readme` from the stored
query vectors:

| | Top 5 families |
|---|---|
| Keyword search (BM25) | 8321 Motorcycle Drivers, 5112, 4321, 3139, 2512: the right family is not among them |
| This tool | **9621 Messengers, Package Deliverers and Luggage Porters** first, then 5243, 8321, 9321, 4412 |

The query is one of the S1 descriptions, which were written and labelled by an AI assistant (see Evaluation); 9621 is
its label there. One example shows how the tool behaves; the evaluation below is the evidence.

## 1. What it is

The National Classification of Occupations 2015 (NCO-2015) gives every occupation in India an 8-digit code and a
formal English title. Workers describe their work in their own words and their own language. The person recording it
has to turn that description into one official entry, and keyword lookups only work when the words happen to match,
and never when the worker speaks another language than the official text.

Pesha uses one AI model, BharatGen's
[Param 2 Embedding](https://huggingface.co/bharatgenai/Param2-Embedding-1.4B), and nothing else. Every title and
description it shows is the official text as published: nothing is generated, summarised, reworded or translated.
It is an unofficial tool, not a government document.

**What it does**

- **Search** (`/search`): one description in, the five closest official families with their occupations, codes,
  official descriptions, a line saying which stored text matched, and a "may not fit" notice when the best match is
  weak. "Compare with keyword search" shows plain keyword search beside it.
- **Many at once** (`/batch`): up to 200 descriptions pasted or read from a CSV file in the browser; the closest family
  for each line with its three most similar occupations to check (similarity order; measured on official index titles only, [`reports/q4_occupation_dev.md`](reports/q4_occupation_dev.md)), the
  family's e-Shram codes, the next two families for lines to check, and a UTF-8 CSV to download. Each line is ranked
  exactly as `/search` would rank it.
- **The code e-Shram accepts**: e-Shram registration offers 382 occupations
  ([`NCO-codes5.pdf`](https://register.eshram.gov.in/assets/file/NCO-codes5.pdf)). Every family card and batch row lists
  all occupations of that family that are on this list, in code order, each with its 8-digit code, NCO title and
  e-Shram's own job-role name, copied as published (180 of 373 families have at least one:
  [`reports/eshram_parse.json`](reports/eshram_parse.json)). The tool does not pick among them, because
  occupation-level accuracy is not measured; the operator picks the one that fits the work.
- **Training and related work**: an occupation's NSQF qualification packs (825 occupations have them,
  [`data/processed/coverage.json`](data/processed/coverage.json)) and the five occupation families closest to it.
- **Browse** (`/browse`): the whole classification, division to occupation, for when the worker's words do not help.
- **Worker slip** (`/slip`): one A5 page with the code, title, official description and the worker's own words.
- **Interface in English and Hindi**; input in any language.

**How it reaches people**

A worker usually needs an occupation code at one moment: when registering for e-Shram, a welfare board or a
scheme, often at a Common Service Centre or a help desk. Pesha meets them there and before it:

- **Find my code** (`/me/`), for the worker alone on a phone: opens in Hindi, one large box, the closest official
  occupations with large codes and e-Shram's role name, and one button, "This is my work: make my slip". If unsure, it
  says so and tells them to show the page at their registration centre.
- **The slip they keep**: "Show this code when you register", printable, and **Send to my phone** opens the phone's
  own share menu (WhatsApp, SMS). The link carries the code only, never the worker's words.
- **On the home screen**: a web app manifest, so a worker or a field volunteer can add Pesha to their phone's home
  screen; it opens straight into Find my code.
- **On WhatsApp** (`scripts/whatsapp_bot.py`, `make whatsapp`): a worker sends a line about their work and gets back
  the closest codes, official titles, e-Shram role names, slip links and job posts. The bot asks the same
  `/api/search`; every word it sends is a fixed interface string, official text, or a job post as published. It runs
  through [GoWA](https://github.com/aldinokemal/go-whatsapp-web-multidevice), an unofficial WhatsApp Web client, on
  a spare number.
- **Jobs for the work**: real job posts from the government's
  [National Career Service portal](https://ncs.gov.in/job-listing), shown under the family on Find my code, the slip,
  search results and in WhatsApp replies, each linking to the post on NCS (see [Data](#5-data)).
- **Paid apprenticeships**: openings from the government's
  [Apprenticeship portal](https://www.apprenticeshipindia.gov.in/apprenticeship/opportunity) for the same family,
  with employer, place and the monthly stipend the portal lists.
- **Schemes that name the work**: PM Vishwakarma, PM SVANidhi, PMMSY and PM-SYM, shown under a family only when the
  scheme's own page names that trade (for example "Tailor (Darzi)" under 7531), with the official link and the
  page's own sentence on who it is for. The tool does not decide eligibility and says so.
- **Help desks, NGOs and survey teams** use Search and Many at once, as above.

## 2. Try it

- Live demo: https://pesha-taupe.vercel.app/ (static site on Vercel; the API runs on Render). Run it locally with `make run` (see [Run it](#6-run-it)).
- Example queries (the page's chips): `truck chalata hoon`, `कचरा उठाने का काम`, `நான் ஆற்றில் மீன் பிடிக்கிறேன்` (Tamil), `আমি দর্জি, জামাকাপড়
  সেলাই করি` (Bengali), `میں لمبے روٹ پر ٹرک چلاتا ہوں` (Urdu).
- Recording: not made yet.

Screenshots of the local build (`make run`), 17 Dec: one search, and the batch page after "Try with example lines".

![Search: a Hinglish description, the closest family, and every e-Shram code in that family](reports/screens/search.png)

![Batch: each line with its closest family, the occupations to check and the family's e-Shram codes](reports/screens/batch.png)

Find my code at phone width (390 px), with the Bengali example "আমি দর্জি, জামাকাপড় সেলাই করি" ("I am a tailor, I sew
clothes"): the closest occupations with large codes, then the scheme that names the trade and the NCS job posts.

<img src="reports/screens/worker-codes.png" alt="Find my code on a phone: three tailoring occupations with large codes" width="300"> <img src="reports/screens/worker-help.png" alt="Under the codes: PM Vishwakarma names Tailor (Darzi), then job posts from the National Career Service" width="300">

Under every result list, one line says where the answer came from: the Param 2 API, a Param 2 vector computed
earlier for that exact text (the cache), or keyword search only with no model used.

## 3. Results

**Every E3 query and what came back:** [`reports/e3_outputs.md`](reports/e3_outputs.md) (and
[`reports/e3_outputs.csv`](reports/e3_outputs.csv)) lists all 43 descriptions with the labelled family, where Pesha
ranked it, Pesha's first answer, and the same for keyword search. It is written by `python -m evalkit.outputs` from the
committed index and stored query vectors, with no model call.

- **E3** (real people's job descriptions, our lead set): run. 43 one-line descriptions of work in 12 languages (Hindi 5, Marathi 5, Tamil 5, Bengali 4, Telugu 4, Hinglish 3, Gujarati 3, Kannada 3, Malayalam 3, Punjabi 3, Odia 3, Urdu 2), written on 17 December 2026 by friends of the team about people they know who do that work, in the way those people would say it. They are not the workers' own messages. Two of us labelled each line with a family, separately and without the tool; we agreed on 39 of 43 and settled the other 4 together; the labels were committed (`eval/e3_*.csv`) before any line was embedded. What we see in the 43 results
  ([`reports/eval.md`](reports/eval.md)):
  - **Right first (17):** 4 of the 5 home cooks (one went to Waiters), all 3 construction labourers, both garage
    mechanics, the tailor, the painter, the truck driver, the cycle rickshaw puller, the tiffin delivery man, the sea
    fisherman, the vegetable grower and one auto driver.
  - **Auto-rickshaw drivers:** we labelled all four 8322 (Car, Taxi and Van Drivers). Three came back first as 8321
    Motorcycle Drivers, and NCO-2015 itself lists "Driver Auto Rickshaw" as 8321.0101, so on these three the tool
    matches the official classification and our labels do not. We report the numbers against our labels as committed
    and have not changed them.
  - **Domestic help:** 0 of 5 first. They go to 5152 Domestic Housekeepers or 5131 Waiters, with 9111 Domestic
    Cleaners and Helpers at rank 3 or 4. Waiters is a wrong answer for house help.
  - **Small shops:** 0 of 7 first, 3 in the top five. The tool prefers 5211 Stall and Market Salespersons (which holds
    "Shop Attendant/Sales Assistant") or 5249 to our label 5223 Shop Sales Assistants; the shop-owner families were
    hard for us to choose between too.
  - **Farmers on their own land** go to 9211 Crop Farm Labourers rather than 6111; the tractor ploughman also goes to
    9211; both milk delivery men miss the top five; one fish seller is placed in Hunters and Trappers.
- **E2** (titles from the NCO-2004 alphabetical index): run. Each index title's NCO-2004 code is looked up in the
  title table's own NCO-2004 column; a title is kept when every matching 2015 occupation is in one family, which
  becomes its gold family. The index is read from the Internet Archive copy listed under [Data](#5-data). These are
  official titles, not workers' words, so they favour keyword search; on them BM25 alone is level with Full at Hit@1 and slightly above it at Hit@5.
- **E1** (Hindi family names): **not run.** The e-Shram file has no Hindi text (see [Data](#5-data)).
- **Gate:** 30 queries we wrote ourselves. They are a smoke test, not evidence.
- **S1:** 61 job descriptions written and labelled by an AI assistant (Claude), not by workers or by us. They are a
  stress test across scripts, **not evidence and not user data**.
- **S2:** the same 8 jobs written in 12 languages (English, Hindi, Bengali, Marathi, Tamil, Telugu, Gujarati, Kannada,
  Malayalam, Punjabi, Odia, Urdu) by an AI assistant, which also chose the gold families. It tests how results hold
  across languages and scripts; 8 queries per language is far too few for per-language accuracy claims, and it is
  **not evidence from workers**.

The block between the markers is copied verbatim from [`reports/eval.md`](reports/eval.md) by `make readme`; no number
in it is typed by hand.

<!-- EVAL:START -->
# Evaluation

Family level. Hit@k: the gold family is among the top k families. Intervals are 95% Wilson intervals. Query vectors are the stored ones in eval/.

## E3: real people's job descriptions

| System | Hit@1 | Hit@5 |
|---|---|---|
| BM25 | 0.0% (0/43; 95% CI 0.0–8.2) | 0.0% (0/43; 95% CI 0.0–8.2) |
| Dense | 37.2% (16/43; 95% CI 24.4–52.1) | 83.7% (36/43; 95% CI 70.0–91.9) |
| Full | 39.5% (17/43; 95% CI 26.4–54.4) | 83.7% (36/43; 95% CI 70.0–91.9) |

Label agreement before discussion: 90.7% (39/43; 95% CI 78.4–96.3)

Confidence threshold T_low = 0.7034.

Share of E3 in `ok`: 90.7% (39/43; 95% CI 78.4–96.3)

| State | n | Full Hit@1 | Full Hit@5 |
|---|---|---|---|
| ok | 39 | 41.0% (16/39; 95% CI 27.1–56.6) | 87.2% (34/39; 95% CI 73.3–94.4) |
| low | 4 | 25.0% (1/4; 95% CI 4.6–69.9) | 50.0% (2/4; 95% CI 15.0–85.0) |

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
[`reports/gate.json`](reports/gate.json). On E3, Full and dense search alone differ by one line at Hit@1 (17 and 16 of
43) and not at Hit@5, which 43 lines cannot tell apart; keyword search alone finds none of the 43, since almost all of
them are in Indian scripts and the official text is English.

**Experiments we tried and did not adopt.** Each rule was written down before the numbers were computed, on dev
splits only (the gate and the E2 dev split), and the shipped settings stayed as they were:
- e-Shram role names added to keyword search: [`reports/q1_dev.md`](reports/q1_dev.md).
- a top-1/top-2 margin for the "may not fit" notice: [`reports/q2_margin_dev.md`](reports/q2_margin_dev.md).
- other BM25 fusion weights (0 to 1); with keyword search switched off, dev Hit@1 is 73.6% against 78.8% as shipped:
  [`reports/q3_fusion_dev.md`](reports/q3_fusion_dev.md).

**Order of occupations inside a family** (dev only, rule written first,
[`reports/q4_occupation_dev.md`](reports/q4_occupation_dev.md)): on the 585 E2 dev titles whose family Full ranks first
and whose NCO-2004 code matches one 2015 occupation, the shipped order puts that occupation first in 85.1% of them and
in the top three in 94.7%; code order does so in 11.6% and 29.1%. These are official index titles, which are close to
the 2015 titles, so the numbers say little about workers' own words. That is why the batch page lists three
occupations to check and the e-Shram codes are listed in code order rather than picked.

## 4. Every model call

Param 2 Embedding is the only model. Every call goes through the Param 2 event API from `app/embed/api.py`; these are
all the places that use it:

| Call | Where | When | Input | Instruction |
|---|---|---|---|---|
| C1 | `pipeline/embed_docs.py` | build | each view text | none |
| C2 | `app/embed/api.py` from `/api/search` and `/api/batch` | run, only on a cache miss | the user's query, or each line of a batch (misses sent in batches of 32) | `Q_INSTR` |
| C3 | `pipeline/embed_queries.py` | build | gate, E1, E2, E3, S1 and S2 (AI-written), the demo queries in `eval/demo.jsonl`: 12 examples plus 288 prepared phrasings of common jobs in English, Hinglish and 11 Indian languages, written by an AI assistant so that they answer instantly and still answer if the API is unavailable; they have no labels and are never evaluated | `Q_INSTR` |
| C3 (gate) | `pipeline/gate.py`, through `embed_queries` | build, once, to choose `Q_INSTR` | the 30 gate queries | both candidate instructions in `config/config.toml` (`q_instr`, `q_instr_alt`) |
| T1 | `scripts/smoke.py` (`make smoke`) | before any build, to check API access | synthetic texts such as `smoke test text batch 3` (no user or official text) | `Q_INSTR` |

No model weights are downloaded or run anywhere, on the server or on a laptop.

**The e-Shram codes make no call.** They are a lookup: every occupation of the family that is on e-Shram's list, in
code order, with code, NCO title and e-Shram's job-role name as published. Nothing is scored or ranked, because
occupation-level accuracy is not measured.

**The WhatsApp bot makes no new call.** It sends the worker's message to the same `/api/search` as the website, so
the only model call is C2 above, on a cache miss. **Job posts make no call.** They are a lookup by family code in a
file built from the NCS portal (`pipeline/build_jobs.py`).

**Related families make no call.** `/api/related/{family}` compares the stored family-view vectors from C1 with each
other (cosine similarity, top 5). It is arithmetic on vectors already in `index/`, not a model call.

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
| NCO-2004 alphabetical index | https://dge.gov.in/dge/sites/default/files/2023-07/AlphabeticalIndex.pdf, no longer served; we use the Internet Archive copy of that address captured on 13 December 2024 (hash also in [`reports/index2004_parse.json`](reports/index2004_parse.json)): https://web.archive.org/web/20241213092149/https://dge.gov.in/dge/sites/default/files/2023-07/AlphabeticalIndex.pdf (SHA-256 `563bcd3559d683905589d50f6a66292ecb600a31ba1d4f2cab0e959db2858e92`) | E2 | ingested |
| e-Shram NCO code list | https://register.eshram.gov.in/assets/file/NCO-codes5.pdf | the e-Shram tag on occupation rows: the job-role name e-Shram uses for that code, shown as published (`pipeline/parse_eshram.py` → `data/processed/eshram.jsonl`) | 382 rows, 379 of their codes are NCO-2015 occupations in our index; the source has no row numbered 380 ([`reports/eshram_parse.json`](reports/eshram_parse.json)). It has no Hindi text ([`reports/hindi_check.json`](reports/hindi_check.json): 0 Devanagari characters), so E1 and the Hindi family-name view are not built. Adding its role names to keyword search was measured on dev splits and not adopted ([`reports/q1_dev.md`](reports/q1_dev.md)) |
| National Career Service job posts | https://ncs.gov.in/job-listing (public search, no login); each post then opened on its own page `https://ncs.gov.in/job-listing/applying?id=<id>` | job posts under a family (`pipeline/build_jobs.py` → `data/processed/jobs_ncs.csv`, `web/public/jobs.json`) | 847 posts found by 70 keyword searches on 17 December 2026; 841 opened and read on their own page (6 could not be read and are left out); 356 kept in 35 families by the title rules, at most 25 a family |
| Apprenticeship portal openings | https://api.apprenticeshipindia.gov.in/opportunities/search, by exact course name; public pages `https://www.apprenticeshipindia.gov.in/apprenticeship/opportunity-view/<id>` | paid apprenticeships under a family (`pipeline/build_apprenticeships.py`; course → family table `data/processed/jobs_apprentice_courses.json`) | 2,258 openings read on 17 December 2026 for 21 families; up to 25 a family shown, newest first |
| Government schemes | official pages of PM Vishwakarma, PM SVANidhi, PMMSY and PM-SYM (URLs, dates and verbatim quotes in [`reports/schemes_sources.md`](reports/schemes_sources.md)) | "schemes that name this kind of work" under a family (`pipeline/build_schemes.py`) | 4 schemes; 28 of 49 named trades mapped to 21 families, 21 skipped as ambiguous (listed in the report); BOCW and PM-JAY pages could not be read and are not included |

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
Live check against `localhost:7860`: median 8 ms, p90 9 ms over 6 example queries (total time per request).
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

- **E3 is small and second-hand.** 43 lines, 2 to 5 per language, written by friends of the team about people they
  know, not sent by workers themselves; the intervals are wide (Hit@1 95% CI 26.4–54.4%). Domestic help and small
  shopkeepers are the weakest groups we saw. The gate numbers come from our own queries. S1 was written and labelled by an AI assistant (Claude); it
  is a stress test, not evidence, and not user data.
- **E2 measures official titles, not workers' words.** The NCO-2004 index is no longer served by dge.gov.in, so we
  use the Internet Archive copy (URL and SHA-256 under [Data](#5-data)). While parsing it ([`reports/index2004_parse.json`](reports/index2004_parse.json)), 372 index entries whose
  title contains a digit were dropped: codes printed with stray spaces were not recognised, so two entries ran
  together (`pipeline/parse_index2004.py`; `make evalsets` prints the count).
- **No Hindi.** The e-Shram file served on 17 December 2026 has no Devanagari text (`pipeline/load_hindi.py`), so E1,
  the Hindi family-name view and the romanised-Hindi channel that depends on those names were not built. No Hindi
  family names are in the index.
- **Confidence threshold.** The low-confidence line is calibrated on the gate queries and the E2 dev split
  ([`config/thresholds.json`](config/thresholds.json)), so it is calibrated on official titles and our own queries,
  not on real people's descriptions. On E3 it marked 39 of 43 as `ok`, and only 41.0% (16/39) of those have the
  right family first (87.2% in the top five), so **on real descriptions the low-confidence line does not catch most
  wrong first answers**. Read the top five, not only the first.
- **Scripts and languages.** Only Latin and Devanagari count as measured scripts, and only by our own gate queries.
  S1 and S2 are AI-written, so they do not count: the API marks a query in any other script as
  unmeasured (the site no longer shows that line). E3 has 2 to 5 lines per language, too few to measure any one language. The
  interface itself is in English and Hindi only.
- **Known misses we have seen** (single examples from trying the tool, not measured): "mobile repair shop" finds
  "Mobile Equipment Maintenance" (mobile machinery) instead of phone repair; "naai ka kaam, baal kaatna" (barber)
  does not find Hairdressers, though it is marked "check". Some misses are confident (shown without the "may not fit"
  notice): "tea stall" puts 8160 Food and Related Products Machine Operators first, "maid" puts 5311 Child Care Workers
  first (9111 Domestic Cleaners and Helpers is second), "kapde press karta hoon" (ironing clothes) puts 7321 Pre-Press
  Technicians first, and "gaadi ka mistri" (car mechanic) puts 8322 Car, Taxi and Van Drivers first. "raj mistri ka
  kaam" (mason) puts 1112 Senior Government Officials first, marked "may not fit". Also confident: "safai karmachari"
  (sanitation worker) puts 5414 Security Guards first, and "सिलाई मशीन पर ब्लाउज़ सिलती हूँ" (sewing blouses on a
  machine) puts 8152 Weaving and Knitting Machine Operators first, with 8153 Sewing Machine Operators second. Marked
  "may not fit": "ami rajmistri, deyal gathi" (Bengali in Latin letters, mason) puts 1112 first, and "jhadu pocha ka
  kaam" (sweeping and mopping) puts 9211 Crop Farm Labourers first; "darzi hoon, kapde silta hoon" (tailor) puts 9121
  Hand Launderers and Pressers first, marked "may not fit". Informal words with two meanings,
  or rare romanised words, are where it fails.
- **Batch.** Up to 200 lines per request, each at most 500 characters (a longer line rejects the whole request,
  naming only line numbers). A batch costs one search per line that is not already in the query cache (at least one),
  charged at once against the same per-address day limit as search, so batch cannot spend more of the shared API
  quota than single searches. If the API fails partway, the remaining lines fall back to keyword search and are
  marked "check". Downloaded cells that begin with `=`, `+`, `-` or `@` get a leading apostrophe so a spreadsheet
  does not run them as formulas.
- **Schemes are named, not judged.** A scheme appears only where its own page names the trade; whether a worker is
  eligible is not checked. BOCW and PM-JAY were not included because their official pages could not be read.
- **Apprenticeships are a snapshot** read on 17 December 2026; a course joins a family only by its exact name.
- **Job posts are a snapshot.** They were read from the NCS portal on 17 December 2026 and are not refreshed; some
  will already be filled. Each links to its own NCS page. A post joins a family only by a fixed rule on its title, so
  a post can sit under a near family (for example a "Fitter" post under 7233), and families without a rule show no
  posts. Posts with a phone number in the title or naming work abroad are left out; the rest are not vetted beyond
  being on the government portal. The screens say "never pay anyone for a job".
- **WhatsApp through GoWA.** GoWA is an unofficial WhatsApp Web client; WhatsApp may block a number that uses it, so
  it runs on a spare number. It runs where `make whatsapp` runs, not on the hosted site, and slip links in replies
  point to `PUBLIC_URL`.
- **Deployment.** Live at https://pesha-taupe.vercel.app/ on free hosting; the first search after idle can take about a minute while the server wakes. The live timing above is from a local server.

**Ten failures.** These are the first ten E3 queries, in id order, where Full's top family is not the gold family.
The first four columns are copied from [`reports/failures.md`](reports/failures.md), which `make eval` regenerates.
The last column is our own reading of the line, the gold family and our top five. It is not a claim about how the
model works inside.

| Id | Query | Gold family | Our top 1 | Our reading: cause |
|---|---|---|---|---|
| e3-001 | सुबह करीब 7 बजे ऑटो लेकर निकल जाता हूँ। दिनभर सवारी मिलती रहती है। कोई स्टेशन जाना चाहता है, कोई ऑफिस। कभी बहुत भीड़ रहती है तो कभी खाली बैठना पड़ता है। | 8322 Car, Taxi and Van Drivers | 8321 Motorcycle Drivers | Auto-rickshaw driver. NCO-2015 lists "Driver Auto Rickshaw" as 8321.0101, so our #1 is the official family; our label 8322 is the one that disagrees with the book. Gold is at rank 2. |
| e3-002 | मैं चार-पाँच घरों में काम करती हूँ। कहीं झाड़ू-पोंछा, कहीं बर्तन और दो घरों में खाना भी बना देती हूँ। दोपहर तक काम निपटाकर घर आ जाती हूँ। | 9111 Domestic Cleaners and Helpers | 5131 Waiters | House help who cleans and also cooks. Our #1 Waiters is wrong for this work; 9111 is at rank 4. |
| e3-004 | सुबह जल्दी डिपो पहुंचना होता है। बस लेकर अपने रूट पर निकलता हूँ। दिन में कई चक्कर होते हैं, ट्रैफिक में कभी-कभी बहुत देर हो जाती है। शाम को गाड़ी वापस जमा करके घर जाता हूँ। | 8331 Bus and Tram Drivers | 8322 Car, Taxi and Van Drivers | City bus driver from a depot. Our #1 is the general driver family; Bus and Tram Drivers is at rank 2. |
| e3-006 | Meri chhoti si kirane ki dukaan hai. Subah samaan set karta hoon, phir customers aane lagte hain. Kabhi bheed itni hoti hai ki chai peene ka bhi time nahi milta. | 5223 Shop Sales Assistants | 5211 Stall and Market Salespersons | Owner of a small kirana shop. Our #1 holds "Shop Attendant/Sales Assistant"; we labelled 5223 Shop Sales Assistants, at rank 3. The shop families overlap. |
| e3-008 | Tempo leke subah nikalta hoon. Dukaan walon ka maal godown se shops tak pahunchana hota hai. Kabhi 2-3 delivery mein din nikal jaata hai, kabhi poora sheher ghoomna padta hai. | 8322 Car, Taxi and Van Drivers | 4321 Stock Clerks | Tempo driver carrying shop goods from a godown. The words about godowns, stock and shops put Stock Clerks first; the only driver family in our top five is 8321 Motorcycle Drivers, at rank 2. |
| e3-010 | मी सकाळी लवकर कामाला जाते. दोन घरची भांडी, तीन घरची साफसफाई असं असतं. सगळं आवरून घरी आले की माझ्या घरची कामं पण असतातच. | 9111 Domestic Cleaners and Helpers | 5152 Domestic Housekeepers | House help: dishes and cleaning. Our #1 Domestic Housekeepers is close; 9111 is at rank 3. |
| e3-012 | पहाटेच दूध वाटायला बाहेर पडतो. सोसायटीतल्या घरांना दूध देतो. काही जण रोज घेतात तर काहींनी महिन्याचे पैसे आधीच दिलेले असतात. माझं काम लवकर संपतं. | 9621 Messengers, Package Deliverers and Luggage Porters | 5212 Street Food Salespersons | Milk delivery to homes. Our top five are food sellers and dairy families; the delivery family is not among them. |
| e3-013 | सकाळी सोसायटीत गाड्या धुवायला जातो. एकेक गाडी पाण्याने धुवून पुसून देतो. काही लोक महिन्याला पैसे देतात, तर काही रोजच्या हिशोबाने देतात. | 9122 Vehicle Cleaners | 8322 Car, Taxi and Van Drivers | Car washer in housing societies. "Car" pulls toward drivers; Vehicle Cleaners is at rank 5. |
| e3-014 | தினமும் காலையிலேயே மார்க்கெட்டுக்குப் போயிடுவேன். காய்கறி வாங்கிட்டு வந்து கடையில் வைப்பேன். நல்லா இருக்கிறதா பார்த்துத்தான் வாங்கணும், இல்லனா வாடிக்கையாளர்கள் திரும்பி வந்துடுவாங்க. | 5223 Shop Sales Assistants | 5211 Stall and Market Salespersons | Vegetable shop owner who buys at the market. Our #1 Stall and Market Salespersons is defensible; our label 5223 is not in the top five. |
| e3-016 | ஆட்டோ ஓட்டுறேன். ஸ்டாண்ட் பக்கத்துல நிப்பேன், சவாரி கிடைச்சா கூட்டிட்டு போவேன். சில நேரம் தொடர்ந்து சவாரி கிடைக்கும், இல்லனா கொஞ்ச நேரம் காத்திருக்க வேண்டியிருக்கும். | 8322 Car, Taxi and Van Drivers | 8321 Motorcycle Drivers | Auto-rickshaw driver, as e3-001: our #1 8321 is the family of the official title "Driver Auto Rickshaw". |

## 8. What we did not verify

- e-Shram's own search: we have not tested it and make no claim about it. The only comparison here is plain keyword
  search (BM25) over the same official text.
- Accuracy per language on real people's descriptions: E3 has 2 to 5 lines per language, so no language has its own
  number. Accuracy on descriptions sent by workers themselves (rather than written by people who know them): not
  measured.

## 9. Credits

- **Model:** BharatGen's Param 2 Embedding, the only AI model in Pesha, used through the event API.
- **Official data:** National Classification of Occupations 2015 and the NCO-2004 alphabetical index, Directorate General
  of Employment, Ministry of Labour and Employment; the e-Shram occupation list. Titles and descriptions are shown as
  published.
- **Jobs, training and schemes:** job posts from the National Career Service portal, apprenticeship openings from
  Apprenticeship India, and the official pages of the schemes listed (see [`reports/schemes_sources.md`](reports/schemes_sources.md)).
- **Archive:** the Internet Archive copy of the NCO-2004 index (see [Data](#5-data)).
- **Fonts:** IBM Plex, under the SIL Open Font License, served from this site.
- **E3 descriptions:** written by friends of the team about people they know; labelled by two of us.
- **Team:** built for the BharatGen Embeddathon 2026 by Muaaz and Vaishnavi (GitHub: MuaazSM, vaishp1005).
