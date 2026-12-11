"""Fetch the papers citing the overview papers of all TIRA tasks (README pipeline step 3).

1. Resolves DOI-only ids in task-overview-papers.json to OpenAlex ids (`filter=doi:`) and stores
   them in `ids` (the DOI stays in `dois`).
2. For every overview paper: `filter=cites:<id1>|<id2>|...` (all duplicate OpenAlex ids of the paper).
   Raw hits go to overview-citers-raw.jsonl (one line per overview paper key x citing work).
3. Merges into papers-citing-tira.jsonl: new works are appended, known works get the overview key in
   `cites_overview`. Works that are themselves overview papers are skipped.

Standard library only. Optional env var OPENALEX_API_KEY. Stops on HTTP 429 (budget exhausted).
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.openalex.org/works"
SELECT = "id,doi,title,publication_year,type,primary_location,open_access"
TODAY = time.strftime("%Y-%m-%d")


def get(params):
    params = dict(params, select=SELECT)
    if os.environ.get("OPENALEX_API_KEY"):
        params["api_key"] = os.environ["OPENALEX_API_KEY"]
    url = API + "?" + urllib.parse.urlencode(params, safe=":|,")
    for attempt in range(4):
        try:
            return json.load(urllib.request.urlopen(url, timeout=120))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                sys.exit("OpenAlex budget exhausted (HTTP 429); resume later or set OPENALEX_API_KEY")
            if e.code >= 500 and attempt < 3:
                time.sleep(5 * (attempt + 1))
                continue
            raise
    raise RuntimeError("unreachable")


def pages(filter_value):
    page = 1
    while True:
        data = get({"filter": filter_value, "per-page": 100, "page": page})
        yield from data["results"]
        if page * 100 >= data["meta"]["count"]:
            return
        page += 1


def short(i):
    return i.rsplit("/", 1)[-1]


def resolve_dois(mapping):
    todo = {}
    for key, p in mapping["papers"].items():
        for i in list(p.get("ids", [])):
            if not re.fullmatch(r"W\d+", i):  # DOI-only id
                todo[i.lower()] = key
    if not todo:
        return
    found = {}
    dois = list(todo)
    for n in range(0, len(dois), 25):
        batch = dois[n : n + 25]
        for w in pages("doi:" + "|".join(batch)):
            found[re.sub(r"^https?://doi.org/", "", w["doi"]).lower()] = short(w["id"])
    for key, p in mapping["papers"].items():
        new_ids, dois_of = [], p.setdefault("dois", [])
        for i in p.get("ids", []):
            if re.fullmatch(r"W\d+", i):
                new_ids.append(i)
            else:
                if i not in dois_of:
                    dois_of.append(i)
                if i.lower() in found:
                    new_ids.append(found[i.lower()])
                else:
                    print("DOI not in OpenAlex:", key, i)
        p["ids"] = new_ids
    with open("task-overview-papers.json", "w") as f:
        json.dump(mapping, f, ensure_ascii=False, indent=1)
        f.write("\n")


def record(w, key):
    loc = w.get("primary_location") or {}
    return {
        "openalex_id": w["id"],
        "doi": w.get("doi"),
        "title": w.get("title"),
        "year": w.get("publication_year"),
        "openalex_type": w.get("type"),
        "venue": (loc.get("source") or {}).get("display_name"),
        "open_access": (w.get("open_access") or {}).get("is_oa"),
        "cites_seeds": [],
        "cites_overview": [key],
        "source": "openalex",
        "retrieved_at": TODAY,
    }


def main():
    mapping = json.load(open("task-overview-papers.json"))
    resolve_dois(mapping)
    papers = mapping["papers"]
    overview_ids = {"https://openalex.org/" + i for p in papers.values() for i in p.get("ids", [])}

    corpus = [json.loads(line) for line in open("papers-citing-tira.jsonl")]
    by_id = {p["openalex_id"]: p for p in corpus}
    excluded = {json.loads(line)["openalex_id"] for line in open("papers-citing-tira-excluded.jsonl")}
    added = linked = 0
    with open("overview-citers-raw.jsonl", "w") as raw:
        for key, p in papers.items():
            if not p.get("ids"):
                print("no OpenAlex id, skipped:", key)
                continue
            n = 0
            for w in pages("cites:" + "|".join(p["ids"])):
                n += 1
                raw.write(json.dumps({"overview": key, **w}, ensure_ascii=False) + "\n")
                if w["id"] in overview_ids or w["id"] in excluded:
                    continue
                if w["id"] in by_id:
                    c = by_id[w["id"]].setdefault("cites_overview", [])
                    if key not in c:
                        c.append(key)
                        linked += 1
                else:
                    by_id[w["id"]] = record(w, key)
                    corpus.append(by_id[w["id"]])
                    added += 1
            print(f"{key}: {n} citing works")
    with open("papers-citing-tira.jsonl", "w") as f:
        for p in corpus:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    print("new works:", added, "| known works with new cites_overview:", linked, "| corpus size:", len(corpus))


if __name__ == "__main__":
    main()
