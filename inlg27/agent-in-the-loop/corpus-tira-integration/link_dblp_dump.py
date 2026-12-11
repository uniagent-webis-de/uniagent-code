"""Fill `dblp_*` fields for papers without a dblp link by matching against the dblp XML dump.

Usage: python link_dblp_dump.py /path/to/dblp.xml.gz   (https://dblp.org/xml/, standard library only)

Run after link_ir_anthology.py. Only papers whose `dblp_match` is `none` or `ambiguous` are
touched; links derived from the ir-anthology are kept. Matching order: DOI (`<ee>` doi.org URLs),
then normalized title with a year check (|diff| <= 1 when both known), then a prefix fallback
(`dblp_dump_prefix`): one normalized title is a prefix of the other, shorter one >= 30 chars (dblp adds
suffixes such as "- Extended Abstract" or "Notebook for PAN at CLEF 2014"). If several records match,
the unique non-CoRR (arXiv) record is preferred; otherwise all stay in `dblp_candidates` and
`dblp_url` stays empty. `proceedings` volumes are never matched.
"""
import gzip
import html
import json
import re
import sys
from collections import defaultdict

from link_ir_anthology import norm

START = re.compile(r'^<(article|inproceedings|incollection|book|phdthesis|mastersthesis)\b[^>]*\bkey="([^"]+)"')
TAG = re.compile(r"<[^>]+>")
DOI = re.compile(r"https?://(?:dx\.)?doi\.org/(\S+?)\s*<", re.I)


def papers_files():
    cites = [json.loads(line) for line in open("papers-citing-tira.jsonl")]
    mapping = json.load(open("task-overview-papers.json"))
    return cites, mapping


def doi_of(p):
    d = (p.get("doi") or "").lower()
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", d)


MIN_PREFIX = 30


def scan(path, wanted_titles, wanted_dois):
    """Stream the dump; keep only records whose title (or title prefix) or DOI is wanted."""
    by_title, by_doi, by_prefix = defaultdict(list), defaultdict(list), defaultdict(list)
    heads = defaultdict(set)
    for t in wanted_titles:
        if len(t) >= MIN_PREFIX:
            heads[t[:MIN_PREFIX]].add(t)
    kind = key = None
    buf = []
    with gzip.open(path, "rt", encoding="iso-8859-1") as f:
        for line in f:
            if kind is None:
                line = re.sub(r"^</\w+>", "", line)  # end of a skipped record (proceedings, www, ...)
                m = START.match(line)
                if not m:
                    continue
                kind, key, buf = m.group(1), m.group(2), []
            buf.append(line)
            if line.startswith(f"</{kind}>"):
                rec, rec_key = "".join(buf), key
                closing = f"</{kind}>"
                kind = None
                # the next record may start on the closing line: `</article><article ...>`
                m = START.match(line[len(closing):])
                if m:
                    kind, key, buf = m.group(1), m.group(2), [line[len(closing):]]
                t = re.search(r"<title>(.*?)</title>", rec, re.S)
                title = html.unescape(TAG.sub("", t.group(1))).rstrip(".") if t else ""
                y = re.search(r"<year>(\d{4})</year>", rec)
                entry = (rec_key, int(y.group(1)) if y else None)
                nt = norm(title)
                if nt in wanted_titles:
                    by_title[nt].append(entry)
                elif len(nt) >= MIN_PREFIX:
                    for w in heads.get(nt[:MIN_PREFIX], ()):
                        if nt.startswith(w) or w.startswith(nt):
                            by_prefix[w].append(entry)
                for d in DOI.findall(rec + "<"):
                    d = d.lower()
                    if d in wanted_dois:
                        by_doi[d].append(entry)
    return by_title, by_doi, by_prefix


def pick(cands):
    """Return (key, match) for a unique record, else (candidate keys, 'ambiguous')."""
    keys = sorted({c[0] for c in cands})
    if len(keys) == 1:
        return keys[0], True
    non_corr = [k for k in keys if not k.startswith("journals/corr/")]
    if len(non_corr) == 1:
        return non_corr[0], True
    return keys, False


def link(p, by_title, by_doi, by_prefix):
    d = doi_of(p)
    if d and by_doi.get(d):
        res, ok = pick(by_doi[d])
        if ok:
            return res, "doi"
    nt = norm(p["title"])
    for how, cands in (("title", by_title.get(nt, [])), ("prefix", by_prefix.get(nt, []))):
        if p.get("year"):
            cands = [c for c in cands if c[1] is None or abs(c[1] - p["year"]) <= 1]
        if cands:
            res, ok = pick(cands)
            return res, (how if ok else "ambiguous")
    return None, "none"


def apply(p, by_title, by_doi, by_prefix, stats):
    if p.get("dblp_match") not in ("none", "ambiguous"):
        return
    res, how = link(p, by_title, by_doi, by_prefix)
    if how in ("doi", "title", "prefix"):
        p.update(dblp_key=res, dblp_url="https://dblp.org/rec/" + res, dblp_match="dblp_dump_" + how, dblp_candidates=[])
    elif how == "ambiguous":
        p.update(dblp_key=None, dblp_url=None, dblp_match="ambiguous", dblp_candidates=["https://dblp.org/rec/" + k for k in res])
    stats[p["dblp_match"]] += 1


# Manual links where the title differs too much for a prefix match (checked against the dump, 2026-12-11).
MANUAL = {
    "pan14-ap": "conf/clef/PardoRCPTSVD14",  # dblp title lacks "2nd"
    "pan16-lab": "conf/clef/RossoPPSTS16",  # "Overview of PAN'16 - New Challenges ..."
    "pan26-lab": "conf/clef/BevendorffFGJMNPPSTWZ26",  # CLEF record; ECIR and arXiv records also exist
    "wsdm17": "conf/wsdm/HeindorfPBBH17",  # "WSDM Cup 2017: Vandalism Detection and Triple Scoring"
}


def prefer_clef(p):
    """Overview papers: if the two candidates are one CLEF record and one other (e.g. ECIR extended abstract), take the CLEF one."""
    clef = [c for c in p.get("dblp_candidates", []) if "/rec/conf/clef/" in c]
    if p.get("dblp_match") == "ambiguous" and len(clef) == 1 and len(p["dblp_candidates"]) == 2:
        p.update(dblp_url=clef[0], dblp_key=clef[0].replace("https://dblp.org/rec/", ""), dblp_match="preferred_clef", dblp_candidates=[])


def main(path):
    cites, mapping = papers_files()
    todo = [p for p in cites + list(mapping["papers"].values()) if p.get("dblp_match") in ("none", "ambiguous")]
    titles = {norm(p["title"]) for p in todo}
    dois = {doi_of(p) for p in todo if doi_of(p)}
    by_title, by_doi, by_prefix = scan(path, titles, dois)

    stats = defaultdict(int)
    for p in cites:
        apply(p, by_title, by_doi, by_prefix, stats)
    with open("papers-citing-tira.jsonl", "w") as f:
        for p in cites:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    print("citing papers:", dict(stats))
    stats = defaultdict(int)
    for key, p in mapping["papers"].items():
        apply(p, by_title, by_doi, by_prefix, stats)
        prefer_clef(p)
        if key in MANUAL and p["dblp_match"] in ("none", "ambiguous"):
            p.update(dblp_key=MANUAL[key], dblp_url="https://dblp.org/rec/" + MANUAL[key], dblp_match="manual", dblp_candidates=[])
        if p["dblp_match"] not in ("ir_anthology", "dblp_dump_doi", "dblp_dump_title", "dblp_dump_prefix", "preferred_clef", "manual"):
            print("no dblp link:", key, p["dblp_match"], p["title"][:80])
    with open("task-overview-papers.json", "w") as f:
        json.dump(mapping, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("overview papers:", dict(stats))


if __name__ == "__main__":
    main(sys.argv[1])
