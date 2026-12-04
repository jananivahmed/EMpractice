"""Pick today's topic, record it in state.json, and write today.json for the site.

Run by the scheduled workflow. Two cron entries cover winter and summer time; on scheduled
runs only the one that lands in the 06:xx hour in Rome does anything. Manual runs always run.
Running twice on the same day keeps the same topic.
"""
import json, os, sys, datetime as dt
import scheduler

TODAY = scheduler.ROOT / "today.json"


def main():
    if os.environ.get("GITHUB_EVENT_NAME") == "schedule":
        from zoneinfo import ZoneInfo
        if dt.datetime.now(ZoneInfo("Europe/Rome")).hour != 6:
            print("Not 06:xx in Rome, skipping this trigger")
            return
    day = dt.date.today().isoformat()
    if TODAY.exists() and json.loads(TODAY.read_text()).get("date") == day:
        print("Already picked for", day)
        return
    topic, mode, state, today = scheduler.pick()
    TODAY.write_text(json.dumps({"date": day, "id": topic["id"], "title": topic["title"], "mode": mode}, indent=2))
    if "--dry-run" not in sys.argv:
        scheduler.advance(topic, state, today)
    print(topic["id"], mode)


if __name__ == "__main__":
    main()
