# Log

Chronological log of work in this directory (newest last). Every action that changes data, code, or the README must be logged here (see README).

## 2026-12-11 — README rewrite and first citation export

**README**
- Rewrote `README.md` from a to-do note into a strategy: goal and terms, data sources, pipeline, seed citations, output format, completeness checks, constraints, open questions.

**Google Scholar**
- Not usable by the agent: no browser-control tool is available in the session, and Scholar blocks plain HTTP requests. Decision: use OpenAlex instead; Scholar export stays a manual supplement.

**Seed papers (OpenAlex ids, found via title search)**

| Seed | OpenAlex id |
|---|---|
| TIREx Tracker: The Information Retrieval Experiment Tracker | W4412377041 |
| Resources for Combining Teaching and Research in Information Retrieval Coursework | W4400528436 |
| Continuous Integration for Reproducible Shared Tasks with TIRA.io | W4327498231 |
| First Experiences with TIRA for Reproducible Evaluation in Information Retrieval | W3029644090 |
| TIRA: Configuring, Executing, and Disseminating Information Retrieval Experiments | W2052739481 |
| Recent Trends in Digital Text Forensics and its Evaluation | W66633355 |

**Citation export**
- Queried `https://api.openalex.org/works?filter=cites:<id>` for each seed (`per-page=100`, `page=` pagination; cursor pagination returned HTTP 401), with `select=id,doi,title,publication_year,type,primary_location,open_access`.
- Deduplicated by OpenAlex id; `cites_seeds` lists every seed a paper cites.
- Output: `papers-citing-tira.jsonl` — 374 unique papers, retrieved 2026-12-11.
- Citing papers per seed: CI TIRA.io 265, Digital Text Forensics 67, TIRA Configuring 49, TIREx Tracker 15, First Experiences 8, Resources Teaching 7.
- The script was a one-off inline Python snippet (stdlib only, no venv) and was not saved.

**Caveats / open**
- Only "cites"; not yet classified as uses / cites / mentions.
- Some older papers (CEUR notebook papers) lack year/DOI in OpenAlex.
- You said "two papers" but the README lists six; all six were used. Unresolved which two were meant.
- Next: task-side enumeration from TIRA, classification, matching papers to tasks/runs.

## 2026-12-11 — Decisions and TIRA interface assessment (step 1)

**Decisions (from the user)**
- All six seed papers are the seeds (confirms the earlier export).
- `tira-cli` is the preferred TIRA interface; OpenAlex stays the primary citation source.
- Once the overview papers of all shared tasks are identified, they must be included in the paper corpus (`papers-citing-tira.jsonl` is only citing papers; overview papers are added on top, with `type=overview`).

**Assessment: can `tira-cli` (v from `~/.local/bin/tira-cli`) do everything needed?**
- `tira-cli` subcommands: `download`, `upload`, `evaluate`, `login`, `verify-installation`, `code-submission`, `dataset-submission`, `admin`, `run`.
- It has **no command to list tasks**. `download` needs a known `--dataset`/`--approach`; `admin run-statistics` / `export-submissions` / `export-registrations` need a task id and admin rights.
- The python client behind it (`~/workspace/tira/python-client/tira/rest_api_client.py`) has `Client.all_tasks()`, `all_softwares(task_id)` (public submissions) and `public_runs(...)`. `all_tasks()` calls `/tira-backend/api/task-list`, which returns 404 on www.tira.io; the working endpoint is `/api/task-list` (the client uses it at line 283).
- TIRA stores **no paper/overview links**: task records only have `task_id, task_name, task_description, organizer, organizer_id, web, year, dataset_count, software_count, ...`. Overview papers must come from elsewhere (the `web` URL, ir-anthology, CEUR-WS, OpenAlex).
- Conclusion: `tira-cli` alone is insufficient for step 1; use the public REST API `GET https://www.tira.io/api/task-list` (the same call the python client makes), and the python client / `tira-cli download` for runs later. Papers↔tasks matching and overview-paper discovery are outside TIRA.

**Step 1 execution plan**
1. `curl https://www.tira.io/api/task-list` (guest, no authentication) -> 99 tasks.
2. Keep only non-sensitive metadata fields (drop team allow-lists, command/config fields), add `source` and `retrieved_at`.
3. Write `tasks.jsonl` (one task per line, sorted by `task_id`).
4. Next: identify the overview paper(s) per task (via each task's `web` URL, ir-anthology, CEUR-WS, OpenAlex) and add them to the paper corpus.

**Step 1 result**
- Wrote `tasks.jsonl`: 99 TIRA tasks (retrieved 2026-12-11) with fields `task_id, task_name, task_description, organizer, organizer_id, web, year, featured, is_ir_task, dataset_count, software_count, source, retrieved_at`. 94 of 99 have a `web` URL.
- Organizers: PAN 31, Webis 24, Touché 14, CoNLL 3, ir-lab-sose23 3, SCAI 3, OWS 3, LongEval 2, ReNeuIR 2, trec-auto-judge 2, WSDM Cup 2, others 1 each.
- Method: one-off `curl` + stdlib Python (no venv), not saved as a script.
- Caveat: the `year` field is free text and unreliable (e.g. a 2025 task shows "2020-2022").
- Next: identify overview paper(s) per task and add them (`type=overview`) to the paper corpus.

## 2026-12-11 — README: citing papers of overview papers

- Added to README (pipeline step 3): papers citing the overview papers of all TIRA tasks must be detected as well (OpenAlex `cites:<overview id>`), after the overview papers are identified and included. Not executed yet; depends on the overview-paper identification.

## 2026-12-11 — Overview papers per task (step 2): plan and candidate search

**Method**
1. Reviewed all 99 tasks in `tasks.jsonl`. Many are course/test/tutorial tasks (e.g. `ir-lab-*`, `nlpbuw-*`, `mlbuw-*`, `dscscdcs`, `tira-tutorial*`) with no overview paper; these get `no_overview` with a reason.
2. `find_overview_candidates.py` (stdlib Python, committed for reproducibility): for each task, title queries (task name + year, known overview titles, e.g. "Overview of PAN 2023 ...", "Overview of Touché 2022 ...") are run against OpenAlex `works?search=`; the top 5 hits per query are written to `overview-candidates.jsonl`. Query lists come from my knowledge of the PAN/Touché/CLEF/SemEval/CoNLL series and are only candidates.
3. Candidates are reviewed manually (title/year/venue); the accepted ones are recorded in `task-overview-papers.json` (task_id -> overview papers with OpenAlex id, DOI, status `confirmed`/`uncertain`/`no_overview`). Tasks without a hit stay explicitly marked as missing instead of guessing.
4. Overview papers are then added to the paper corpus (`type=overview`), and their citing papers fetched via OpenAlex `cites:<id>` (README step 3).

**Candidate search results (step 2)**
- `find_overview_candidates.py` ran 135 title queries -> `overview-candidates.jsonl` (top 5 hits each). The first 91 queries used OpenAlex; then the OpenAlex daily credit budget was exhausted (HTTP 429; search costs 10 credits, limit 1000/day, reset ~16 h after 2026-12-11 08:50). The script then falls back to Crossref (`query.bibliographic`) for the remaining 44 queries (hits marked `backend: crossref`, ids are DOIs). Crossref has no citing-paper lists, so it is only a lookup fallback; the script is resumable.
- Manual review -> `task-overview-papers.json`: 62 papers (OpenAlex ids or DOIs; duplicate OpenAlex records of one work are grouped under `ids`) and a mapping of all 99 tasks: 62 `overview`, 12 `not_found`, 2 `related_only`, 1 `pending` (this INLG task), 1 course/test with a note, plus 21 course/test/tutorial tasks listed in `no_overview_course_or_test`. Validated: every task is mapped, all paper keys resolve.
- Open gaps (`not_found`): lsr-benchmark, ntcir-tot, rag4reports, retrieval-augmented-generation/trec-auto-judge, scai-eval-2024 (x2), sisap-2026, tldr-generation, universal-dependency-learning, webpage-classification, chat-analytics-for-twitch; also missing single years inside multi-year PAN tasks (author-profiling 2015, authorship 2014, source-retrieval 2012/14/15, text-alignment 2012/14/15, CoNLL 2015). Several `uncertain` entries (confidence field) need a second look.
- **Blocked:** the overview papers are not yet merged into the paper corpus, and their citing papers not yet fetched: both need OpenAlex credits (`cites:` filter, DOI->id resolution). To do after the budget resets or with an API key: resolve DOI-only ids to OpenAlex ids, fetch `cites:<id1>|<id2>...` for every overview paper, append to `papers-citing-tira.jsonl` with `cites_overview`, and add the overview papers themselves with `type=overview`.

## 2026-12-11 — SISAP 2026 overview added (from user)
- User provided https://downloads.webis.de/publications/papers/aumueller_2026.pdf; first page checked: "Overview of the SISAP 2026 Indexing Challenge: k-NN Graphs, LLM Workloads, and Sparse Embeddings" (Aumüller, Fröbe, Mic, Tellez).
- `task-overview-papers.json`: `sisap-2026` changed from `not_found` to `overview` (paper key `sisap26`, `pdf_url` set, no DOI/OpenAlex id yet). Still to resolve by title in OpenAlex after the budget resets. Open `not_found` tasks: 11.

## 2026-12-11 — Open problems persisted
- Created `OPEN_PROBLEMS.md` with all open items (blocked OpenAlex steps, 11 `not_found` tasks, missing years, uncertain matches, pending decisions, unstarted pipeline steps). README lists it and the new data files.

## 2026-12-11 — ir-anthology deep links
- Added a to-do (`OPEN_PROBLEMS.md`) and an output field `ir_anthology_url` (README, output format): every paper should get, where possible, a deep link to https://ir.webis.de/. Not started.

## 2026-12-11 — ir-anthology deep links: method (before execution)
- `ir-anthology-data` (local clone) is a 2-entry stub, so the live backend is used: `https://backend-ir-anthology.web.webis.de/api` (OpenAPI at `/openapi.json`; discovered from the frontend JS bundle of https://ir.webis.de/). 77,498 publications, 39 venues, 65 years.
- Endpoints used: `GET /api/publications` (all `pub` dblp URIs + `title`, ~78.6k rows) and `GET /api/table/publications?page=&limit=` (adds `Year`, `Venue`).
- Deep-link scheme (read from the frontend chunk): `https://ir.webis.de/anthology/publications/<slug>` where `slug = pub_uri.replace("https://dblp.org/", "").replace("/", "+")`, e.g. `rec+conf+www+ShanCLZXHLD19`. Verified: `GET /api/publications/rec+conf+www+ShanCLZXHLD19` returns the record.
- The API exposes no DOI search, so matching is by normalized title (lowercase, strip accents/punctuation, collapse whitespace) with a year check (|diff| <= 1 when both known). Ambiguous matches are not linked but reported.
- Script: `link_ir_anthology.py` (stdlib only); writes `ir_anthology_url` into `papers-citing-tira.jsonl` and into the overview papers of `task-overview-papers.json`, and prints coverage.

**ir-anthology linking: result**
- `python3 link_ir_anthology.py` (index: 77,401 distinct normalized titles).
- `papers-citing-tira.jsonl` (374): 192 linked, 178 no match, 4 ambiguous. `task-overview-papers.json` (63 papers): 39 linked, 19 no match, 5 ambiguous (Touché 2021–2025: same title for LNCS paper, CEUR notes and, in 2024, an ECIR paper). Ambiguous cases keep all dblp-record links in `ir_anthology_candidates`, `ir_anthology_url` stays empty.
- Spot check: `pan25-lab` link resolves in the backend API to "Overview of PAN 2025: Voight-Kampff Generative AI Detection, ..." (`rec+conf+clef+BevendorffDFGGKMNPPSSSW25`).
- Side effect: `task-overview-papers.json` is now rewritten with 1-space indentation (content unchanged).
- Remaining work tracked in `OPEN_PROBLEMS.md`.
