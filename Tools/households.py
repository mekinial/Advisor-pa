"""Households (1.6.0): families treated as one.

Finds likely families in your files, you confirm them once, and then drafting treats them as one: one message per
household on a given day (to whoever handles the insurance), reviews suggested together, and a shared phone number
in the Contacts sheet is expected instead of flagged.

  ./pa households scan        likely households not yet confirmed or rejected, with the reason: a policy owned by
                              one and covering another (LA1/LA2), a shared mobile, a pipeline entry like "Amy & Ben".
                              Writes Drafts/Follow-ups/households-to-confirm.md
  ./pa households confirm "<name>" "<name>" [...] [--handler "<name>"] [--note "<few words>"]
  ./pa households reject "<name>" "<name>"      not a household: never suggested again
  ./pa households unsure "<name>" "<name>"      you don't know: not asked again either
  ./pa households show "<name>"                 their household (members, who handles it)
  ./pa households list
State: Drafts/Follow-ups/households.json. Reads the policies file and pipeline only; never changes them.
"""
import os, re, sys, csv, json, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "Drafts", "Follow-ups", "households.json")
OUT = os.path.join(ROOT, "Drafts", "Follow-ups", "households-to-confirm.md")
PIPE = os.path.join(ROOT, "Data", "pipeline.csv")
sys.path.insert(0, os.path.join(ROOT, "Tools"))
import pa_config as C  # noqa: E402

XLSX = C.POLICIES_XLSX


def load():
    try:
        s = json.load(open(STATE, encoding="utf-8"))
    except FileNotFoundError:
        s = {}
    s.setdefault("households", [])
    s.setdefault("rejected", [])
    s.setdefault("unsure", [])
    return s


def save(s):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    json.dump(s, open(STATE, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def norm(n):
    return " ".join(re.findall(r"[A-Z]+", str(n or "").upper()))


def same(a, b):
    wa, wb = set(norm(a).split()), set(norm(b).split())
    return bool(wa and wb) and (len(wa & wb) >= 2 or wa <= wb or wb <= wa)


def handled_by():
    """{member: handler} for confirmed households with a handler (e.g. one spouse handles both plans)."""
    out = {}
    for h in load()["households"]:
        if h.get("handler"):
            for m in h["members"]:
                if not same(m, h["handler"]):
                    out[norm(m)] = norm(h["handler"])
    return out


def known(s, a, b):
    for h in s["households"]:
        if any(same(a, m) for m in h["members"]) and any(same(b, m) for m in h["members"]):
            return True
    return any(any(same(a, x) for x in r) and any(same(b, x) for x in r) for r in s["rejected"] + s["unsure"])


def scan(s):
    from openpyxl import load_workbook
    if not os.path.exists(XLSX):
        sys.exit(f"Policies file not found: {XLSX} (config.json files.policies_xlsx)")
    wb = load_workbook(XLSX, read_only=True, data_only=True)
    pairs = collections.defaultdict(set)
    if "All Policies" in wb.sheetnames:
        ws = wb["All Policies"]
        hdr = [c.value for c in next(ws.iter_rows(max_row=1))]
        for r in ws.iter_rows(min_row=2, values_only=True):
            row = dict(zip(hdr, r))
            ph = row.get("Policyholder")
            if not ph:
                continue
            for la in ("LA1 name", "LA2 name"):
                n, age = row.get(la), row.get(la.replace("name", "Age"))
                if n and not same(ph, n):
                    pairs[(norm(ph), norm(n))].add(f"{str(ph).title()}'s policy covers {str(n).title()}"
                                                     + (f" (age {age})" if age not in (None, "") else ""))
    if "Contacts" in wb.sheetnames:
        ws = wb["Contacts"]
        hdr = [c.value for c in next(ws.iter_rows(max_row=1))]
        by_mobile = collections.defaultdict(set)
        for r in ws.iter_rows(min_row=2, values_only=True):
            row = dict(zip(hdr, r))
            m = re.sub(r"\D", "", str(row.get("Mobile") or ""))
            if row.get("Policyholder") and m:
                by_mobile[m].add(norm(row["Policyholder"]))
        for names in by_mobile.values():
            names = sorted(names)
            for i in range(len(names)):
                for j in range(i + 1, len(names)):
                    if not same(names[i], names[j]):
                        pairs[(names[i], names[j])].add("same mobile in Contacts")
    try:
        for row in csv.DictReader(open(PIPE, encoding="utf-8-sig")):
            c = row.get("Client", "")
            if "&" in c:
                a, b = [x.strip() for x in c.split("&", 1)]
                if a and b and "(" not in b:
                    pairs[(norm(a), norm(b))].add(f'pipeline entry "{c}"')
    except FileNotFoundError:
        pass
    out = [(a, b, sorted(why)) for (a, b), why in pairs.items() if not known(s, a, b)]
    out.sort(key=lambda x: (-len(x[2]), x[0]))
    return out


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cmd, s = a[0], load()
    if cmd == "scan":
        rows = scan(s)
        lines = ["# Likely households to confirm", "",
                 "Reply with the numbers that ARE one household (and who handles the insurance, if not each "
                 "person), 'not' for ones that aren't, or 'unsure'. Built from the policies file, Contacts and "
                 "pipeline.", ""]
        for i, (x, y, why) in enumerate(rows, 1):
            lines.append(f"{i}. {x.title()} + {y.title()}: {'; '.join(why)}")
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        open(OUT, "w", encoding="utf-8").write("\n".join(lines) + "\n")
        print(f"{len(rows)} likely households to confirm → {OUT}")
        for i, (x, y, why) in enumerate(rows[:60], 1):
            print(f"{i}. {x.title()} + {y.title()}: {'; '.join(why)}")
    elif cmd in ("confirm", "reject", "unsure"):
        opt = lambda k: (a[a.index(k) + 1] if k in a and a.index(k) + 1 < len(a) else "")
        handler, note = opt("--handler"), opt("--note")
        names = [x for i, x in enumerate(a[1:], 1) if not x.startswith("--") and a[i - 1] not in ("--handler", "--note")]
        if len(names) < 2:
            sys.exit("give at least two names")
        if cmd in ("reject", "unsure"):
            s["rejected" if cmd == "reject" else "unsure"].append([norm(n) for n in names])
        else:
            h = next((h for h in s["households"] if any(same(n, m) for n in names for m in h["members"])), None)
            if not h:
                h = {"members": [], "handler": "", "note": ""}
                s["households"].append(h)
            for n in names:
                if not any(same(n, m) for m in h["members"]):
                    h["members"].append(norm(n))
            h["handler"] = norm(handler) or h["handler"]
            h["note"] = note or h["note"]
        save(s)
        label = {"confirm": "Confirmed household: ", "reject": "Not a household: ", "unsure": "Unsure, not asked again: "}
        print(label[cmd] + " + ".join(n.title() for n in names))
    elif cmd == "show":
        n = " ".join(a[1:])
        for h in s["households"]:
            if any(same(n, m) for m in h["members"]):
                print("Household: " + " + ".join(m.title() for m in h["members"])
                      + (f" · handled by {h['handler'].title()}" if h.get("handler") else "")
                      + (f" · {h['note']}" if h.get("note") else ""))
                return
        print(f"No confirmed household for {n}.")
    elif cmd == "list":
        for h in s["households"]:
            print(" + ".join(m.title() for m in h["members"]) + (f" (handled by {h['handler'].title()})" if h.get("handler") else ""))
        print(f"{len(s['households'])} households, {len(s['rejected'])} rejected pairs")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
