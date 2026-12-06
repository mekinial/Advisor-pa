"""PA report card (1.6.0): how the assistant itself did this week.

Goes at the end of the Sunday week-ahead message (week_ahead.py), so it adds no extra post. Two to four short
lines, each only when there is something to count:
  • 📝 Drafts: how many the adviser sent as written / edited lightly / rewrote (draft_learn.py pairs, last 7 days)
  • ⚙️ Jobs: nights the nightly WhatsApp check finished (if whatsapp.enabled), mornings the To message list posted
    (status board + Drafts/Reminders/reminders-<date>.html, last 7 days)
  • 🔎 Caught before posting: draft-check problems fixed before the list went out (draft-check.jsonl), plus
    contact numbers checked / flagged (number-check.csv)

  ./pa pa_report [--day YYYY-MM-DD]     print the lines (Telegram HTML)
Reads files only.
"""
import os, sys, csv, json, datetime, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FU = os.path.join(ROOT, "Drafts", "Follow-ups")
BOARD = os.path.join(ROOT, "Drafts", "Status", "board.jsonl")
sys.path.insert(0, os.path.join(ROOT, "Tools"))
import pa_config as C  # noqa: E402


def _jsonl(path):
    out = []
    try:
        for line in open(path, encoding="utf-8"):
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    except FileNotFoundError:
        pass
    return out


def jobs(a, b):
    """(nights the WhatsApp check finished OK, mornings the To message list posted) between dates a..b."""
    night, morning = set(), set()
    for r in _jsonl(BOARD):
        t = datetime.datetime.fromtimestamp(r.get("t", 0))
        if not (a <= t.date() <= b) or r.get("agent") != "follow-up" or r.get("kind") != "done":
            continue
        low = r.get("what", "").lower()
        if t.hour < 8 and "whatsapp" in low and "not opened" not in low and "couldn't" not in low:
            night.add(t.date())
        if t.hour < 12 and "to message" in low and "not sent" not in low:
            morning.add(t.date())
    d = a                                   # the daily list also leaves Drafts/Reminders/reminders-<date>.html
    while d <= b:
        if os.path.exists(os.path.join(ROOT, "Drafts", "Reminders", f"reminders-{d}.html")):
            morning.add(d)
        d += datetime.timedelta(1)
    return len(night), len(morning)


def drafts(a, b):
    try:
        import draft_learn as dl
        rows = [r for r in _jsonl(dl.LOG) if str(a) <= str(r.get("date", ""))[:10] <= str(b)]
        return collections.Counter(dl.kind(r) for r in rows)
    except Exception:
        return collections.Counter()


def caught(a, b):
    """Problems the draft check found on the first run of each day and how many were still there at the end."""
    by_day = collections.defaultdict(list)
    for r in _jsonl(os.path.join(FU, "draft-check.jsonl")):
        if str(a) <= r.get("date", "") <= str(b):
            by_day[r["date"]].append(r)
    found = sum(max(x["fail"] for x in rs) for rs in by_day.values())
    left = sum(rs[-1]["fail"] for rs in by_day.values())
    return found, left, len(by_day)


def numbers(a, b):
    try:
        rows = [r for r in csv.DictReader(open(os.path.join(FU, "number-check.csv"), encoding="utf-8"))
                if str(a) <= r["date"] <= str(b)]
    except FileNotFoundError:
        return 0, 0
    return len(rows), sum(r["result"] in ("other", "none") for r in rows)


def lines(today=None):
    today = today or datetime.date.today()
    a, b = today - datetime.timedelta(6), today
    L = ["<b>🧾 PA report card</b> (how your assistant did)"]
    k = drafts(a, b)
    if sum(k.values()):
        L.append(f"• 📝 Drafts you sent: {k.get('as-is', 0)} as written · {k.get('light edit', 0)} lightly edited · "
                 f"{k.get('rewrote', 0)} rewritten")
    n, m = jobs(a, b)
    days = (b - a).days + 1
    bits = []
    if C.CFG.get("whatsapp", {}).get("enabled"):
        bits.append(f"nightly WhatsApp check {n}/{days} nights")
    bits.append(f"To message list {m}/{days} mornings")
    L.append("• ⚙️ Jobs: " + " · ".join(bits))
    found, left, ran = caught(a, b)
    checked, flagged = numbers(a, b)
    bits = []
    if ran:
        bits.append(f"{found} draft mistake{'s' * (found != 1)} fixed before posting" + (f" ({left} slipped through)" if left else ""))
    if checked:
        bits.append(f"{checked} numbers checked, {flagged} flagged")
    if bits:
        L.append("• 🔎 " + " · ".join(bits))
    return L


if __name__ == "__main__":
    a = sys.argv[1:]
    day = datetime.date.fromisoformat(a[a.index("--day") + 1]) if "--day" in a else None
    print("\n".join(lines(day)))
