# Open problems

Status as of 2026-12-12. Resolve items, then strike them here and log the resolution in `LOG.md`.

## Blocked: OpenAlex budget exhausted (HTTP 429)
The daily credit budget (1000 credits; a search costs 10, a filter query 1) ran out on 2026-12-11 around 08:50 and resets about 16 h later. Alternatively use an OpenAlex API key.

- [x] Resolve DOI-only ids in `task-overview-papers.json` to OpenAlex ids (done by `fetch_overview_citers.py`; DOIs kept in `dois`).
- [ ] Resolve `sisap26` (no DOI/OpenAlex id yet; PDF: https://downloads.webis.de/publications/papers/aumueller_2026.pdf) by title.
- [x] Fetch citing papers of every overview paper: done 2026-12-12 with `fetch_overview_citers.py` (+2500 new works, 2693 papers have `cites_overview`; raw hits in `overview-citers-raw.jsonl`). Remaining: `sisap26` has no OpenAlex id (skipped). These works are not yet classified (`uses`/`cites`/`mentions`) nor matched to tasks/teams.
- [ ] Add the overview papers themselves to the paper corpus with `type=overview` (they are skipped as citers, and only live in `task-overview-papers.json`).
- [ ] Re-run `find_overview_candidates.py` for the 44 queries that fell back to Crossref and compare (it is resumable: delete those lines from `overview-candidates.jsonl` first).

## Tasks without an overview paper (`not_found`)
Find via ir-anthology, CEUR-WS, venue proceedings, the task `web` URL; user may know links.

- [ ] `lsr-benchmark`
- [ ] `ntcir-tot` (NTCIR-18 Tip-of-the-Tongue overview)
- [ ] `rag4reports`
- [ ] `retrieval-augmented-generation` and `trec-auto-judge` (TREC AutoJudge overview)
- [ ] `scai-eval-2024-data-submission` and `scai-eval-2024-metric-submission`
- [ ] `tldr-generation` (INLG 2019 TL;DR challenge; only the dataset paper, Völske et al. 2017, was found)
- [ ] `universal-dependency-learning` (CoNLL 2018 UD shared task overview)
- [ ] `webpage-classification`
- [ ] `chat-analytics-for-twitch` (ECML/PKDD 2020 discovery challenge)

## Missing years inside multi-year tasks
- [ ] `author-profiling`: PAN 2015 dedicated overview (3rd author profiling task); `pan15-lab` is used as stand-in.
- [ ] `authorship-attribution` / `authorship-verification`: PAN 2014 author-identification overview.
- [ ] `source-retrieval`: PAN 2012, 2014, 2015 overviews.
- [ ] `text-alignment`: PAN 2012, 2014, 2015 overviews.
- [ ] `shallow-discourse-parsing`: CoNLL 2015 overview (only 2016 found).
- [ ] `longeval-2025`: dedicated "Overview of the CLEF 2025 LongEval Lab" not found; the lab description is used.
- [ ] `author-diarization`, `style-breach-detection`: check the PAN years (2016, 2017, 2018) are fully covered.

## `uncertain` matches to verify (confidence field in `task-overview-papers.json`)
- [ ] `pan13-plag` (5th Intl. Competition on Plagiarism Detection) for source-retrieval/text-alignment
- [ ] `pan22-irostereo`
- [ ] `wsdm17` ("WSDM Cup 2017") for triple-scoring and vandalism-detection (are there separate task overviews?)
- [ ] `splc19-sampling` ("Product Sampling for Product Lines")
- [ ] `reneuir24`, `longeval25`, `wows24`, `wows25`, `wows26` (workshop/lab descriptions, not result overviews)
- [ ] `related_only` tasks: `archive-query-log`, `ir-benchmarks` have only resource papers.

## Pending / design decisions
- [ ] `inlg27-agent-in-the-loop`: overview paper does not exist yet; link once written.
- [ ] Tasks with unreliable metadata: TIRA `year` is free text (e.g. 2025 task shows "2020-2022"); `pan23-text-detoxification` is named "TBD TO delete". Decide whether to drop or fix upstream.
- [ ] Course/test/tutorial tasks (21, listed in `no_overview_course_or_test`) are excluded; confirm that is intended.
- [ ] Notebook papers: not yet collected at all (README pipeline step 2 covers overview and notebook papers). Sources: CEUR-WS, ir-anthology, OpenAlex citing lists.
- [ ] Classify papers in `papers-citing-tira.jsonl` as `uses` / `cites` / `mentions`, and estimate precision/recall on a manual sample.
- [ ] Match papers to TIRA teams/software/runs (python client `public_runs`, `all_softwares`; `tira-cli download`); note that `Client.all_tasks()` calls a wrong path (`/tira-backend/api/task-list`, 404) and should use `/api/task-list`.
- [ ] Completeness report per task and year (README "Completeness checks").
- [ ] Export to the corpus format / corpus viewer / ir-anthology; decide who owns the import.
- [ ] Optional manual Google Scholar export as a supplement (no browser tool is available to the agent).
- [~] dblp links (`dblp_key`, `dblp_url`, README pipeline step 5): done for 2242/2869 citing papers (674 ir-anthology, 1242 dump DOI, 289 dump title, 37 dump prefix) and 58/63 overview papers (39 ir-anthology, 11 title, 1 prefix, 2 `preferred_clef`, 4 `manual`; Touché 2021-2025 `ambiguous`). Remaining:
  - [ ] 608 citing papers and 1 overview paper (`uniagent26`, too new) have no dblp record by DOI/title/prefix, plus 19 citing papers `ambiguous`. Largely real gaps (theses, preprints, journals not indexed in dblp, 2026 papers, CEUR notebooks under other titles); an earlier example: the book "Literary Detective Work on the Computer" with 5 chapters, theses, non-IR journal articles, 2025/2026 papers not yet in dblp, 2014 CEUR notebooks under other titles. Decide whether book chapters/theses/off-topic articles stay in the corpus.
  - [ ] 5 overview papers (Touché 2021-2025) stay `ambiguous` (several dblp records with the same title: CLEF LNCS vs CEUR); choose one or link all.
  - [ ] `dblp_dump_title`, `dblp_dump_prefix` and `manual` links are not verified one by one; spot check a sample. Matches to `journals/corr` (arXiv) are used only if no other record has that title.
  - [ ] Re-run `link_dblp_dump.py` (needs the dump, see `LOG.md`) after new papers are added; it is idempotent for already linked papers.
- [~] ir-anthology deep links (`ir_anthology_url`): first pass done by `link_ir_anthology.py` (title match; 192/374 citing papers, 39/63 overview papers linked). Remaining:
  - [ ] 5 overview papers and 4 citing papers are `ambiguous` (several dblp records with the same title, e.g. Touché 2021-2025 in LNCS vs CEUR); candidates are in `ir_anthology_candidates`, pick one (prefer the CLEF LNCS record) or link all.
  - [ ] 19 overview papers and 178 citing papers have no title match: many are not in the anthology (SemEval/ACL, CoNLL, WSDM, SPLC, SCAI, brand-new 2026 papers, CEUR notebook papers). Check whether titles differ (e.g. `Overview of PAN'16`, subtitles) and whether the anthology is missing the entry; report entries to add to the anthology.
  - [ ] Re-run `link_ir_anthology.py` after new papers are added (overview citing papers, notebook papers); it is idempotent.
  - [ ] Matching is by title only (the API has no DOI search); consider DOI matching via dblp `doi` fields from `GET /api/publications/<slug>` for the unmatched ones.
- [ ] Check licence/open-access status of PDFs before using the text for generation.
- [ ] Persist the one-off scripts (the OpenAlex citing-paper export and the `tasks.jsonl` export were inline snippets; only `find_overview_candidates.py` is saved).
