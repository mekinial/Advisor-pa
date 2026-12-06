"""Draft checker (1.6.0): rule checks on the day's To message list BEFORE it posts.

The daily To message task runs this before posting, and the nightly WhatsApp check runs it after drafting. Anything
marked FAIL is fixed (`./pa todo_list redraft "<name>" "<new message>"`) and the check is run again; WARN lines are
for the job to look at, not for the adviser.

  ./pa draft_check [--day YYYY-MM-DD] [--json] [--all] [--log <job>]
      --all   also check items that start later (not only the ones showing on that day)
      --log   add one line per run to Drafts/Follow-ups/draft-check.jsonl (the Sunday PA report card counts it)
Exit 1 when anything FAILs. Reads only: never changes the list.

FAIL
  past-date     a date in the draft that is already over ("Sun 29 Nov" on 5 Dec)
  weekday       weekday and date don't match ("Mon 8 Dec" when 8 Dec is a Tue)
  slot          an offered time that clashes with busy.json (their calendar) or config.json schedule.blocks
  id-number     looks like an NRIC/FIN or a policy/account number (9+ digits)
  household     two people of one confirmed household both get a message that day (one per household, to the
                person who handles the insurance; ./pa households)
  same-text     the same draft for two different people (copy-paste)
WARN
  stale-word    "today / tomorrow / tonight / yesterday / later" in a draft written on an earlier day
  name          the greeting's name isn't part of the person's name or label (nickname? wrong person?)
  number        an 8-digit number (phone?) in the draft
  no-meetings   a time offered on a weekday with no meeting times in config.json schedule.candidates
"""
import os, re, sys, json, copy, datetime, urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "Tools"))
import todo_list as td  # noqa: E402
import slots  # noqa: E402

CHECK_LOG = os.path.join(ROOT, "Drafts", "Follow-ups", "draft-check.jsonl")
WD = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
MON = ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"]
WD_RE = r"(mon|tue|tues|wed|thu|thur|thurs|fri|sat|sun)(?:day|nesday|rsday|urday|sday)?\.?"
MON_RE = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?"
DATE = re.compile(rf"(?:\b{WD_RE},?\s*\(?)?\b(\d{{1,2}})(?:st|nd|rd|th)?\)?(?:\s+{MON_RE})?", re.I)
TIME = re.compile(r"\b(\d{1,2})(?:[:.](\d{2}))?\s*(am|pm)\b|\b(noon|midday)\b", re.I)
WD_ONLY = re.compile(rf"\b{WD_RE}\b", re.I)
STALE = re.compile(r"\b(today|tonight|tomorrow|tmr|tmrw|yesterday|last night|this morning|this afternoon|"
                   r"this evening|later today|just now)\b", re.I)
NRIC = re.compile(r"\b[STFGM]\d{7}[A-Z]\b", re.I)
LONGNUM = re.compile(r"(?<![\d.])\d{9,}(?![\d.])")
NUM8 = re.compile(r"(?<![\d.])(?:\+?65\s?)?[689]\d{3}\s?\d{4}(?![\d.])")
GREET = re.compile(r"^\s*(?:hi|hey|hello|dear|morning|good (?:morning|afternoon|evening)|happy \w+),?\s+([A-Za-z][A-Za-z'-]+)", re.I)
NOT_NAMES = {"there", "all", "guys", "everyone", "bro", "sis", "dear", "both", "friend", "new", "christmas",
             "birthday", "monday", "friday"}


def draft_text(it):
    d = it.get("draft") or ""
    if not d and "text=" in str(it.get("url", "")):
        d = urllib.parse.unquote(str(it["url"]).split("text=", 1)[1])
    return d


def _year(day, mon, dd):
    try:
        dt = datetime.date(day.year, mon, dd)
    except ValueError:
        return None
    if (dt - day).days < -120:      # "5 Jan" written in December = next year
        try:
            dt = dt.replace(year=day.year + 1)
        except ValueError:
            return None
    return dt


def _wd(s):
    return WD.index(s.lower()[:3]) if s else None


def _mon(s):
    return MON.index(s.lower()[:3]) + 1 if s else None


def dates_in(text, day):
    """[(date or None, weekday or None, end_pos, raw)] for every date mention. "Mon 7 or Wed 9 Dec" borrows the month."""
    out = []
    for m in DATE.finditer(text):
        wd, dd, mon = m.group(1), int(m.group(2)), m.group(3)
        if not wd and not mon:
            continue                                   # a bare number is not a date
        if not mon:                                    # borrow the next month word within 25 chars
            nxt = re.search(MON_RE, text[m.end():m.end() + 25], re.I)
            if not nxt:
                continue
            mon = nxt.group(1)
        if not 1 <= dd <= 31:
            continue
        out.append((_year(day, _mon(mon), dd), _wd(wd), m.end(), m.group(0).strip()))
    return out


def times_near(text, pos, span=30):
    """Times (HH, MM) right after a date mention ("Sun 6 Dec, 2pm" / "Thu 10 Dec at 7.30pm or 8pm")."""
    seg = text[pos:pos + span]
    for stop in DATE.finditer(seg):                  # stop at the next date ("2pm or Sun 6 Dec 11am")
        if (stop.group(1) or stop.group(3)) and stop.start() > 0:
            seg = seg[:stop.start()]
            break
    out = []
    for t in TIME.finditer(seg):
        if t.group(4):
            out.append((12, 0)); continue
        h, mm, ap = int(t.group(1)), int(t.group(2) or 0), t.group(3).lower()
        if h > 12:
            continue
        h = h % 12 + (12 if ap == "pm" else 0)
        out.append((h, mm))
    return out


def rule_clash(dt, h, mm, busy):
    """Why this start time breaks their weekly blocks (config.json schedule.blocks) or calendar, or ''."""
    s = datetime.datetime.combine(dt, datetime.time(h, mm))
    e = s + slots.LEN
    wd = dt.weekday()
    for a, b in slots.RULE_BLOCKS.get(wd, []):
        bs, be = slots._t(dt, a), slots._t(dt, b)
        if s < be and e > bs:
            return f"blocked {WD[wd].title()} {a}-{b} (config.json schedule.blocks)"
    for bs, be, title in busy:
        if s < be and e > bs and bs.date() == dt:
            return f"calendar: {title} {bs:%H:%M}-{be:%H:%M}"
    return ""


_HH = []


def _households():
    """Confirmed households, or [] if the households file isn't there yet."""
    if not _HH:
        try:
            import households as hh
            _HH.append(hh.load()["households"])
        except Exception:
            _HH.append([])
    return _HH[0]


def hh_words(name):
    """Name words of everyone in this person's confirmed household (the handler may be greeted instead)."""
    try:
        import households as hh
        for h in _households():
            if any(hh.same(name, m) for m in h["members"]):
                return set(re.findall(r"[a-z]+", " ".join(h["members"] + [h.get("handler", "")]).lower()))
    except Exception:
        pass
    return set()


def load_busy():
    out = []
    try:
        for e in json.load(open(slots.BUSY, encoding="utf-8")):
            out.append((datetime.datetime.fromisoformat(e["start"]), datetime.datetime.fromisoformat(e["end"]),
                        e.get("title", "busy")))
    except (FileNotFoundError, ValueError, KeyError):
        pass
    return out


def check(day=None, all_items=False):
    day = day or td.today()
    st = copy.deepcopy(td.load())                     # due_today may expire items: work on a copy, never save
    if all_items:
        keys = [k for k, it in st["items"].items() if it["status"] == "open"]
    else:
        new, old = td.due_today(st, day)
        keys = new + old
    busy = load_busy()
    probs = []

    def add(level, kind, k, it, msg):
        probs.append({"level": level, "kind": kind, "key": k, "who": it.get("label") or td._who(it).title(),
                      "msg": msg})

    def offered(k, it, dt, h, mm, raw, cal):
        why = rule_clash(dt, h, mm, cal)
        if why:
            add("FAIL", "slot", k, it, f'{raw} {h:02d}:{mm:02d} offered, but {why}')
        elif not slots.CANDIDATES.get(dt.weekday()):
            add("WARN", "no-meetings", k, it, f'{raw} {h:02d}:{mm:02d}: no meeting times set for {WD[dt.weekday()].title()}')

    texts = {}
    for k in keys:
        it = st["items"][k]
        d = draft_text(it)
        if not d:
            continue
        texts.setdefault(" ".join(d.lower().split()), []).append((k, it))
        # dates, weekdays, offered times
        found = dates_in(d, day)
        for i, (dt, wd, end, raw) in enumerate(found):
            tms = times_near(d, end)
            j = i
            while not tms and j + 1 < len(found) and d.find(found[j + 1][3], found[j][2]) - found[j][2] <= 8:
                j += 1                                   # "Mon 7 or Wed 9 Dec, 12.30pm": 12.30pm on both days
                tms = times_near(d, found[j][2])
            if dt is None:
                add("FAIL", "past-date", k, it, f'"{raw}" is not a real date'); continue
            if dt < day:
                add("FAIL", "past-date", k, it, f'"{raw}" is already over ({dt:%a %d %b})')
            if wd is not None and wd != dt.weekday():
                add("FAIL", "weekday", k, it, f'"{raw}": {dt:%d %b} is a {dt:%A}')
            for h, mm in tms:
                offered(k, it, dt, h, mm, f"{dt:%a %d %b}", busy)
        # weekday + time with no date ("Tue 2pm"): weekly blocks only
        dated = {m.start() for m in DATE.finditer(d) if m.group(3) or re.search(MON_RE, d[m.end():m.end() + 25], re.I)}
        for m in WD_ONLY.finditer(d):
            if m.start() in dated or any(abs(m.start() - p) < 3 for p in dated):
                continue
            nxt = d[m.end():m.end() + 14]
            if re.match(r",?\s*\(?\d", nxt) and not re.match(r",?\s*(?:at\s+)?\d{1,2}(?:[:.]\d{2})?\s*(?:am|pm)", nxt, re.I):
                continue                                 # "Tue 8 Dec" is a date (checked above); "Tue 3pm" is not
            wd = _wd(m.group(1))
            dt = day + datetime.timedelta((wd - day.weekday()) % 7 or 7)
            for h, mm in times_near(d, m.end(), 15):
                offered(k, it, dt, h, mm, f'"{m.group(0)}"', [])
        # stale relative words
        written = it.get("checked") or it.get("show_from") or it.get("added")
        if written and written < str(day):
            w = STALE.search(d)
            if w:
                add("WARN", "stale-word", k, it, f'"{w.group(0)}" in a draft last checked {written}')
        # ID / account numbers
        if NRIC.search(d) or LONGNUM.search(d):
            add("FAIL", "id-number", k, it, "looks like an NRIC or policy/account number: take it out")
        elif NUM8.search(d):
            add("WARN", "number", k, it, "8-digit number in the draft (phone?)")
        # greeting name
        g = GREET.match(d)
        if g:
            nm = g.group(1).lower()
            words = set(re.findall(r"[a-z]+", (str(it.get("name", "")) + " " + str(it.get("label", ""))).lower()))
            words |= hh_words(it["name"])                # a plan handled by a spouse: the handler is greeted
            if nm not in words and nm not in NOT_NAMES:
                add("WARN", "name", k, it, f'greets "{g.group(1)}"')
    # same text for two people
    for txt, rows in texts.items():
        whos = {td._who(it) for _, it in rows}
        if len(whos) > 1 and len(txt) > 40:
            for k, it in rows:
                add("FAIL", "same-text", k, it, "same draft as " + ", ".join(sorted(w.title() for w in whos - {td._who(it)})))
    # one message per household
    try:
        import households as hh
        drafted = [(k, st["items"][k]) for k in keys if draft_text(st["items"][k])]
        for h in _households():
            inside = [(k, it) for k, it in drafted if any(hh.same(it["name"], m) for m in h["members"])]
            if len({td._who(it) for _, it in inside}) > 1:
                names = " + ".join(sorted({(it.get("label") or td._who(it).title()) for _, it in inside}))
                to = h.get("handler", "").title() or "one of them"
                for k, it in inside:
                    add("FAIL", "household", k, it, f"one household ({names}): one message today, to {to}")
    except Exception as e:  # households tool broken: skip this check, but say so
        probs.append({"level": "WARN", "kind": "household", "key": "", "who": "", "msg": f"household check skipped: {e}"})
    return probs, len(keys)


def main():
    a = sys.argv[1:]
    day = datetime.date.fromisoformat(a[a.index("--day") + 1]) if "--day" in a else None
    probs, n = check(day, "--all" in a)
    fails = [p for p in probs if p["level"] == "FAIL"]
    if "--log" in a:
        i = a.index("--log")
        job = a[i + 1] if i + 1 < len(a) and not a[i + 1].startswith("--") else "manual"
        os.makedirs(os.path.dirname(CHECK_LOG), exist_ok=True)
        with open(CHECK_LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps({"date": str(day or td.today()), "time": datetime.datetime.now().strftime("%H:%M"),
                                "job": job, "items": n, "fail": len(fails), "warn": len(probs) - len(fails),
                                "kinds": sorted({p["kind"] for p in fails})}) + "\n")
    if "--json" in a:
        print(json.dumps({"checked": n, "fail": len(fails), "warn": len(probs) - len(fails), "problems": probs},
                         ensure_ascii=False, indent=1))
    else:
        if not probs:
            print(f"Draft check: {n} items, all clear ✅")
        else:
            print(f"Draft check: {n} items, {len(fails)} FAIL, {len(probs) - len(fails)} WARN")
            for p in sorted(probs, key=lambda p: (p["level"] != "FAIL", p["who"])):
                print(f"  {p['level']:4} {p['kind']:<11} {p['who']}: {p['msg']}  [{p['key']}]")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
