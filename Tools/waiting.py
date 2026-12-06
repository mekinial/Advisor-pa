"""Who is waiting on your reply, and for how long (1.6.0: a client's question can sit unseen for days).

The nightly WhatsApp check turns chats that need your reply into "Your turn: ..." lines on the To message list and
saves a note with "(last message: them on YYYY-MM-DD)". This adds the wait: days since THEIR last message, oldest
first. The morning brief puts anyone waiting 1+ day at the top: "⏰ Waiting on your reply: Alex 2d (pickup tmr?)".

  ./pa waiting            everyone waiting, oldest first
  ./pa waiting --brief    one line for the morning brief (1+ day, max 5), or nothing
Reads only.
"""
import os, re, sys, glob, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOTES = os.path.join(ROOT, "Drafts", "WhatsApp Notes")
sys.path.insert(0, os.path.join(ROOT, "Tools"))
import todo_list as td  # noqa: E402

LAST = re.compile(r"\(last message: (them|me)(?: on (20\d\d-\d\d-\d\d))?", re.I)


def last_from_notes(name):
    """(who, date) of the newest note line for this person, or (None, None)."""
    words = [w for w in re.findall(r"[a-z]+", name.lower()) if len(w) > 1]
    best = (None, None, "")
    for f in glob.glob(os.path.join(NOTES, "*.md")):
        base = os.path.basename(f)[:-3].lower()
        bw = set(re.findall(r"[a-z]+", base))
        if not bw or not (bw <= set(words) or sum(w in bw for w in words) >= min(2, len(words))):
            continue
        for line in open(f, encoding="utf-8"):
            m = LAST.search(line)
            noted = line[2:12]
            if m and noted >= best[2]:
                best = (m.group(1).lower(), m.group(2) or noted, noted)
    return best[0], best[1]


def waiting():
    st = td.load()
    today = datetime.date.today()
    seen = {}
    for it in st["items"].values():
        if it.get("status") != "open" or it.get("show_from", "") > str(today):
            continue
        d = str(it.get("detail", ""))
        if not (d.startswith("Your turn") or d.lower().startswith("reply")):
            continue
        who = td._who(it)
        last, date = last_from_notes(it["name"])
        if last == "me":           # a newer note says you answered: the line is stale, the nightly run closes it
            continue
        since = date or it.get("show_from") or it.get("added")
        try:
            days = (today - datetime.date.fromisoformat(since)).days
        except (TypeError, ValueError):
            continue
        if days > 30:              # months-old scan lines are check-ins, not waits
            continue
        what = re.sub(r"^(Your turn|Reply)\s*:?\s*", "", d, flags=re.I)
        if who not in seen or days > seen[who][0]:
            seen[who] = (days, it.get("label") or who.title(), what)
    return sorted(seen.values(), reverse=True)


def main():
    rows = waiting()
    if "--brief" in sys.argv:
        old = [r for r in rows if r[0] >= 1][:5]
        if old:
            short = lambda w: w if len(w) <= 40 else w[:40].rsplit(" ", 1)[0] + "…"
            print("⏰ Waiting on your reply: " + ", ".join(f"{lab} {d}d ({short(w)})" for d, lab, w in old))
        return
    if not rows:
        print("No one is waiting on your reply.")
    for d, lab, w in rows:
        print(f"{d:>3}d  {lab}: {w}")


if __name__ == "__main__":
    main()
