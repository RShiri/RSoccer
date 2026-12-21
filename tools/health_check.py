#!/usr/bin/env python3
"""Is the site being kept up to date? Prints a short report (Hebrew, for the GitHub issue) and exits 1
when something needs a look, 0 when all is well.

    py tools/health_check.py

Run every morning by .github/workflows/health.yml, which opens an issue (a phone notification through
the GitHub app) and closes it again once the problem is gone. It reads only what the site publishes:
  run.json     the last scraping run (tools/sync_all.py write_run): a competition whose update failed
  health.json  per competition (tools/build_hub.js): played matches still without a match file, and
               matches whose kick-off passed with no result
  git          the last commit: nothing published for days means the computer or its tasks are stopped
The scraper runs on Mondays (RSoccer_Monday), so a match only counts as late when it was played before
the latest Monday and is still not analysed.
"""
import datetime
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = {"laliga": "הליגה הספרדית", "epl": "הפרמייר ליג", "ucl": "ליגת האלופות", "seriea": "הסרייה א",
         "ligue1": "הליגה הצרפתית", "bundesliga": "הליגה הגרמנית"}
STALE_DAYS = 4          # no commit for this long: the updates have stopped
OVERDUE_MIN = 3         # one postponed match is normal; three games with no result means fixtures stopped


def load(name):
    try:
        with open(os.path.join(ROOT, name), encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def last_commit():
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%cI"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        return datetime.datetime.fromisoformat(out)
    except (OSError, ValueError):
        return None


def problems(now):
    out = []
    nm = lambda k: NAMES.get(k, k)
    run = load("run.json")
    if run and run.get("time"):
        t = datetime.datetime.fromisoformat(run["time"].replace("Z", "+00:00"))
        if now - t <= datetime.timedelta(days=8):
            for k, r in (run.get("leagues") or {}).items():
                if r.get("rc"):
                    out.append(f"העדכון של {nm(k)} נכשל בריצה של {t:%d.%m %H:%M} UTC ({r.get('note', '')}). "
                               "הפרטים ב־update.log במחשב.")
    today = now.date()
    monday = today - datetime.timedelta(days=today.weekday() or 7)     # the latest Monday before today
    for lg in (load("health.json") or {}).get("leagues", []):
        old = lg.get("oldest_waiting")
        if lg.get("waiting") and old and old < monday.isoformat():
            out.append(f"{nm(lg['key'])}: {lg['waiting']} משחקים בלי ניתוח, הוותיק מ־{old} "
                       f"(שוחק לפני יום שני {monday:%d.%m}, אז הסריקה הייתה צריכה לתפוס אותו).")
        if (lg.get("overdue") or 0) >= OVERDUE_MIN:
            out.append(f"{nm(lg['key'])}: {lg['overdue']} משחקים שזמנם עבר בלי תוצאה (עדכון המשחקים מ־FotMob נתקע?).")
    lc = last_commit()
    if lc and now - lc > datetime.timedelta(days=STALE_DAYS):
        out.append(f"שום דבר לא פורסם מאז {lc:%d.%m %H:%M} ({(now - lc).days} ימים). המחשב כבוי או שהמשימות המתוזמנות נעצרו?")
    return out


def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    p = problems(now)
    run = load("run.json") or {}
    if p:
        print("בדיקת הבריאות של RSoccer מצאה:\n")
        print("\n".join("- " + x for x in p))
        if run.get("whoscored_paused_until"):
            print(f"\nל־WhoScored יש הפסקה עד {run['whoscored_paused_until'][:16].replace('T', ' ')} UTC; "
                  "בינתיים משחקים נשמרים מ־FotMob בלבד.")
        print(f"\n_נבדק {now:%Y-%m-%d %H:%M} UTC. ה־issue ייסגר לבד כשהבעיה תיפתר._")
        return 1
    print(f"הכל תקין ({now:%Y-%m-%d %H:%M} UTC).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
