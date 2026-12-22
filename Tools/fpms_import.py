"""Fill your client policies file from lists you saved from FPMS yourself (1.8.0).
The PA never opens FPMS: you copy or export the lists, save them in Data/FPMS, and this reads the files.

  ./pa fpms_import --columns [files]   which headings it recognises (no client data shown)
  ./pa fpms_import [files]             dry run: what would change, writes nothing
  ./pa fpms_import [files] --go        backs the workbook up, then writes it
  options: --book <xlsx> (try it on a copy)

Files: .xlsx .csv .tsv .txt (default: everything in Data/FPMS). Several lists are joined by policy number.
Your lists win for status, premium, due date, payment method and values. Sum assured and mobile are only filled when empty; if
yours differ they are listed. Unknown statuses are listed, never guessed. Nothing is ever deleted. Policy numbers are never shown.
Your own headings: Data/My Setup/fpms-columns.json, e.g. {"columns": {"due": ["Premium Due"]}, "statuses": {"premium holiday": "Inforce"}}
"""
import collections, csv, datetime as dt, glob, json, os, re, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pa_config as C

INBOX = os.path.join(C.ROOT, "Data", "FPMS")
MINE = os.path.join(C.ROOT, "Data", "My Setup", "fpms-columns.json")
HEAD = {  # what each column can be called in a saved list
    "number": ["policy no", "policy number", "policy no.", "contract no"], "owner": ["proposer", "policyholder", "policy holder", "policy owner", "owner"],
    "life": ["life assured", "life insured", "la1 name"], "plan": ["main benefit", "product name", "plan name", "plan", "product"],
    "status": ["policy status", "status"], "start": ["commencement date", "issue date", "inception date", "policy date"],
    "sum": ["sum assured", "policy sum assured"], "method": ["pay method", "payment method"],
    "due": ["next due date", "due date"], "premium": ["premium (incl gst if any)", "next premium", "premium", "next total installment premium"],
    "freq": ["premium frequency", "renewal payment frequency", "frequency", "payment frequency"],
    "fund": ["fund value", "account value", "total investment value/account value"], "cash": ["cash value", "surrender value", "net surrender value"],
    "paid": ["premiums paid", "total premiums paid"], "mobile": ["mobile", "mobile phone", "mobile no"], "email": ["email", "email address"],
    "address": ["address", "mailing address"]}
BOOK = {"status": "Status", "start": "Issue date", "sum": "Policy sum assured", "method": "Payment method", "due": "Next due date", "premium": "Next premium",
        "freq": "Premium frequency", "fund": "Fund value", "cash": "Cash value", "paid": "Premiums paid"}
KEEP = {"sum", "start"}  # yours stays when it differs
METHOD = {"cpf medisave fund": "MediSave", "cpf medisave": "MediSave", "cpf account": "CPF", "cpf oa fund": "CPF OA", "cpf sa fund": "CPF SA", "srs fund": "SRS",
          "cpf medisave and credit card": "MediSave + Credit Card", "cpf medisave and giro": "MediSave + GIRO"}
norm = lambda s: " ".join(str(s or "").replace("\xa0", " ").lower().split()).rstrip(".:*").strip()
name_key = lambda s: frozenset(re.findall(r"[a-z0-9]+", str(s or "").lower()))
mine = json.load(open(MINE, encoding="utf-8")) if os.path.exists(MINE) else {}
ALIAS = {norm(a): k for k, v in HEAD.items() for a in v}
for k, v in (mine.get("columns") or {}).items():
    if k not in HEAD:
        sys.exit(f"fpms-columns.json: \"{k}\" is not a column I know. Use one of: {', '.join(HEAD)}")
    ALIAS.update({norm(a): k for a in v})


def number(v):
    if isinstance(v, float) and v == int(v):
        v = int(v)
    return str(v or "").strip().lstrip("'")


def money(v):
    if isinstance(v, (int, float)):
        return round(float(v), 2)
    try:
        return round(float(re.sub(r"[,$\s]|SGD|S\$", "", str(v or ""))), 2)
    except ValueError:
        return None


def date(v):
    if isinstance(v, dt.datetime):
        return v
    for f in ("%d/%m/%Y", "%d-%m-%Y", "%d %b %Y", "%d-%b-%Y", "%Y-%m-%d", "%d %B %Y"):
        try:
            return dt.datetime.strptime(str(v or "").strip(), f)
        except ValueError:
            pass
    return None


def status(v):
    s = norm(v)
    own = {norm(a): b for a, b in (mine.get("statuses") or {}).items()}
    if s in own:
        return own[s]
    if "not in force" in s or "non-inforce" in s or "non inforce" in s:
        return None
    if "inforce" in s or "in force" in s or "in-force" in s or s in ("premium paying", "paid up", "paid-up"):
        return "Inforce"
    if "laps" in s:
        return "Lapsed"
    return "Terminated" if re.search(r"terminat|surrender|matur|cancel|declin|not taken|death claim|expired", s) else None


def tables(f):
    if f.lower().endswith(".xlsx"):
        from openpyxl import load_workbook
        wb = load_workbook(f, read_only=True, data_only=True)
        return [(ws.title, [list(r) for r in ws.iter_rows(values_only=True)]) for ws in wb]
    raw = open(f, "rb").read()
    for enc in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            text = raw.decode(enc)
            break
        except UnicodeError:
            continue
    return [("", list(csv.reader(text.splitlines(), delimiter="\t" if text.count("\t") > text.count(",") else ",")))]


def read(files):
    """-> records by policy number, and what was recognised in each file."""
    rec, seen = {}, []
    for f in files:
        for title, rows in tables(f):
            cols = None
            count = 0
            for r in rows:
                m = {i: ALIAS[norm(x)] for i, x in enumerate(r) if norm(x) in ALIAS}
                if "number" in m.values() and len(m) >= 3:  # a headings row (repeated on every pasted page)
                    if cols is None:
                        seen.append([os.path.basename(f) + (f" / {title}" if title else ""), {str(x).strip(): ALIAS.get(norm(x)) for x in r if norm(x)}, 0])
                    cols = {}
                    for i, k in m.items():
                        if k not in cols.values():
                            cols[i] = k
                    continue
                if not cols:
                    continue
                d = {k: r[i] for i, k in cols.items() if i < len(r) and r[i] not in (None, "")}
                n = number(d.get("number"))
                if not re.search(r"\d{4}", n):
                    continue
                count += 1
                x = rec.setdefault(n.lstrip("0"), {"number": n})
                x.update({k: v for k, v in d.items() if k != "number"})
                x["number"] = max(x["number"], n, key=len)  # Excel drops leading zeros: keep the fuller one
            if cols:
                seen[-1][2] = count
            elif any(any(r) for r in rows):
                seen.append([os.path.basename(f) + (f" / {title}" if title else ""), None, 0])
    return rec, seen


def main():
    a, go, book = sys.argv[1:], "--go" in sys.argv, C.POLICIES_XLSX
    if "--book" in a:
        i = a.index("--book")
        book = a[i + 1]
        del a[i:i + 2]
    bad = [x for x in a if x.startswith("--") and x not in ("--go", "--columns")]
    if bad:
        sys.exit(f"Unknown option {bad[0]}\n\n{__doc__}")
    files = [x for x in a if not x.startswith("--")] or sorted(f for e in ("xlsx", "csv", "tsv", "txt") for f in glob.glob(os.path.join(INBOX, "*." + e)) if not os.path.basename(f).startswith("~$"))
    if not files:
        os.makedirs(INBOX, exist_ok=True)
        sys.exit("No saved lists yet. Copy your policy list from FPMS into Excel, save it in Data/FPMS, then run this again.")
    rec, seen = read(files)
    for name, heads, n in seen:
        if heads is None:
            print(f"{name}: no headings row found (needs the policy number column and at least 2 others)")
        else:
            print(f"{name}: {n} rows · read: {', '.join(f'{h} → {k}' for h, k in heads.items() if k)}")
            if [h for h, k in heads.items() if not k]:
                print("   not used: " + ", ".join(h for h, k in heads.items() if not k))
    if "--columns" in a:
        return
    if not rec:
        sys.exit("No policies read, nothing written.")
    if go and os.path.exists(os.path.join(os.path.dirname(book), "~$" + os.path.basename(book))):
        sys.exit("The workbook is open in Excel: close it first (nothing written).")
    from openpyxl import load_workbook
    wb = load_workbook(book)
    ws, cs = wb["All Policies"], wb["Contacts"]

    def heads(s, need):
        h = {c.value: c.column for c in s[1] if c.value}
        for n in need:
            if n not in h:
                h[n] = max(h.values()) + 1
                s.cell(1, h[n]).value = n
        return h
    has = {k for r in rec.values() for k in r}
    H = heads(ws, [BOOK[k] for k in ("cash", "paid") if k in has])
    K = heads(cs, [n for k, n in (("email", "Email"), ("address", "Address")) if k in has])
    changed, notes = collections.Counter(), collections.defaultdict(list)

    def value(k, v):
        if k in ("sum", "premium", "fund", "cash", "paid"):
            return money(v)
        if k in ("start", "due"):
            return date(v)
        if k == "method":
            return METHOD.get(norm(v), str(v).strip())
        return str(v).strip()

    def fill(row, r, label):
        for k, col in BOOK.items():
            if k not in r:
                continue
            v = status(r[k]) if k == "status" else value(k, r[k])
            if v in (None, ""):
                notes["could not read (left as it was)"].append(f"{label}: {col} \"{r[k]}\"")
                continue
            c = ws.cell(row, H[col])
            old = c.value
            if old == v or (isinstance(old, (int, float)) and isinstance(v, float) and abs(old - v) < 0.005) or (isinstance(old, str) and str(old).strip().lower() == str(v).lower()):
                pass
            elif k in KEEP and old not in (None, ""):
                notes["differs, yours kept"].append(f"{label}: {col}")
                continue
            else:
                changed[col] += 1
                c.value = v
            if k == "fund" and "Fund value date" in H:
                ws.cell(row, H["Fund value date"]).value = dt.datetime.combine(dt.date.today(), dt.time())
    left = dict(rec)
    for row in range(2, ws.max_row + 1):
        n = number(ws.cell(row, H["Policy no."]).value).lstrip("0")
        if not n:
            continue
        label = f"{ws.cell(row, H['Policyholder']).value} | {ws.cell(row, H['Product name']).value}"
        r = left.pop(n, None)
        if r is None:
            if n not in rec:
                notes["in your file, not in these lists (left alone)"].append(label)
            continue
        fill(row, r, label)
    for r in left.values():
        if not r.get("owner") or not r.get("plan"):
            notes["new policy without an owner or plan name (not added)"].append(r.get("owner") or r.get("plan") or "one row")
            continue
        row = ws.max_row + 1
        for col, v in (("Policyholder", str(r["owner"]).strip()), ("Policy no.", r["number"]), ("Product name", str(r["plan"]).strip()),
                       ("LA1 name", str(r.get("life") or r["owner"]).strip()), ("Source", "FPMS")):
            ws.cell(row, H[col]).value = v
        ws.cell(row, H["Policy no."]).number_format = "@"
        before = changed.copy()
        fill(row, r, f"{r['owner']} | {r['plan']}")
        changed.clear()
        changed.update(before)
        notes["new policies added"].append(f"{r['owner']} | {r['plan']}")
    people = {name_key(cs.cell(row, 1).value): row for row in range(2, cs.max_row + 1) if cs.cell(row, 1).value}
    done = set()
    for r in rec.values():
        k = name_key(r.get("owner"))
        if not k:
            continue
        if k not in people:
            people[k] = cs.max_row + 1
            cs.cell(people[k], 1).value = str(r["owner"]).strip()
            notes["new people in Contacts (set Send reminders and Call them)"].append(str(r["owner"]).strip())
        for f, col in (("mobile", "Mobile"), ("email", "Email"), ("address", "Address")):
            if r.get(f) in (None, "") or (k, f) in done:
                continue
            done.add((k, f))
            c = cs.cell(people[k], K[col])
            v = number(r[f]) if f == "mobile" else str(r[f]).strip()
            digits = lambda x: re.sub(r"\D", "", number(x))[-8:]
            if c.value in (None, ""):
                c.value = v
                changed[col] += 1
            elif (digits(c.value) != digits(v)) if f == "mobile" else (norm(c.value) != norm(v)):
                notes["differs, yours kept"].append(f"{r['owner']}: {col}")
    print(f"\n{len(rec)} policies in the lists. Cells to fill or change: " + (", ".join(f"{k} {v}" for k, v in changed.items()) or "none"))
    for t, l in notes.items():
        l = list(dict.fromkeys(l))
        print(f"{t}: {len(l)}")
        for x in l[:15]:
            print("  -", x)
        if len(l) > 15:
            print(f"  … and {len(l) - 15} more")
    if not go:
        print("Dry run: nothing written. Add --go to write.")
        return
    keep = os.path.join(C.ROOT, "Drafts", "Pipeline backups")
    os.makedirs(keep, exist_ok=True)
    b = os.path.join(keep, f"Client Policies - before FPMS {dt.datetime.now():%Y-%m-%d %H%M%S}.xlsx")
    shutil.copy2(book, b)
    tmp = book + ".tmp.xlsx"
    wb.save(tmp)
    os.replace(tmp, book)
    print("Saved. Copy from before: " + b)


if __name__ == "__main__":
    main()
