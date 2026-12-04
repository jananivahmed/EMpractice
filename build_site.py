"""Build the interactive site into docs/ (deployed to GitHub Pages by .github/workflows/pages.yml).

Per topic: tap-to-reveal case drill with self-rating, reference notes and all sources.
Index: streak, coverage and shaky list, read from this device's localStorage.
If content/<id>.md is missing, a "content pending" stub is shown, so a drill never
silently carries unsourced clinical detail.
"""
import html, json, os, pathlib, re
import markdown
import scheduler
from drillparse import sections, parse_case

ROOT = pathlib.Path(__file__).parent
DOCS = ROOT / "docs"
PENDING = ("# {title}\n\n> **Content pending.** This topic has no source-backed content yet. "
           "Use today to recall what you know, and note what you would want to look up.\n")
CSS = """
:root{--bg:#fff;--fg:#1a1a1a;--mut:#666;--line:#ddd;--card:#f6f7f9;--acc:#1f5fbf;--ok:#1e7a3c;--mid:#a86a00;--bad:#b3261e}
@media(prefers-color-scheme:dark){:root{--bg:#111;--fg:#eee;--mut:#9aa;--line:#333;--card:#1b1d21;--acc:#6aa5ff;--ok:#5fcf86;--mid:#e0a43a;--bad:#ff7b72}}
*{box-sizing:border-box}body{font:17px/1.5 -apple-system,system-ui,sans-serif;background:var(--bg);color:var(--fg);max-width:42rem;margin:0 auto;padding:12px 14px 80px}
h1{font-size:1.35rem;margin:.4rem 0}h2{font-size:1.1rem;margin:1.4rem 0 .4rem}a{color:var(--acc)}
blockquote{background:#fff4d6;color:#1a1a1a;margin:.6rem 0;padding:.5rem .9rem;border-radius:8px;font-size:.9rem}
.tag{color:var(--mut);font-size:.85rem}.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 12px;margin:10px 0}
.scenario{border-left:4px solid var(--acc);padding-left:10px;margin:14px 0 8px}
button{font:inherit;padding:8px 14px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--fg)}
button.primary{background:var(--acc);color:#fff;border-color:var(--acc)}button.r-right{border-color:var(--ok);color:var(--ok)}
button.r-partly{border-color:var(--mid);color:var(--mid)}button.r-missed{border-color:var(--bad);color:var(--bad)}
button.sel{font-weight:700;outline:2px solid currentColor}.rate{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}
.ans{margin-top:8px;padding:8px 10px;background:var(--bg);border:1px dashed var(--line);border-radius:8px}
details{margin:8px 0}summary{cursor:pointer;font-weight:600}.hidden{display:none}
#summary{border:2px solid var(--acc)}.badge{font-size:.75rem;padding:1px 8px;border-radius:99px;border:1px solid currentColor}
.b-nailed{color:var(--ok)}.b-shaky{color:var(--mid)}.b-missed{color:var(--bad)}.b-none{color:var(--mut)}
.stats{display:flex;gap:10px}.stats div{flex:1;text-align:center}.stats b{display:block;font-size:1.6rem}
table{border-collapse:collapse;width:100%;font-size:.9rem;display:block;overflow-x:auto}td,th{border:1px solid var(--line);padding:4px 8px;text-align:left}
li.t{display:flex;justify-content:space-between;gap:8px;list-style:none;padding:6px 0;border-bottom:1px solid var(--line)}ul.tl{padding:0}
#timer{position:fixed;bottom:10px;right:10px;background:var(--card);border:1px solid var(--line);border-radius:99px;padding:6px 14px;font-variant-numeric:tabular-nums}
"""


def inline(md):
    out = markdown.markdown(md, extensions=["extra"]).strip()
    return out[3:-4] if out.startswith("<p>") and out.endswith("</p>") and out.count("<p>") == 1 else out


def render_case(blocks):
    out, k = [], 0
    for b in blocks:
        if b["intro"]:
            out.append("<div class='scenario'>" + markdown.markdown("\n\n".join(b["intro"]), extensions=["extra"]) + "</div>")
        for it in b["items"]:
            k += 1
            out.append(
                f"<div class='card item' data-k='{k}'><div class='q'><b>{it['n']}.</b> {inline(it['q'])}</div>"
                "<button class='reveal primary'>Show answer</button>"
                f"<div class='ans hidden'>{inline(it['a'])}<div class='rate'>"
                "<button class='r-right' data-r='right'>Got it</button>"
                "<button class='r-partly' data-r='partly'>Partly</button>"
                "<button class='r-missed' data-r='missed'>Missed</button></div></div></div>")
    return "".join(out), k


def topic_page(t, repo):
    p = ROOT / "content" / f"{t['id']}.md"
    md = p.read_text() if p.exists() else PENDING.format(title=t["title"])
    head, secs = sections(md)
    banner = markdown.markdown(head.split("\n", 1)[1]) if "\n" in head else ""
    case_html, n_items, recall, srcs, ref = "", 0, "", "", []
    for title, body in secs:
        if title.startswith("Case drill"):
            case_html, n_items = render_case(parse_case(body))
        elif title.startswith("60-second"):
            recall = f"<h2>{html.escape(title)}</h2>" + markdown.markdown(body, extensions=["extra", "sane_lists"])
        elif title.startswith("Sources"):
            srcs = "<h2>Sources</h2>" + markdown.markdown(body, extensions=["extra"])
        else:
            ref.append(f"<details><summary>{html.escape(title)}</summary>" +
                       markdown.markdown(body, extensions=["extra", "sane_lists"]) + "</details>")
    meta = json.dumps({"id": t["id"], "title": t["title"], "items": n_items, "repo": repo,
                       "modes": t["modes"], "hasCase": bool(n_items)})
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(t['title'])}</title>
<style>{CSS}</style></head><body>
<p class="tag"><a href="../index.html">All topics</a> · {t['domain']} · tier {t['tier']}</p>
<h1>{html.escape(t['title'])}</h1>{banner}
<div class="rate" id="modes"><button data-mode="case">Case drill</button><button data-mode="walkthrough">Walk-through</button></div>
<div id="case" data-mode="case">{case_html or "<p>No case drill written yet.</p>"}
<div id="summary" class="card hidden"></div></div>
<div id="walk" data-mode="walkthrough" class="hidden">{recall}<p>Say the answers aloud first, then open the notes below.</p>
<div class="card"><b>Finished?</b><div class="rate"><button class="r-right" data-w="nailed">Nailed</button><button class="r-partly" data-w="shaky">Shaky</button><button class="r-missed" data-w="missed">Missed</button></div><div id="wmsg" class="tag"></div></div></div>
<h2>Reference notes</h2>{"".join(ref) or "<p class='tag'>None.</p>"}{srcs}
<div id="timer" class="hidden"></div>
<script type="application/json" id="meta">{meta}</script><script src="../app.js"></script></body></html>"""


def today_card():
    p = ROOT / "today.json"
    if not p.exists():
        return ""
    d = json.loads(p.read_text())
    label = "case drill" if d["mode"] == "case" else "walk-through"
    return (f"<div class='card'><span class='tag'>Today's drill, {html.escape(d['date'])}</span><br>"
            f"<b>{html.escape(d['title'])}</b> ({label})<br>"
            f"<a href='t/{d['id']}.html?mode={d['mode']}'><button class='primary'>Start</button></a></div>")


def index_page(repo):
    topics = [{"id": t["id"], "title": t["title"], "domain": t["domain"], "tier": t["tier"],
               "pending": not (ROOT / "content" / f"{t['id']}.md").exists()} for t in scheduler.load_topics()]
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>EM ready</title><style>{CSS}</style></head><body>
<h1>EM ready</h1><p class="tag">Progress is saved on this device only.</p>
{today_card()}
<div class="card stats"><div><b id="streak">0</b>day streak</div><div><b id="seen">0</b>topics practised</div><div><b id="total">0</b>topics</div></div>
<h2>Shaky or missed</h2><ul class="tl" id="shaky"></ul>
<h2>All topics</h2><div id="list"></div>
<p><button id="reset">Reset progress on this device</button></p>
<script type="application/json" id="topics">{json.dumps(topics)}</script><script src="app.js"></script></body></html>"""


def build():
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    (DOCS / "t").mkdir(parents=True, exist_ok=True)
    for t in scheduler.load_topics():
        (DOCS / "t" / f"{t['id']}.html").write_text(topic_page(t, repo))
    (DOCS / "index.html").write_text(index_page(repo))
    (DOCS / "app.js").write_text((ROOT / "app.js").read_text())
    (DOCS / ".nojekyll").write_text("")


if __name__ == "__main__":
    build()
    print("built", len(list((DOCS / "t").glob("*.html"))), "topic pages")
