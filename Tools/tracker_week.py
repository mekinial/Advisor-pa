"""What the PA can count for the Performance Tracker for one week (1.6.6; TOP row 1.6.8). Read only: it never writes to the tracker.

    ./pa tracker_week                       the week (Mon-Sun) that ends on the most recent Sunday (today if Sunday)
    ./pa tracker_week --week-ending 2026-12-13
    ./pa tracker_week --json                the same, as JSON (used by the Sunday tracker task)
    ./pa tracker_week --mark 2026-12-13     remember that this week was logged (so a rerun never adds it twice)

Counts come only from Drafts/Follow-ups/contact-log.csv, messages the adviser marked done (sent) that week. A
"replied" row is the client answering an earlier message, so it isn't counted (except a TOP client's first reply).
  🎂 Birthday review                         -> Business Development row "Repeat & reviews"          (bd-repeat-reviews)
  💰 Premium due / 🚨 Payments / 🎂 wishes   -> "CRM touchpoints or gesture"                       (bd-ec-crm-touchpoints)
  👋 New clients (TOP)                     -> "TOP — transfer of policies"                          (bd-cold-top)
     an intro sent, a nudge on that intro (🔁, done), or the client's FIRST reply to it (status "replied").
     Counted even though the tracker's note says it fills that row from profiles: profiles only count TOP clients
     marked Source = TOP, not the outreach.
One person counts once per row per week. Each count is logged on the date of that person's first message that week.
Also lists the week's new pipeline notes (Drafts/Meetings/pipeline-changes.md): meetings, pitches and sales go on the
client's profile in the tracker, which needs the adviser's yes (the tracker's own rule), so the task only proposes them.
"""
import sys, os, csv, json, re, datetime as D

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pa_config as C

ROOT = C.ROOT
LOG = os.path.join(ROOT, "Drafts", "Follow-ups", "contact-log.csv")
CHANGES = os.path.join(ROOT, "Drafts", "Meetings", "pipeline-changes.md")
DONE = os.path.join(ROOT, "Drafts", "Status", "tracker-weeks.json")
COUNTED = ("done",)
ROWS = [  # (contact-log section starts with, tracker row key, row label); first match wins
    ("🎂 Birthday review", "bd-repeat-reviews", "Repeat & reviews"),
    ("🎂", "bd-ec-crm-touchpoints", "CRM touchpoints or gesture"),     # a birthday wish
    ("💰", "bd-ec-crm-touchpoints", "CRM touchpoints or gesture"),
    ("🚨", "bd-ec-crm-touchpoints", "CRM touchpoints or gesture"),
    ("🎉", "bd-ec-crm-touchpoints", "CRM touchpoints or gesture"),
]
TOP_ROW = ("bd-cold-top", "TOP — transfer of policies")


def week_of(sunday):
    return sunday - D.timedelta(days=6), sunday


def last_sunday(today):
    return today - D.timedelta(days=(today.weekday() + 1) % 7)


def _log_rows():
    try:
        f = open(LOG, encoding="utf-8")
    except OSError:
        return []
    out = []
    for r in csv.DictReader(f):
        try:
            day = D.date.fromisoformat(str(r.get("Date", ""))[:10])
        except ValueError:
            continue
        name = " ".join(str(r.get("Name", "")).split())
        if name:
            out.append((day, str(r.get("Type", "")), name, str(r.get("Status", ""))))
    return sorted(out, key=lambda x: x[0])


def counts(mon, sun):
    rows = {}

    def add(key, label, name, day):
        row = rows.setdefault(key, {"key": key, "label": label, "people": {}})
        p = row["people"].get(name.upper())
        if not p or day < p[1]:
            row["people"][name.upper()] = (name, day)

    intro_sent, replied = set(), set()       # TOP people: intro sent / already replied (up to that day)
    for day, sec, name, status in _log_rows():
        if day > sun:
            break
        u, week = name.upper(), mon <= day
        if sec.startswith("👋"):
            if status.startswith("done"):
                intro_sent.add(u)
                if week:
                    add(*TOP_ROW, name, day)
            elif status.startswith("replied"):
                if week and u not in replied:
                    add(*TOP_ROW, name, day)
                replied.add(u)
            continue
        if sec.startswith("🔁"):
            if week and status.startswith(COUNTED) and u in intro_sent and u not in replied:
                add(*TOP_ROW, name, day)
            continue
        if not week or not status.startswith(COUNTED):
            continue
        for start, key, label in ROWS:
            if sec.startswith(start):
                add(key, label, name, day)
                break
    return rows


def notes(mon, sun):
    """New Key Notes / Stage changes per client that week, from pipeline-changes.md."""
    out = []
    try:
        lines = open(CHANGES, encoding="utf-8").read().splitlines()
    except OSError:
        return out
    for ln in lines:
        m = re.match(r"- (\d{4}-\d\d-\d\d) \d\d:\d\d \*\*(.+?)\*\*: (.*)", ln)
        if not m:
            continue
        day = D.date.fromisoformat(m.group(1))
        if not (mon <= day <= sun):
            continue
        bits = []
        for part in re.finditer(r"(Stage|Key Notes): '(.*?)' -> '(.*?)'(?:; |$)", m.group(3)):
            field, old, new = part.groups()
            if field == "Stage":
                bits.append(f"stage → {new}")
            else:
                added = new[len(old):].lstrip(" |") if new.startswith(old) else new.split(" | ")[-1]
                if added:
                    bits.append(added)
        if bits:
            out.append({"date": str(day), "client": m.group(2), "notes": bits})
    return out


def done_weeks():
    try:
        return json.load(open(DONE, encoding="utf-8"))
    except Exception:
        return {}


def main():
    a = sys.argv[1:]
    if "--mark" in a:
        sun = D.date.fromisoformat(a[a.index("--mark") + 1])
        d = done_weeks(); d[str(sun)] = str(D.date.today())
        os.makedirs(os.path.dirname(DONE), exist_ok=True)
        json.dump(d, open(DONE, "w", encoding="utf-8"), indent=1)
        print(f"Marked week ending {sun} as logged in the tracker")
        return
    sun = D.date.fromisoformat(a[a.index("--week-ending") + 1]) if "--week-ending" in a else last_sunday(D.date.today())
    if sun.weekday() != 6:
        sys.exit(f"{sun} is not a Sunday: give the Sunday the week ends on.")
    mon, sun = week_of(sun)
    rows = counts(mon, sun)
    res = {
        "week": f"{mon} to {sun}", "monday": str(mon), "sunday": str(sun),
        "already_logged_by_pa": done_weeks().get(str(sun)),
        "bd_rows": [{"key": r["key"], "label": r["label"], "times": len(r["people"]),
                     "people": [{"name": n, "date": str(d)} for n, d in sorted(r["people"].values(), key=lambda x: x[1])]}
                    for r in rows.values()],
        "pipeline_notes": notes(mon, sun),
    }
    if "--json" in a:
        print(json.dumps(res, ensure_ascii=False, indent=1))
        return
    print(f"Week {mon:%a %d %b} - {sun:%a %d %b %Y}" + (f"  (already logged on {res['already_logged_by_pa']})"
                                                        if res["already_logged_by_pa"] else ""))
    for r in res["bd_rows"]:
        print(f"  {r['label']}: {r['times']}  ({'; '.join(p['name'] for p in r['people'])})")
    if not res["bd_rows"]:
        print("  Nothing to count from the contact log this week.")
    for n in res["pipeline_notes"]:
        print(f"  {n['date']} {n['client']}: {' | '.join(n['notes'])[:160]}")


if __name__ == "__main__":
    main()
