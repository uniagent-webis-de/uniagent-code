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

## 2026-12-11 — dblp links added to the pipeline
- Requirement: all papers must be connected to dblp. README: new pipeline step 5 (link every paper to dblp; lookup via DOI, title+year, or ir-anthology `pub` URI), new output fields `dblp_url`/`dblp_key`, new completeness check "papers without a dblp link". `OPEN_PROBLEMS.md`: new to-do. Not executed yet (documentation only).
- README output format: added `dblp_match` and `dblp_candidates` (mirroring `ir_anthology_match`/`ir_anthology_candidates`). Documentation only.

## 2026-12-11 — dblp links integrated (first pass)
- `link_ir_anthology.py` now also writes `dblp_key`, `dblp_url`, `dblp_match` (`ir_anthology`/`ambiguous`/`none`), `dblp_candidates`; the anthology `pub` URI is the dblp URI, so the link is derived from the title match. Run in Docker: `docker run --rm -v "$PWD":/w -w /w python:3.12-slim python link_ir_anthology.py`.
- Result: `papers-citing-tira.jsonl` 192 linked / 4 ambiguous / 178 none (of 374); `task-overview-papers.json` 39 linked / 5 ambiguous / 19 none (of 63). Example: `conf/clef/PotthastGPRSS14` -> https://dblp.org/rec/conf/clef/PotthastGPRSS14.
- dblp API (dblp.org, dblp.uni-trier.de, dblp.dagstuhl.de) returns a bot challenge for curl, so no DOI/title lookup against dblp was done; the bot check was not circumvented. Next step: use the dblp XML dump for the remaining papers (see `OPEN_PROBLEMS.md`).

## 2026-12-11 — dblp XML dump matching
- Downloaded https://dblp.org/xml/dblp.xml.gz (1,129,970,075 bytes, md5 `b4850a3f1c04fe77db8dccd491d61b67`, equals `dblp.xml.gz.md5` on the server; retrieved 2026-12-11) and `dblp.dtd` to `/tmp/dblp` (not in the repo, too large).
- New script `link_dblp_dump.py` (stdlib only; run in Docker): `docker run --rm -v "$PWD":/w -v /tmp/dblp:/dblp:ro -w /w python:3.12-slim python link_dblp_dump.py /dblp/dblp.xml.gz` (about 5 min). It streams the dump, keeps only records with a wanted title or DOI (`<ee>` doi.org URLs), and for papers with `dblp_match` `none`/`ambiguous` matches by DOI first, then normalized title with year check (|diff| <= 1). Several matching records: the unique non-`journals/corr` record is preferred, otherwise all stay in `dblp_candidates`. `proceedings` entries are skipped.
- Result, citing papers (374): 192 ir_anthology, 43 dblp_dump_doi, 9 dblp_dump_title, 3 ambiguous, 127 none. Overview papers (63): 39 ir_anthology, 6 dblp_dump_title, 4 ambiguous, 14 none.
- Examples: `touche24` -> `conf/ecir/KieselCHFALEHKLMMMRSSWPS24`, `semeval23-5` -> `conf/semeval/Frobe0GHP23`, `sisap26` -> `conf/sisap/AumullerFMT26`.
- Caveats: title matches not manually verified; remaining open items in `OPEN_PROBLEMS.md`.

## 2026-12-11 — Correction: dump scanner bug (most "no match" were false negatives)
- The first dump run (entries above) reported 127 citing / 14 overview papers without a dblp link. A sample check showed that most were in the dump (e.g. `conf/semeval/IndurthiV23`). Cause: dblp writes `</inproceedings><inproceedings ...>` on one line, and `scan()` in `link_dblp_dump.py` missed the record starting on a closing line (roughly every second record). Fixed (the next record is now also read from the closing line, and closing lines of skipped record types are stripped) and the script was re-run (same command, about 5 min). Numbers in the previous entry are superseded.
- Corrected result, citing papers (374): 192 ir_anthology, 82 dblp_dump_doi, 62 dblp_dump_title, 1 ambiguous, 37 none. Overview papers (63): 39 ir_anthology, 12 dblp_dump_title, 4 ambiguous, 8 none.
- Remaining `none` are mostly real gaps (PAN 2014 CEUR notebooks, a book with chapters, 2026 papers, a thesis, junk OpenAlex records); see `OPEN_PROBLEMS.md`.

## 2026-12-11 — Junk records excluded, prefix matching, manual dblp links
- New `exclude_junk_papers.py` (run in Docker like the other scripts): moved 4 invalid OpenAlex records (title `UNIVERSITY OF OTAGO, NEW ZEALAND.` with year 1876, `Prelim pages`, `References`, one record without title) from `papers-citing-tira.jsonl` to `papers-citing-tira-excluded.jsonl` (with `excluded_reason`). `papers-citing-tira.jsonl` now has 370 records.
- `link_dblp_dump.py`: added a prefix fallback (`dblp_dump_prefix`; one normalized title is a prefix of the other, shorter >= 30 chars, because dblp adds suffixes like "- Extended Abstract" / "Notebook for PAN at CLEF 2014"), `preferred_clef` (overview papers with one CLEF and one other record, e.g. ECIR extended abstract: PAN 2023, PAN 2024) and a `MANUAL` table (verified in the dump): `pan14-ap` -> `conf/clef/PardoRCPTSVD14`, `pan16-lab` -> `conf/clef/RossoPPSTS16`, `pan26-lab` -> `conf/clef/BevendorffFGJMNPPSTWZ26`, `wsdm17` -> `conf/wsdm/HeindorfPBBH17`. Re-run with the same command as before.
- Result, citing papers (370): 192 ir_anthology, 82 dblp_dump_doi, 62 dblp_dump_title, 2 dblp_dump_prefix, 32 none. Overview papers (63): 39 ir_anthology, 12 dblp_dump_title, 1 dblp_dump_prefix, 2 preferred_clef, 4 manual, 4 ambiguous (Touché), 1 none (`uniagent26`).
- The two prefix matches among citing papers are the PAN 2014 CEUR notebooks (`conf/clef/MayorHCMLFR14`, `conf/clef/SatyamADS14`).

## 2026-12-12 — Papers citing the overview papers (README step 3)
- OpenAlex answers again (no API key; shared free budget of about $0.10/day, ~$0.0001 per request).
- New `fetch_overview_citers.py` (stdlib; run in Docker: `docker run --rm -v "$PWD":/w -w /w python:3.12-slim python fetch_overview_citers.py`): resolves the 13 DOI-only ids in `task-overview-papers.json` to OpenAlex ids (DOIs kept in `dois`), then `filter=cites:<id1>|<id2>...` (all duplicate ids per overview paper, `per-page=100`, `page=`) for 62 of 63 overview papers (`sisap26` has no OpenAlex id yet). Raw hits: `overview-citers-raw.jsonl` (overview key x citing work, 5.7 MB). Merge into `papers-citing-tira.jsonl`: `cites_overview` lists the overview keys a paper cites; works that are overview papers themselves or excluded are skipped.
- Result: 2500 new works, 1391 known works got additional `cites_overview` keys; corpus 2870 records, then 1 more junk record (`Electronics`, paratext) excluded -> 2869. 2693 papers have `cites_overview`, 194 of them also cite a TIRA seed.
- Re-ran `link_ir_anthology.py`, `exclude_junk_papers.py`, `link_dblp_dump.py` (this order; the anthology script rewrites all `dblp_*` fields, the dump script restores them in about 5 min). dblp result, citing papers (2869): 674 ir_anthology, 1242 dblp_dump_doi, 289 dblp_dump_title, 37 dblp_dump_prefix, 19 ambiguous, 608 none. Overview papers: unchanged except `touche24`, which is now `ambiguous` (three conf/clef + conf/ecir candidates): its earlier unique match came from the first, buggy dump scan.
- Caveat: these works cite an overview paper, which does not mean they use TIRA or took part in the task; classification and matching are the next steps.
