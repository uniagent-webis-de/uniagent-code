# TIRA Corpus Integration

This is an Agent instruction. It is intended to be executed by an Agent.

## Goal

Make sure the INLG corpora are complete and connected to TIRA and the ir-anthology.

Deliverable: for every TIRA task, a linked record

`task -> overview paper -> participant notebook papers -> TIRA team/software/runs -> code -> ir-anthology entry`

Linked runs, code, and papers are the input for the text-generation tasks at INLG.

Terms:
- **Overview paper**: describes a shared task and its results (e.g., CLEF lab/task overviews).
- **Notebook paper**: a participant's system description for a shared task.
- **Complete**: every TIRA task has its overview paper(s) and as many notebook papers as exist, and every link is either resolved or explicitly marked as missing.

## Data sources

| Source | Use | Notes |
|---|---|---|
| TIRA (`~/workspace/tira`, https://www.tira.io/tasks) | Source of truth for tasks, datasets, teams, software, runs | Prefer the API, `tira-cli`, or an export from the TIRA repo over scraping the HTML. Record which one is used and the retrieval date. |
| ir-anthology | Bibliographic records, overview and notebook papers | Target of the integration. |
| CEUR-WS / venue proceedings | Notebook papers (CLEF, etc.) | |
| OpenAlex / Semantic Scholar / Crossref | Citation lists (papers citing TIRA) | Preferred over Google Scholar: reproducible, API-based, no CAPTCHAs. |
| Google Scholar (Firefox, manual) | Supplement only | Scraping is fragile and against its terms. Keep the raw export and query date. |
| Corpus viewer (VPN only): https://inlg-corpus-viewer.srv.webis.de/viewer/ | Inspect the current corpora | Requires VPN access. |

## Pipeline

1. **Enumerate TIRA tasks** with metadata (task id, name, organizer, years, datasets, linked papers). Output: `tasks.jsonl`.
2. **Find papers from the task side**: for each task, locate overview and notebook papers via ir-anthology, CEUR-WS and venue proceedings.
3. **Find papers from the citation side**: collect papers citing TIRA (see seed list below). Papers that run on TIRA may cite it, but citing is not running, so classify each paper as `uses`, `cites`, or `mentions`. Also full-text search for "tira.io" and "TIRA".
   **The same applies to the overview papers**: once the overview paper(s) of every TIRA task are identified and included in the corpus, also collect all papers that cite them (OpenAlex `cites:<overview id>`), since those are likely participant/notebook or follow-up papers. Record in `cites_seeds` (TIRA seeds) and `cites_overview` (keys from `task-overview-papers.json`) which paper each one cites. Implemented by `fetch_overview_citers.py` (raw hits in `overview-citers-raw.jsonl`); afterwards re-run `link_ir_anthology.py`, `exclude_junk_papers.py` and `link_dblp_dump.py` in this order.
4. **Match** papers to tasks, teams, software and runs (keys: task id, year, team name, CEUR volume). Keep ambiguous or missing matches explicit instead of guessing.
5. **Link every paper to dblp**: each paper must get a `dblp_url` (dblp record page, e.g. `https://dblp.org/rec/conf/clef/...`) and `dblp_key`. Lookup order: DOI via the dblp API (`https://dblp.org/search/publ/api?q=<doi>&format=json`), then title+year search, then the ir-anthology record (its `pub` URI is the dblp URI, see `link_ir_anthology.py`). Implemented by `link_ir_anthology.py` (anthology matches) followed by `link_dblp_dump.py` (offline match against the dblp XML dump, because the dblp web API blocks scripted clients). Keep ambiguous or missing matches explicit (`dblp_candidates`, empty `dblp_url`) and report papers without a dblp record; do not guess.
6. **Check completeness** (see below).
7. **Export** to the corpus format and make the result visible in the corpus viewer / ir-anthology.

## Seed citations (all versions of TIRA)

Use these (including older titles and the old tira.uni-weimar.de naming) as the starting point; verify that the list is complete (e.g., the PAN/TIRA overview papers):

- TIREx Tracker: The Information Retrieval Experiment Tracker
- Resources for Combining Teaching and Research in Information Retrieval Coursework
- Continuous Integration for Reproducible Shared Tasks with TIRA.io
- First Experiences with TIRA for Reproducible Evaluation in Information Retrieval
- TIRA: Configuring, Executing, and Disseminating Information Retrieval Experiments
- Recent Trends in Digital Text Forensics and its Evaluation

Store DOIs / OpenAlex ids for each seed, and key all papers by DOI or API id.

## Output format

JSON Lines (one object per line, no pretty-printing), one record per paper:

`paper_id`, `doi`, `title`, `type` (overview / notebook / other), `relation_to_tira` (uses / cites / mentions), `tira_task`, `team`, `run_ids`, `code_url`, `pdf_url`, `ir_anthology_url` (deep link to https://ir.webis.de/, if available), `dblp_url`, `dblp_key` (every paper should have one), `dblp_match` (`ir_anthology` / `dblp_dump_doi` / `dblp_dump_title` / `dblp_dump_prefix` / `preferred_clef` / `manual` / `ambiguous` / `none`), `dblp_candidates` (all candidate records if ambiguous; then `dblp_url` stays empty), `open_access`, `source`, `retrieved_at`.

## Completeness checks

Report per task and year:
- papers without a dblp link,
- tasks without an overview paper,
- papers without a task,
- notebook papers without a matching team/run,
- runs/software without a paper or code,
- precision/recall estimate of the `uses` classification on a manual sample.

## Logging (mandatory)

All work in this directory, by humans and agents, **must always be documented in [`LOG.md`](LOG.md)**: what was done, with which queries/commands/sources, outputs produced (files, counts, retrieval dates), decisions, caveats, and next steps. Append a dated entry for every change to data, code, or this README. Work is not finished until it is logged.

Current data files:
- `papers-citing-tira.jsonl` — papers citing the seed papers (OpenAlex, 2026-12-11).
- `OPEN_PROBLEMS.md` — list of open problems and to-dos; keep it up to date.
- `task-overview-papers.json` — task -> overview paper mapping (manually reviewed), `overview-candidates.jsonl` + `find_overview_candidates.py` — candidate search.
- `link_ir_anthology.py` — adds `ir_anthology_url` / `ir_anthology_candidates` (deep links to https://ir.webis.de/anthology/publications/<slug>) by title matching against the IR Anthology backend.
- `tasks.jsonl` — all 99 public TIRA tasks (`GET https://www.tira.io/api/task-list`, 2026-12-11).

Note on `tira-cli`: it cannot list tasks and TIRA stores no paper links. Tasks come from the public REST API (what the python client uses); runs and software come from the python client / `tira-cli download`. Overview papers must be found outside TIRA (task `web` URL, ir-anthology, CEUR-WS, OpenAlex), and **once identified, the overview papers of all tasks must be included in the paper corpus** (`type=overview`).

## Constraints

- Check licence/open-access status of each PDF before using its text for generation.
- Run all tooling in Docker / a dev container (reuse existing ones), not in a local venv.
- Keep raw exports and API responses, so the run is reproducible. Mark manual steps (e.g., the Google Scholar export) explicitly.

## Open questions

- Which TIRA interface to use (API, `tira-cli`, DB export)?
- OpenAlex or Semantic Scholar as the primary citation source?
- Who owns the ir-anthology and corpus-viewer import?
