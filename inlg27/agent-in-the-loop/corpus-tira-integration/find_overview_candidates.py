"""Search OpenAlex for overview-paper candidates of every TIRA task.

Reads tasks.jsonl, runs the title queries from QUERIES (task_id -> list of queries) and
appends to overview-candidates.jsonl (resumable) (task_id, query, top OpenAlex hits). The candidates are
reviewed manually and the decisions are stored in task-overview-papers.json.
Standard library only.
"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request

OPENALEX_EXHAUSTED = False
QUERIES = {
    "author-diarization": ["Overview of PAN'16 author clustering diarization", "Overview of the Author Identification Task at PAN 2017 author clustering"],
    "author-masking": ["Overview of the Author Obfuscation Task at PAN 2016", "Overview of the Author Obfuscation Task at PAN 2017", "Overview of the Author Obfuscation Task at PAN 2018"],
    "author-profiling": [f"Overview of the Author Profiling Task at PAN {y}" for y in range(2013, 2020)] + ["Overview of the 2nd Author Profiling Task at PAN 2014", "Overview of the 3rd Author Profiling Task at PAN 2015"],
    "authorship-attribution": [f"Overview of the Author Identification Task at PAN {y}" for y in range(2013, 2019)] + ["Overview of the Cross-domain Authorship Attribution Task at PAN 2019"],
    "authorship-verification": ["Overview of the Authorship Verification Task at PAN 2020", "Overview of the Cross-Domain Authorship Verification Task at PAN 2020", "Overview of the Author Identification Task at PAN 2015"],
    "celebrity-profiling": ["Overview of the Celebrity Profiling Task at PAN 2019", "Overview of the Celebrity Profiling Task at PAN 2020"],
    "source-retrieval": [f"Overview of the Plagiarism Detection Source Retrieval Task at PAN {y}" for y in (2012, 2013, 2014, 2015)] + ["Overview of PAN 2015 source retrieval"],
    "style-breach-detection": [f"Overview of the Style Change Detection Task at PAN {y}" for y in (2017, 2018, 2019, 2020)],
    "text-alignment": ["Overview of the 4th International Competition on Plagiarism Detection", "Overview of the 5th International Competition on Plagiarism Detection", "Overview of the Text Alignment Task at PAN 2014", "Overview of the Text Alignment Task at PAN 2015"],
    "clickbait-detection": ["The Clickbait Challenge 2017: Towards a Regression Model for Clickbait Strength"],
    "clickbait-spoiling": ["SemEval-2023 Task 5: Clickbait Spoiling", "Generating Clickbait Spoilers with an Ensemble of Large Language Models"],
    "hyperpartisan-news-detection": ["SemEval-2019 Task 4: Hyperpartisan News Detection"],
    "pan21-authorship-verification": ["Overview of the Authorship Verification Task at PAN 2021"],
    "pan21-profiling-hate-speech-spreaders-on-twitter": ["Profiling Hate Speech Spreaders on Twitter Task at PAN 2021"],
    "pan21-style-change-detection": ["Overview of the Style Change Detection Task at PAN 2021"],
    "pan22-authorship-verification": ["Overview of the Authorship Verification Task at PAN 2022"],
    "pan22-profiling-irony-and-stereotype-spreaders-on-twitter": ["Profiling Irony and Stereotype Spreaders on Twitter (IROSTEREO) at PAN 2022"],
    "pan22-style-change-detection": ["Overview of the Style Change Detection Task at PAN 2022"],
    "pan23-cross-discourse-type-authorship-verification": ["Overview of PAN 2023: Authorship Verification, Multi-author Writing Style Analysis, Profiling Cryptocurrency Influencers, and Trigger Detection"],
    "pan23-multi-author-writing-style-analysis": ["Overview of PAN 2023: Authorship Verification, Multi-author Writing Style Analysis, Profiling Cryptocurrency Influencers, and Trigger Detection"],
    "pan23-profiling-cryptocurrency-influencers-with-few-shot-learning": ["Overview of PAN 2023: Authorship Verification, Multi-author Writing Style Analysis, Profiling Cryptocurrency Influencers, and Trigger Detection"],
    "pan23-trigger-detection": ["Overview of PAN 2023: Authorship Verification, Multi-author Writing Style Analysis, Profiling Cryptocurrency Influencers, and Trigger Detection"],
    "pan23-text-detoxification": ["Overview of the Multilingual Text Detoxification Task at PAN 2024"],
    "pan24-text-detoxification": ["Overview of the Multilingual Text Detoxification Task at PAN 2024"],
    "generative-ai-authorship-verification-panclef-2024": ["Overview of PAN 2024: Multi-Author Writing Style Analysis, Multilingual Text Detoxification, Oppositional Thinking Analysis, and Generative AI Authorship Verification"],
    "multi-author-writing-style-analysis-2024": ["Overview of PAN 2024: Multi-Author Writing Style Analysis, Multilingual Text Detoxification, Oppositional Thinking Analysis, and Generative AI Authorship Verification"],
    "oppositional-thinking-analysis-at-panclef-2024": ["Overview of PAN 2024: Multi-Author Writing Style Analysis, Multilingual Text Detoxification, Oppositional Thinking Analysis, and Generative AI Authorship Verification"],
    "generative-ai-authorship-verification-panclef-2025": ["Overview of PAN 2025: Generative AI Detection, Multilingual Text Detoxification, Multi-Author Writing Style Analysis, and Generative Plagiarism Detection"],
    "multi-author-writing-style-analysis-2025": ["Overview of PAN 2025: Generative AI Detection, Multilingual Text Detoxification, Multi-Author Writing Style Analysis, and Generative Plagiarism Detection"],
    "pan25-generated-plagiarism-detection": ["Overview of PAN 2025: Generative AI Detection, Multilingual Text Detoxification, Multi-Author Writing Style Analysis, and Generative Plagiarism Detection"],
    "generative-ai-authorship-verification-panclef-2026": ["Overview of PAN 2026"],
    "multi-author-writing-style-analysis-2026": ["Overview of PAN 2026"],
    "pan26-generated-plagiarism-detection": ["Overview of PAN 2026"],
    "text-watermarking-panclef-2026": ["Overview of PAN 2026"],
    "touche-task-1": ["Overview of Touché 2020: Argument Retrieval", "Overview of Touché 2021: Argument Retrieval", "Overview of Touché 2022: Argument Retrieval"],
    "touche-task-2": ["Overview of Touché 2022: Argument Retrieval", "Overview of Touché 2021: Argument Retrieval"],
    "touche-task-3": ["Overview of Touché 2022: Image Retrieval for Arguments", "Overview of Touché 2023: Image Retrieval for Arguments"],
    "touche-2023-task-2": ["Overview of Touché 2023: Argument and Causal Retrieval"],
    "touche-2023-task-4": ["Overview of Touché 2023: Argument and Causal Retrieval", "Overview of Touché 2023 multilingual stance classification"],
    "valueeval-at-semeval-2023-human-value-detection": ["SemEval-2023 Task 4: ValueEval: Identification of Human Values behind Arguments"],
    "valueeval-2024-human-value-detection": ["Overview of Touché 2024: Argumentation Systems", "The Touché23-ValueEval Dataset for Identifying Human Values behind Arguments"],
    "ideology-and-power-identification-in-parliamentary-debates-2024": ["Overview of Touché 2024: Argumentation Systems", "Overview of Touché 2024 ideology and power identification"],
    "ideology-and-power-identification-in-parliamentary-debates-2025": ["Overview of Touché 2025: Argumentation Systems"],
    "retrieval-augmented-debating-2025": ["Overview of Touché 2025: Argumentation Systems"],
    "advertisement-in-retrieval-augmented-generation-2025": ["Overview of Touché 2025: Argumentation Systems", "Advertisement in retrieval-augmented generation Touché"],
    "advertisement-in-retrieval-augmented-generation-2026": ["Overview of Touché 2026", "Advertisement detection in retrieval-augmented generation Touché 2026"],
    "causality-extraction-toucheclef26": ["Overview of Touché 2026", "Causality extraction Touché 2026"],
    "fallacy-detection": ["Overview of Touché 2026", "Fallacy detection Touché 2026"],
    "generalizable-argument-mining": ["Overview of Touché 2026", "Generalizability of Argument Identification in Context"],
    "discourse-relation-sense-classification": ["The CoNLL-2016 Shared Task on Multilingual Shallow Discourse Parsing"],
    "shallow-discourse-parsing": ["The CoNLL-2015 Shared Task on Shallow Discourse Parsing", "The CoNLL-2016 Shared Task on Shallow Discourse Parsing"],
    "universal-dependency-learning": ["CoNLL 2018 Shared Task: Multilingual Parsing from Raw Text to Universal Dependencies"],
    "triple-scoring": ["WSDM Cup 2017: Triple Scoring"],
    "vandalism-detection": ["Overview of the Wikidata Vandalism Detection Task at WSDM Cup 2017"],
    "tldr-generation": ["TL;DR: Mining Reddit to Learn Automatic Summarization", "Crowdsourcing abstractive summarization TLDR INLG 2019"],
    "chat-analytics-for-twitch": ["Chat Analytics for Twitch ECML PKDD 2020 discovery challenge"],
    "product-line-sampling": ["Product Sampling for Product Lines: The Scalability Challenge", "SPLC 2019 variability challenge sampling"],
    "archive-query-log": ["The Archive Query Log: Mining Millions of Search Result Pages of Hundreds of Search Engines from 25 Years of Web Archives"],
    "ir-benchmarks": ["The Information Retrieval Experiment Platform"],
    "lsr-benchmark": ["Learned sparse retrieval benchmark efficiency ReNeuIR"],
    "reneuir-2024": ["ReNeuIR: Reaching Efficiency in Neural Information Retrieval", "The Second Workshop on Reaching Efficiency in Neural Information Retrieval"],
    "longeval-2025": ["LongEval at CLEF 2025: Longitudinal Evaluation of IR Systems on Web and Scientific Retrieval", "Overview of the CLEF 2025 LongEval Lab"],
    "longeval-2026": ["LongEval CLEF 2026"],
    "ir-lab-padua-2024": ["Overview of the CLEF 2024 LongEval Lab"],
    "ntcir-tot": ["Overview of the NTCIR-18 Tip-of-the-Tongue Known-Item Retrieval Task", "Overview of the TREC 2023 Tip-of-the-Tongue Track"],
    "retrieval-augmented-generation": ["TREC AutoJudge overview", "Overview of the TREC 2025 AutoJudge track"],
    "trec-auto-judge": ["TREC AutoJudge overview", "Overview of the TREC 2025 AutoJudge track"],
    "scai-eval-2024-data-submission": ["SCAI-QReCC Shared Task on Conversational Question Answering", "SCAI Eval 2024"],
    "scai-eval-2024-metric-submission": ["SCAI Eval 2024"],
    "scai-qrecc": ["SCAI-QReCC Shared Task on Conversational Question Answering", "Open-Domain Question Answering Goes Conversational via Question Rewriting"],
    "sisap-2026": ["SISAP 2025 Indexing Challenge", "SISAP 2026 Indexing Challenge"],
    "rag4reports": ["RAG4Reports shared task"],
    "up2date": ["UP2DATE: Shared Task on Systematic Review Updates"],
    "webpage-classification": ["Webpage classification Open Web Search IRIXYS 2023"],
    "workshop-on-open-web-search": ["The Open Web Index", "Open Web Search workshop WOWS 2024"],
    "wows-2026": ["WOWS 2026 workshop on open web search"],
    "wows-eval": ["WOWS 2025 workshop on open web search"],
    "ir-lab-wise-2025": ["Open Web Search WOWS ECIR 2026 workshop"],
    "uniagent-2026": ["UniAgent 2026 shared task agentic university administration"],
    "inlg27-agent-in-the-loop": ["UniAgent INLG 2027 agent in the loop"],
}


def search_crossref(q, n=5):
    u = "https://api.crossref.org/works?" + urllib.parse.urlencode(
        {"query.bibliographic": q, "rows": n, "select": "DOI,title,issued,is-referenced-by-count,type"}
    )
    for attempt in range(6):
        try:
            items = json.load(urllib.request.urlopen(u, timeout=60))["message"]["items"]
            break
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            time.sleep(10 * (attempt + 1))
    else:
        raise RuntimeError(f"Crossref rate limit: {q}")
    time.sleep(1)
    return [
        {
            "id": "https://doi.org/" + i["DOI"],
            "doi": "https://doi.org/" + i["DOI"],
            "title": (i.get("title") or [None])[0],
            "publication_year": ((i.get("issued") or {}).get("date-parts") or [[None]])[0][0],
            "cited_by_count": i.get("is-referenced-by-count"),
            "type": i.get("type"),
            "backend": "crossref",
        }
        for i in items
    ]


def search(q, n=5):
    global OPENALEX_EXHAUSTED
    u = "https://api.openalex.org/works?" + urllib.parse.urlencode(
        {"search": q, "per-page": n, "select": "id,doi,title,publication_year,cited_by_count,type"}
    )
    if not OPENALEX_EXHAUSTED:
        try:
            return json.load(urllib.request.urlopen(u, timeout=60))["results"]
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            OPENALEX_EXHAUSTED = True
    # OpenAlex budget exhausted (HTTP 429): fall back to Crossref (DOI-keyed, no citing-paper lists)
    return search_crossref(q, n)


def main():
    task_ids = {json.loads(line)["task_id"] for line in open("tasks.jsonl")}
    unknown = set(QUERIES) - task_ids
    assert not unknown, unknown
    try:
        done = {(r["task_id"], r["query"]) for r in map(json.loads, open("overview-candidates.jsonl"))}
    except FileNotFoundError:
        done = set()
    with open("overview-candidates.jsonl", "a") as f:
        for task_id, queries in QUERIES.items():
            for q in queries:
                if (task_id, q) in done:
                    continue
                hits = [
                    {k: h[k] for k in ("id", "doi", "title", "publication_year", "cited_by_count", "type", "backend") if k in h}
                    for h in search(q)
                ]
                f.write(json.dumps({"task_id": task_id, "query": q, "hits": hits}, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
