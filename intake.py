"""Weekly intake: collect candidate items from APPROVED sources only and write a review list.

Nothing enters the library automatically. The weekly workflow opens a GitHub issue with
checkboxes; you tick what to keep. Sources with status "candidate" are never fetched.
Usage:
  python intake.py              # weekly pull for approved sources
  python intake.py --check-feeds  # test whether each feed (any status) responds
"""
import datetime as dt, json, pathlib, sys, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
import yaml

ROOT = pathlib.Path(__file__).parent
UA = {"User-Agent": "em-ready-intake/0.1"}
PUBTYPES = "(guideline[pt] OR practice guideline[pt] OR systematic review[pt] OR randomized controlled trial[pt])"


def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read()


def parse_feed(raw):
    """Return [(title, link, date_str)] from RSS or Atom."""
    root = ET.fromstring(raw)
    items = []
    for it in root.iter("item"):
        items.append((it.findtext("title", ""), it.findtext("link", ""), it.findtext("pubDate", "")))
    for it in root.iter("{http://www.w3.org/2005/Atom}entry"):
        ns = "{http://www.w3.org/2005/Atom}"
        link = it.find(f"{ns}link")
        items.append((it.findtext(f"{ns}title", ""), link.get("href", "") if link is not None else "",
                      it.findtext(f"{ns}updated", "")))
    return items


def match_topics(title, topics):
    low = title.lower()
    return [t["id"] for t in topics if any(k.lower() in low for k in t.get("keywords", []))]


def pubmed(topic, days=14):
    term = "(" + " OR ".join(f'"{k}"[Title/Abstract]' for k in topic["keywords"]) + ") AND " + PUBTYPES
    q = urllib.parse.urlencode({"db": "pubmed", "term": term, "reldate": days, "datetype": "pdat",
                                "retmax": 5, "retmode": "json"})
    ids = json.loads(fetch(f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?{q}"))["esearchresult"]["idlist"]
    if not ids:
        return []
    q = urllib.parse.urlencode({"db": "pubmed", "id": ",".join(ids), "retmode": "json"})
    res = json.loads(fetch(f"https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?{q}"))["result"]
    return [(res[i]["title"], f"https://pubmed.ncbi.nlm.nih.gov/{i}/", res[i].get("pubdate", "")) for i in ids]


def check_feeds(sources):
    for s in sources:
        if s["type"] != "rss":
            continue
        try:
            n = len(parse_feed(fetch(s["feed"])))
            print(f"OK   {s['id']}: {n} items")
        except Exception as e:  # report, never crash
            print(f"FAIL {s['id']}: {e}")


def main():
    cfg = yaml.safe_load((ROOT / "sources.yaml").read_text())
    topics = [t for t in yaml.safe_load((ROOT / "topics.yaml").read_text())["topics"]]
    if "--check-feeds" in sys.argv:
        return check_feeds(cfg["sources"])
    seen_p = ROOT / "seen.json"
    seen = set(json.loads(seen_p.read_text())) if seen_p.exists() else set()
    found, errors = {}, []
    for s in cfg["sources"]:
        if s.get("status") != "approved":
            continue
        try:
            if s["type"] == "rss":
                for title, link, date in parse_feed(fetch(s["feed"])):
                    if link not in seen:
                        for tid in match_topics(title, topics):
                            found.setdefault(tid, []).append((title, link, s["name"], date))
            elif s["type"] == "pubmed":
                for t in topics:
                    for title, link, date in pubmed(t):
                        if link not in seen:
                            found.setdefault(t["id"], []).append((title, link, "PubMed", date))
        except Exception as e:
            errors.append(f"{s['id']}: {e}")
    lines = [f"# Weekly review {dt.date.today().isoformat()}", "",
             "Tick what to add to the library. Untick/ignore the rest.", ""]
    for tid, items in sorted(found.items()):
        lines.append(f"## {tid}")
        for title, link, src, date in items:
            lines.append(f"- [ ] [{title}]({link}) ({src}, {date})")
            seen.add(link)
        lines.append("")
    if not found:
        lines.append("_No new matching items this week._")
    if errors:
        lines += ["", "## Feed problems", *[f"- {e}" for e in errors]]
    out = ROOT / "review" / f"{dt.date.today().isoformat()}.md"
    out.write_text("\n".join(lines))
    seen_p.write_text(json.dumps(sorted(seen)))
    print(out)


if __name__ == "__main__":
    main()
