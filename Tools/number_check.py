"""Contact number check (1.6.0). Catches wrong or shared numbers BEFORE a reminder goes to the wrong person
(e.g. two clients with the same mobile in the Contacts sheet: the second one's intro lands in the first one's chat).

  ./pa number_check shared
      numbers that two different people share in the Contacts sheet (a couple sharing a phone, or a wrong number).
      Confirmed households with a handler (./pa households) are expected and not listed
  ./pa number_check next [--n 10]
      who the nightly run should check: people with a reminder in the next 21 days first, then everyone else
      not checked in the last 180 days. Prints name, number and the WhatsApp Web link that opens their chat
  ./pa number_check result "<name>" ok|other|unsaved|none ["<what WhatsApp shows>"]
      ok = the chat header is this person (any nickname) · other = it is someone else · unsaved = only the number
      shows (not saved in your phone) · none = not on WhatsApp. other/none add a "⚠️ Check number" line to the
      To message list so you fix the file (the PA never edits the policies file)
  ./pa number_check flags      numbers still flagged (other / none / shared)

How the nightly run checks a number (only with config.json whatsapp.read_chats on): open
https://web.whatsapp.com/send?phone=<digits> in the WhatsApp Web tab (no text, nothing typed, nothing sent), wait
for the chat to load, read the chat header name, then record it.
Log: Drafts/Follow-ups/number-check.csv. Reads the policies file only; never changes it.
"""
import os, sys, csv, re, datetime, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "Drafts", "Follow-ups", "number-check.csv")
sys.path.insert(0, os.path.join(ROOT, "Tools"))
import todo_list as td  # noqa: E402

FIELDS = ["date", "name", "mobile", "result", "shows"]


def handled_by():
    """Client -> the household member who handles their insurance (their number may be on file on purpose)."""
    try:
        import households
        return households.handled_by()
    except Exception:
        return {}


def digits(m):
    return re.sub(r"\D", "", str(m or ""))


def people():
    """One row per person with a mobile (duplicate rows of the same person, e.g. spelling variants, collapse)."""
    out = {}
    for c in td.contacts():
        name = str(c.get("Policyholder") or "").strip()
        link = str(c.get("WhatsApp link") or "")
        m = digits(link.split("wa.me/", 1)[1]) if "wa.me/" in link else digits(c.get("Mobile"))
        if len(m) == 8:          # local number without the country code (Singapore)
            m = "65" + m
        if name and m:
            out.setdefault((name.upper(), m), {"name": name, "mobile": m, "call": c.get("Call them") or ""})
    return list(out.values())


def log_rows():
    try:
        return list(csv.DictReader(open(LOG, encoding="utf-8")))
    except FileNotFoundError:
        return []


def same_person(a, b):
    wa, wb = set(re.findall(r"[A-Z]+", a.upper())), set(re.findall(r"[A-Z]+", b.upper()))
    return len(wa & wb) >= 2 or wa <= wb or wb <= wa


def _norm(n):
    return " ".join(re.findall(r"[A-Z]+", str(n).upper()))


def shared():
    by = collections.defaultdict(list)
    for p in people():
        by[p["mobile"]].append(p["name"])
    hb = handled_by()   # a spouse handling the other's insurance shares their number on purpose
    out = []
    for m, names in by.items():
        uniq = []
        for n in names:
            if not any(same_person(n, u) for u in uniq):
                uniq.append(n)
        uniq = [n for n in uniq if not (_norm(n) in hb and any(same_person(hb[_norm(n)], u) for u in uniq))]
        if len(uniq) > 1:
            out.append((m, uniq))
    return out


def upcoming_names(days=21):
    st = td.load()
    soon = str(datetime.date.today() + datetime.timedelta(days=days))
    return {it["name"].upper() for it in st["items"].values()
            if it.get("status") == "open" and it.get("show_from", "") <= soon}


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cmd = a[0]
    if cmd == "shared":
        s = shared()
        if not s:
            print("No shared numbers.")
        for m, names in s:
            print(f"+{m}: " + " / ".join(names))
    elif cmd == "next":
        n = int(a[a.index("--n") + 1]) if "--n" in a else 10
        since = str(datetime.date.today() - datetime.timedelta(days=180))
        recent = {r["mobile"] for r in log_rows() if r["date"] >= since}
        soon = upcoming_names()
        todo = [p for p in people() if p["mobile"] not in recent]
        todo.sort(key=lambda p: (p["name"].upper() not in soon, p["name"]))
        if not todo:
            print("Everyone was checked in the last 180 days.")
        for p in todo[:n]:
            tag = " (reminder soon)" if p["name"].upper() in soon else ""
            print(f"{p['name']}{tag} | +{p['mobile']} | https://web.whatsapp.com/send?phone={p['mobile']}")
    elif cmd == "result":
        if len(a) < 3 or a[2] not in ("ok", "other", "unsaved", "none"):
            sys.exit('usage: result "<name>" ok|other|unsaved|none ["<what WhatsApp shows>"]')
        name, res, shows = a[1], a[2], (a[3] if len(a) > 3 else "")
        hits = [p for p in people() if all(w in p["name"].upper() for w in name.upper().split())]
        if len(hits) != 1:
            sys.exit(f"'{name}' matches {len(hits)} people in the Contacts sheet: use more of the name")
        p = hits[0]
        if res == "other" and _norm(p["name"]) in handled_by():   # the handler's chat shows: expected, not wrong
            res, shows = "ok", f"{shows} (handles {p['name'].title()}'s insurance)".strip()
        new = not os.path.exists(LOG)
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, FIELDS)
            if new:
                w.writeheader()
            w.writerow({"date": str(datetime.date.today()), "name": p["name"], "mobile": p["mobile"],
                        "result": res, "shows": shows})
        msg = f"Recorded {p['name']}: {res}"
        if res in ("other", "none"):
            what = (f"⚠️ Check number: WhatsApp shows it as '{shows}'" if res == "other"
                    else "⚠️ Check number: not on WhatsApp") + ". Fix it in the policies file before any reminder"
            st = td.load()
            key = f"F|{p['name'].lower()}|numcheck"
            if key not in st["items"]:
                td.register(st, key, "📌 Follow-ups", p["name"], p["call"] or p["name"].split()[0].title(), what,
                            "", "", datetime.date.today())
                td.save(st)
                msg += " → ⚠️ line added to the To message list"
        print(msg)
    elif cmd == "flags":
        latest = {}
        for r in log_rows():
            latest[r["mobile"]] = r
        bad = [r for r in latest.values() if r["result"] in ("other", "none")]
        for r in bad:
            print(f"{r['name']} (+{r['mobile']}): {r['result']} {r['shows']}".rstrip())
        sh = shared()
        for m, names in sh:
            print(f"shared +{m}: " + " / ".join(names))
        if not bad and not sh:
            print("No flagged numbers.")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
