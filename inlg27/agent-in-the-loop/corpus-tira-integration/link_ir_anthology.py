"""Add deep links to the IR Anthology (https://ir.webis.de/) to our papers.

Downloads the title index from the IR Anthology backend, matches papers of
papers-citing-tira.jsonl and task-overview-papers.json by normalized title (+ year check)
and writes `ir_anthology_url` / `ir_anthology_match` into both files. Since the IR Anthology
records are dblp records (the `pub` URI is the dblp URI), it also writes `dblp_key` / `dblp_url` /
`dblp_match` / `dblp_candidates` for every matched paper. Standard library only.
"""
import json
import re
import unicodedata
import urllib.request
from collections import defaultdict

BACKEND = "https://backend-ir-anthology.web.webis.de/api"
FRONTEND = "https://ir.webis.de/anthology/publications/"


def get(path):
    return json.load(urllib.request.urlopen(BACKEND + path, timeout=300))


def norm(title):
    t = unicodedata.normalize("NFKD", title or "").lower()
    t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]", " ", t)).strip()


def slug(pub_uri):
    return pub_uri.replace("https://dblp.org/", "").replace("/", "+")


def dblp_fields(dblp):
    """dblp fields from the anthology `pub` URI (str, unique match) or URIs (list, ambiguous / none)."""
    uri = dblp if isinstance(dblp, str) else None
    cands = [] if uri else dblp
    return {
        "dblp_key": uri.replace("https://dblp.org/rec/", "") if uri else None,
        "dblp_url": uri,
        "dblp_match": "ir_anthology" if uri else ("ambiguous" if cands else "none"),
        "dblp_candidates": cands,
    }


def build_index():
    years = {}
    page = 1
    while True:
        rows = get(f"/table/publications?page={page}&limit=5000")["bindings"]
        if not rows:
            break
        for r in rows:
            years[r["URI"]["value"]] = int(r["Year"]["value"]) if r["Year"]["value"].isdigit() else None
        page += 1
    index = defaultdict(list)
    for r in get("/publications")["bindings"]:
        uri = r["pub"]["value"]
        index[norm(r["title"]["value"])].append((uri, years.get(uri)))
    return index


def link(index, title, year):
    cands = index.get(norm(title), [])
    if year:
        cands = [c for c in cands if c[1] is None or abs(c[1] - year) <= 1]
    if len(cands) == 1:
        return FRONTEND + slug(cands[0][0]), "title", [], cands[0][0]
    if len(cands) > 1:
        # e.g. LNCS paper, CEUR working notes and a lab summary share one title; keep all for manual choice
        return None, "ambiguous", [FRONTEND + slug(c[0]) for c in cands], [c[0] for c in cands]
    return None, "none", [], []


def main():
    index = build_index()
    print("indexed titles:", len(index))

    papers = [json.loads(line) for line in open("papers-citing-tira.jsonl")]
    stats = defaultdict(int)
    for p in papers:
        p["ir_anthology_url"], p["ir_anthology_match"], cands, dblp = link(index, p["title"], p.get("year"))
        p["ir_anthology_candidates"] = cands
        p.update(dblp_fields(dblp))
        stats[p["ir_anthology_match"]] += 1
    with open("papers-citing-tira.jsonl", "w") as f:
        for p in papers:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    print("citing papers:", dict(stats), "of", len(papers))

    mapping = json.load(open("task-overview-papers.json"))
    stats = defaultdict(int)
    for key, p in mapping["papers"].items():
        p["ir_anthology_url"], p["ir_anthology_match"], cands, dblp = link(index, p["title"], p.get("year"))
        p["ir_anthology_candidates"] = cands
        p.update(dblp_fields(dblp))
        stats[p["ir_anthology_match"]] += 1
        if p["ir_anthology_match"] != "title":
            print("no link:", key, p["ir_anthology_match"], p["title"][:80])
    with open("task-overview-papers.json", "w") as f:
        json.dump(mapping, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("overview papers:", dict(stats), "of", len(mapping["papers"]))


if __name__ == "__main__":
    main()
