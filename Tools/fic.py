"""The adviser's own FIC (Financial Inventory Check) sheets: setup, find one, plan a new client's copy (1.8.0).
Reads and writes only files on this computer; the PA does the Google Sheets part with the connector.

  ./pa fic setup                          what is set up and what to ask for next (makes Data/My Setup/ the first time)
  ./pa fic master "<sheet link>"          remember their blank master FIC
  ./pa fic example "<sheet link>"         remember a finished FIC they are happy with
  ./pa fic folder "<Drive folder link>"   remember their clients folder
  ./pa fic check <headings.json>          does their sheet match the layout? file = the headings row as a list, from column A
  ./pa fic find "<name>"                  the client's FIC link
  ./pa fic add "<name>" "<sheet link>"    remember a client's FIC
  ./pa fic new "<full name>" <out.json>   what to clear and fill in a fresh copy (--blank = a lead with no policies)

out.json holds policy numbers and contact details: keep it out of chat, delete it after use.
"""
import datetime, json, os, re, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pa_config as C

HOME = os.path.join(C.ROOT, "Data", "My Setup")
LAYOUT, INDEX, MINE, RULES = (os.path.join(HOME, f) for f in ("fic-layout.json", "fic-index.txt", "fic-setup.json", "fic-rules.md"))
STANDARD = os.path.join(C.ROOT, ".claude", "skills", "fic-sheets", "assets", "layout-v3.json")
FREQ = {"monthly": 12, "quarterly": 4, "half yearly": 2, "half-yearly": 2, "yearly": 1, "annually": 1}
# Only what the plan's own name makes clear. Anything else stays blank and goes on the check list.
TYPES = [(r"supremehealth", "Hospital plan"), (r"totalcare", "Hospital plan rider"), (r"careshield|eldershield", "Long-term care"),
         (r"protector active|(golden|junior|personal) protector|essential protector|accidentcare|pacare", "Personal accident"),
         (r"(life|wealth|invest|flexi) advantage|smart (invest|protect)|greatlink", "Investment-linked"),
         (r"critical care|critical protector", "Critical illness"), (r"^dps\b|dependants|\bterm\b", "Term")]
toks = lambda s: set(re.findall(r"[a-z0-9]+", str(s or "").lower()))


def jload(p, default=None):
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default


def jsave(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(d, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def gid(s):
    m = re.search(r"/(?:d|folders)/([\w-]{20,})", s) or re.fullmatch(r"([\w-]{20,})", s.strip())
    if not m:
        sys.exit("That is not a Google Sheet or Drive folder link.")
    return m[1]


def index():
    return [l.strip().rsplit("|", 1) for l in open(INDEX, encoding="utf-8") if "|" in l and l[0] != "#"] if os.path.exists(INDEX) else []


def setup():
    os.makedirs(HOME, exist_ok=True)
    if not os.path.exists(LAYOUT):
        shutil.copy(STANDARD, LAYOUT)
    if not os.path.exists(RULES):
        open(RULES, "w", encoding="utf-8").write("# My FIC rules (the PA reads this before filling; yours win over the kit's)\n\n")
    m = jload(MINE, {})
    n, rules = len(index()), sum(l.startswith("- ") for l in open(RULES, encoding="utf-8"))
    steps = [("1. Blank master FIC", m.get("master"), 'ask for the link to the blank FIC they copy for each client → ./pa fic master "<link>"'),
             ("2. Layout checked", m.get("checked"), "read the headings row of its policies tab, save it as a list → ./pa fic check <file>"),
             ("3. One finished FIC", m.get("example"), 'ask for a client FIC they are happy with, compare it with the rules → ./pa fic example "<link>"'),
             ("4. Clients folder", m.get("folder"), 'ask where client files live in Drive → ./pa fic folder "<link>"'),
             ("5. Their client FICs", n and f"{n} saved", "search Drive for their FICs, show the list, add the ones they confirm → ./pa fic add"),
             ("6. Their own rules", rules and f"{rules} rules", "ask the questions in the fic-sheets skill, write one line each in Data/My Setup/fic-rules.md")]
    done = sum(bool(v) for _, v, _ in steps)
    print(f"FIC setup: {done} of {len(steps)} done")
    for name, v, todo in steps:
        print(("✅ " if v else "○ ") + name + ("" if v else f": {todo}"))


def check(f):
    L, row = jload(LAYOUT) or jload(STANDARD), jload(f)
    while isinstance(row, list) and row and isinstance(row[0], list):
        row = row[0]
    if not isinstance(row, list):
        sys.exit("The file must be a JSON list: the headings row, starting at column A.")
    num = lambda s: sum((ord(x) - 64) * 26 ** i for i, x in enumerate(reversed(s)))
    clean = [" ".join(str(x or "").lower().split()) for x in row]
    bad = []
    for key, (col, word) in L["policies"]["columns"].items():
        got = clean[num(col) - 1] if num(col) <= len(clean) else ""
        if word not in got:
            near = [let(i + 1) for i, h in enumerate(clean) if word in h]
            bad.append(f"{key}: expected \"{word}\" in column {col}, found \"{got or 'nothing'}\"" + (f" (maybe column {', '.join(near)})" if near else ""))
    m = jload(MINE, {})
    m["checked"] = "" if bad else str(datetime.date.today())
    jsave(MINE, m)
    if bad:
        print("Does not match yet. Fix Data/My Setup/fic-layout.json (or remove columns they don't have), then check again:\n- " + "\n- ".join(bad))
        sys.exit(1)
    print(f"Layout matches: all {len(L['policies']['columns'])} columns are where the PA expects them ✅")


def let(n):
    s = ""
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def grouped(up):
    """Single cells -> the fewest ranges (neighbours in a row, then equal rows under each other)."""
    num = lambda s: sum((ord(x) - 64) * 26 ** i for i, x in enumerate(reversed(s)))
    cells = {}
    for rng, v in up:
        sh, c = rng.rsplit("!", 1)
        m = re.fullmatch(r"([A-Z]+)(\d+)", c)
        cells[(sh, int(m[2]), num(m[1]))] = v
    runs = []
    for sh, r, c in sorted(cells):
        if runs and runs[-1][:2] == [sh, r] and runs[-1][3] == c - 1:
            runs[-1][3] = c
            runs[-1][4][0].append(cells[(sh, r, c)])
        else:
            runs.append([sh, r, c, c, [[cells[(sh, r, c)]]]])
    out = []
    for sh, r, a, b, v in sorted(runs, key=lambda x: (x[0], x[2], x[3], x[1])):
        p = out[-1] if out else None
        if p and p[0] == sh and p[2:4] == [a, b] and p[1] + len(p[4]) == r:
            p[4] += v
        else:
            out.append([sh, r, a, b, v])
    return [{"range": f"{sh}!{let(a)}{r}:{let(b)}{r + len(v) - 1}", "values": v} for sh, r, a, b, v in out]


def day(v):
    return v.strftime("%d %b %Y").lstrip("0") if isinstance(v, datetime.datetime) and v.year < 9999 else ""


def payer(m):
    m = str(m or "")
    return "MediSave" if m.startswith("MediSave") else "CPF OA" if m.startswith("CPF") else "SRS" if m == "SRS" else "Self"


def kind(r):
    if r.get("Fund value"):
        return "Investment-linked"
    return next((t for rx, t in TYPES if re.search(rx, str(r["Product name"]).lower())), "")


def new(name, out, blank):
    L = jload(LAYOUT) or jload(STANDARD)
    if not jload(MINE, {}).get("checked"):
        sys.exit("The layout has not been checked against their own FIC yet: ./pa fic setup (step 2).")
    p, up, todo = L["policies"], [], []
    sheet = "'" + p["sheet"].replace("'", "''") + "'"
    put = lambda rng, v: up.append((rng, v)) if rng and v not in (None, "") else None

    def cell(key, n, v):
        if key in p["columns"]:
            put(f"{sheet}!{p['columns'][key][0]}{n}", v)

    def set_type(n, t):  # every row gets its own type, so nothing is left over from the sample client
        cell("type", n, p["type_formula"].replace("{n}", str(n)).replace("{t}", t) if p.get("type_formula") else t)

    who, live, extra = L["client"], [], 0
    put(who.get("name"), name)
    if blank:
        todo.append("no policies used: fill everything from the fact-find")
    else:
        from openpyxl import load_workbook
        wb = load_workbook(C.POLICIES_XLSX, read_only=True, data_only=True)

        def rows(s):
            it = wb[s].iter_rows(values_only=True)
            h = next(it)
            return [dict(zip(h, r)) for r in it if r and r[0]]
        same = lambda x: toks(x) == toks(name)
        mine = [r for r in rows("All Policies") if same(r["Policyholder"])]
        if not mine:
            sys.exit(f"No policies owned by \"{name}\" (use the full name as in the policies file, or --blank).")
        c = next((r for r in rows("Contacts") if same(r["Policyholder"])), {})
        dob = next((r["LA1 Date of birth"] for r in mine if same(r["LA1 name"]) and r.get("LA1 Date of birth")), None) or c.get("Birth date")
        put(who.get("dob"), day(dob))
        put(who.get("email"), c.get("Email"))
        put(who.get("mobile"), c.get("Mobile") and "'" + str(c["Mobile"]))
        put(who.get("address"), c.get("Address"))
        if not day(dob):
            todo.append("date of birth missing")
        live = sorted((r for r in mine if r["Status"] == "Inforce"), key=lambda r: (not same(r["LA1 name"] or name), str(r["LA1 name"])))
        for i, r in enumerate(live):
            n = p["first_row"] + i
            f, prem, m = str(r.get("Premium frequency") or "").strip(), r.get("Next premium"), r.get("Payment method")
            own = same(r["LA1 name"] or name)
            label = r["Product name"] + ("" if own else f" ({r['LA1 name']})")
            cell("company", n, r.get("Company") or "Great Eastern")
            cell("plan", n, r["Product name"])
            cell("start_text", n, day(r.get("Issue date")) and "'" + day(r["Issue date"]))
            cell("start", n, day(r.get("Issue date")))
            cell("number", n, r.get("Policy no.") and "'" + str(r["Policy no."]))
            cell("payment", n, ", ".join(x for x in (f, m) if x))
            cell("paid_by", n, m and payer(m))
            cell("status", n, "In force")
            if f.lower() == "single":
                todo.append(f"{label}: single premium, leave the yearly premium empty and note the one-off amount")
            elif isinstance(prem, (int, float)) and f.lower() in FREQ:
                cell("premium_year", n, round(prem * FREQ[f.lower()], 2))
            else:
                todo.append(f"{label}: premium not in the policies file")
            cell("value", n, r.get("Fund value") or r.get("Cash value"))
            if r.get("Fund value"):
                cell("value_date", n, day(r.get("Fund value date")))
            t = kind(r)
            set_type(n, t)
            if not t:
                todo.append(f"{label}: plan type not clear from its name, set it by hand")
            if not own:
                if p.get("life_assured_column"):
                    put(f"{sheet}!{p['life_assured_column']}{n}", r["LA1 name"])
                todo.append(f"{label}: covers someone else, add them to the family table")
            if r.get("Policy sum assured"):
                todo.append(f"{label}: sum assured ${r['Policy sum assured']:,.0f}, put it in the right cover box")
        ended = [r["Product name"] for r in mine if r["Status"] != "Inforce"]
        if ended:
            todo.append(f"{len(ended)} ended policies left out: " + "; ".join(ended))
        extra = max(0, len(live) - p["rows"])
    for n in range(p["first_row"] + len(live), p["first_row"] + p["rows"]):
        if p.get("type_formula"):
            set_type(n, "")
    last = p["first_row"] + p["rows"]
    d = {"clear": L["clear"], "insert_rows": extra, "insert_above_row": last, "updates": grouped(up), "check": todo}
    json.dump(d, open(out, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"{len(d['clear'])} sample ranges to clear, {extra} rows to insert above row {last}, {len(d['updates'])} ranges to fill → {out}")
    print("To check by hand:\n- " + "\n- ".join(todo) if todo else "Nothing to check by hand.")


def main():
    a = [x for x in sys.argv[1:] if x != "--blank"]
    cmd = a[0] if a else ""
    if cmd == "setup":
        setup()
    elif cmd in ("master", "folder", "example") and len(a) == 2:
        m = jload(MINE, {})
        m[cmd] = gid(a[1])
        if cmd == "master":
            m["checked"] = ""  # a new master must be checked again
        jsave(MINE, m)
        print(f"Saved the {cmd}.")
    elif cmd == "check" and len(a) == 2:
        check(a[1])
    elif cmd == "find" and len(a) > 1:
        q = toks(" ".join(a[1:]))
        hits = [r for r in index() if q <= toks(r[0])]
        for n, i in hits:
            print(f"{n}  https://docs.google.com/spreadsheets/d/{i}/edit")
        if not hits:
            sys.exit("Not in the list yet. Search Drive for the name, then ./pa fic add")
    elif cmd == "add" and len(a) == 3:
        i = gid(a[2])
        if any(r[1] == i for r in index()):
            sys.exit("Already in the list.")
        os.makedirs(HOME, exist_ok=True)
        open(INDEX, "a", encoding="utf-8").write(f"{a[1]}|{i}\n")
        print("Added", a[1])
    elif cmd == "new" and len(a) == 3:
        new(a[1], a[2], "--blank" in sys.argv)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
