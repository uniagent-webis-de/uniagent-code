"""Move obviously invalid OpenAlex records out of papers-citing-tira.jsonl.

Excluded records (no title, paratext, front/back matter, implausible year) go to
papers-citing-tira-excluded.jsonl with an `excluded_reason`, so nothing is lost. Idempotent.
"""
import json

FRONT_BACK = {"prelim pages", "references"}


def reason(p):
    title = (p.get("title") or "").strip()
    if not title:
        return "no title"
    if p.get("openalex_type") == "paratext" or title.lower() in FRONT_BACK:
        return "front/back matter (paratext)"
    if p.get("year") and p["year"] < 1950:
        return "implausible year %s (misparsed record)" % p["year"]
    return None


def main():
    kept, dropped = [], []
    for line in open("papers-citing-tira.jsonl"):
        p = json.loads(line)
        r = reason(p)
        if r:
            p["excluded_reason"] = r
            dropped.append(p)
        else:
            kept.append(p)
    with open("papers-citing-tira.jsonl", "w") as f:
        for p in kept:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    with open("papers-citing-tira-excluded.jsonl", "a") as f:
        for p in dropped:
            f.write(json.dumps(p, ensure_ascii=False) + "\n")
    print("kept", len(kept), "excluded", len(dropped))
    for p in dropped:
        print(" -", p["excluded_reason"], "|", (p.get("title") or "")[:60])


if __name__ == "__main__":
    main()
