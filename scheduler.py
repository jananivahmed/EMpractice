"""Coverage scheduler: picks today's topic so every topic recurs on its tier interval.

Rarest/highest-risk topics (tier 1) come back about every 3 weeks, tier 2 about
every 5, tier 3 about every 9. A "missed" or "shaky" self-rating pulls a topic forward.
Never repeats the previous day's domain if another topic is nearly as due.
"""
import json, pathlib, sys, datetime as dt
import yaml

ROOT = pathlib.Path(__file__).parent
INTERVAL = {1: 21, 2: 35, 3: 63}
RATING_BOOST = {"nailed": 1.0, "shaky": 1.25, "missed": 1.6}


def load_topics():
    data = yaml.safe_load((ROOT / "topics.yaml").read_text())["topics"]
    return [t for t in data if t.get("status", "active") == "active"]


def load_state():
    p = ROOT / "state.json"
    return json.loads(p.read_text()) if p.exists() else {"topics": {}, "last_domain": None}


def save_state(state):
    (ROOT / "state.json").write_text(json.dumps(state, indent=2, sort_keys=True))


def score(topic, state, today):
    s = state["topics"].get(topic["id"], {})
    last = s.get("last")
    due = 2.0 if not last else (today - dt.date.fromisoformat(last)).days / INTERVAL[topic["tier"]]
    due *= RATING_BOOST.get(s.get("rating", "nailed"), 1.0)
    due += 0.01 * (4 - topic["tier"])  # tie-break toward higher tier
    if topic["domain"] == state.get("last_domain"):
        due -= 0.3
    return due


def pick(today=None):
    today = today or dt.date.today()
    state = load_state()
    topics = load_topics()
    best = max(topics, key=lambda t: score(t, state, today))
    n = state["topics"].get(best["id"], {}).get("count", 0)
    mode = best["modes"][n % len(best["modes"])]
    return best, mode, state, today


def advance(topic, state, today):
    s = state["topics"].setdefault(topic["id"], {})
    s["last"] = today.isoformat()
    s["count"] = s.get("count", 0) + 1
    s["rating"] = "nailed"  # reset until you rate it again
    state["last_domain"] = topic["domain"]
    save_state(state)


def rate(topic_id, rating):
    assert rating in RATING_BOOST, f"rating must be one of {list(RATING_BOOST)}"
    state = load_state()
    state["topics"].setdefault(topic_id, {})["rating"] = rating
    save_state(state)


def coverage_report(today=None):
    today = today or dt.date.today()
    state = load_state()
    rows = []
    for t in load_topics():
        s = state["topics"].get(t["id"], {})
        rows.append((t["domain"], t["id"], s.get("last", "never"), s.get("count", 0)))
    return rows


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "rate":
        rate(sys.argv[2], sys.argv[3])
        print("rated")
    elif len(sys.argv) >= 2 and sys.argv[1] == "coverage":
        for r in coverage_report():
            print(*r, sep="\t")
    else:
        t, mode, _, _ = pick()
        print(json.dumps({"id": t["id"], "title": t["title"], "mode": mode}))
