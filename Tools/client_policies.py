"""One client's policies from your client policies file, in one command (1.7.0).
Agents use this instead of writing code to open the workbook. Reads only; never changes it.

  ./pa client_policies "<name>"      in-force policies they own or are covered by, ended ones by name
  options (add any):
    --all        full lines for lapsed / terminated policies too
    --household  everyone in their confirmed household (./pa households)
    --plan "<words>"  only plans whose name has these words
    --funds      fund holdings of each policy
    --contact    mobile and birthday (internal only)
    --json       same, as data
  ./pa client_policies --list "<plan words>"   who has this plan in force
Any order of names works ("Ah Beng Tan" = "Tan Ah Beng"); several matches are listed so you can pick. Dates and values are as at the
last time the file was updated, so say "as at" when quoting one. Policy numbers are never shown.
Exit 1 = nobody found (closest names shown).
"""
import os, sys, re, json, difflib, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pa_config as C

VALUED = {"--plan", "--list", "--book"}


def args():
    a, pos, opt, i = sys.argv[1:], [], {}, 0
    while i < len(a):
        if a[i] in VALUED:
            opt[a[i]] = a[i + 1] if i + 1 < len(a) else ""
            i += 1
        elif a[i].startswith("--"):
            opt[a[i]] = True
        else:
            pos.append(a[i])
        i += 1
    bad = [k for k in opt if k not in VALUED | {"--all", "--household", "--funds", "--contact", "--json"}]
    if bad:
        sys.exit(f"Unknown option {bad[0]}\n\n{__doc__}")
    return " ".join(pos), opt


def rows(wb, sheet):
    if sheet not in wb.sheetnames:
        return []
    it = wb[sheet].iter_rows(values_only=True)
    h = [str(x or "").strip() for x in next(it, ())]
    return [dict(zip(h, r)) for r in it if any(v not in (None, "") for v in r)]


def toks(s):
    return set(re.findall(r"[a-z0-9]+", str(s or "").lower()))


def hit(q, name):
    return bool(q) and bool(name) and toks(q) <= toks(name)


def d(v):
    if getattr(v, "year", 0) == 9999:
        return "for life"
    return v.strftime("%d %b %Y").lstrip("0") if isinstance(v, (datetime.datetime, datetime.date)) else str(v or "")


def money(v):
    if isinstance(v, (int, float)):
        return f"${v:,.2f}".replace(".00", "")
    return str(v or "")


def line(r, o, who):
    out = [f"{r['Product name']}"]
    if r.get("Status") != "Inforce":
        out[0] += f" [{r['Status']}]"
    la = [x for x in (r.get("LA1 name"), r.get("LA2 name")) if x]
    if la and not (len(la) == 1 and toks(la[0]) == toks(r["Policyholder"])):
        out.append("covers " + " & ".join(la))
    if not who:
        out.append("owner " + str(r["Policyholder"]))
    if r.get("Policy sum assured") not in (None, "", 0):
        out.append("cover " + money(r["Policy sum assured"]))
    if r.get("Next premium") not in (None, "") or r.get("Premium frequency"):
        p = " ".join(x for x in (money(r.get("Next premium")), str(r.get("Premium frequency") or "").lower(),
                                 f"by {r['Payment method']}" if r.get("Payment method") else "") if x)
        due = r.get("Next due date") if r.get("Status") == "Inforce" else None
        late = isinstance(due, datetime.datetime) and due.date() < datetime.date.today()
        out.append(p + (f", was due {d(due)} (check if paid)" if late else f", next due {d(due)}" if due else ""))
    for k, lab in (("Fund value", "fund value"), ("Cash value", "cash value"), ("Premiums paid", "premiums paid"), ("Paid out to client", "paid out")):
        if r.get(k) not in (None, "", 0):
            out.append(f"{lab} {money(r[k])}" + (f" (as at {d(r['Fund value date'])})" if k == "Fund value" and r.get("Fund value date") else ""))
    if r.get("Issue date"):
        out.append("since " + d(r["Issue date"]))
    if r.get("Premium expiry date"):
        out.append(("pay " if d(r["Premium expiry date"]) == "for life" else "pay until ") + d(r["Premium expiry date"]))
    return " · ".join(out)


def main():
    q, o = args()
    if not q and not o.get("--list"):
        sys.exit(__doc__)
    from openpyxl import load_workbook
    book = o.get("--book") or C.POLICIES_XLSX
    if not os.path.exists(book):
        sys.exit(f"No client policies file yet: {book}")
    wb = load_workbook(book, read_only=True, data_only=True)
    P = [r for r in rows(wb, "All Policies") if r.get("Policyholder") and r.get("Product name")]
    if o.get("--list"):
        m = [r for r in P if r.get("Status") == "Inforce" and hit(o["--list"], r["Product name"])]
        print(f"{len(m)} in force with \"{o['--list']}\"")
        for r in sorted(m, key=lambda r: str(r["Policyholder"])):
            print("-", " · ".join(x for x in (str(r["Policyholder"]), str(r["Product name"]), money(r.get("Policy sum assured")), "since " + d(r.get("Issue date"))) if x))
        return
    everyone = {str(r[k]).strip() for r in P for k in ("Policyholder", "LA1 name", "LA2 name") if r.get(k)}
    exact = [n for n in everyone if toks(n) == toks(q)]
    names = exact or sorted(n for n in everyone if hit(q, n))
    if not names:
        low = {n.lower(): n for n in everyone}
        near = [low[x] for x in difflib.get_close_matches(q.lower(), low, 5, 0.6)]
        near += [n for n in sorted(everyone) if n not in near and any(len(t) > 2 and t in toks(n) for t in toks(q))][:8]
        print(f"No policies found for \"{q}\" in the workbook." + (f" Close: {'; '.join(near)}" if near else ""))
        sys.exit(1)
    if len({frozenset(toks(n)) for n in names}) > 1:
        fam = [n for n in names if any(str(r["Policyholder"]).strip() == n for r in P)]
        print(f"{len(names)} people match \"{q}\": {'; '.join(names)}\nRun again with the full name" + (f" (policy owners: {'; '.join(fam)})" if 0 < len(fam) < len(names) else "") + ".")
        return
    if o.get("--household"):
        import households as hh
        st = hh.load()
        for g in (h["members"] for h in st["households"]):
            if any(hh.same(a, names[0]) for a in g):
                names += [n for n in everyone if n not in names and any(hh.same(a, n) for a in g)]
    contacts, funds = (rows(wb, "Contacts") if o.get("--contact") else []), (rows(wb, "Fund Holdings") if o.get("--funds") else [])
    result, used = [], set()
    for n in dict.fromkeys(names):
        if frozenset(toks(n)) in used:
            continue
        used.add(frozenset(toks(n)))
        same = lambda x: toks(x) == toks(n)
        own = [r for r in P if same(r["Policyholder"])]
        cov = [r for r in P if not same(r["Policyholder"]) and (same(r.get("LA1 name")) or same(r.get("LA2 name")))]
        if o.get("--plan"):
            own, cov = ([r for r in x if hit(o["--plan"], r["Product name"])] for x in (own, cov))
        result.append((n, own, cov))
    if o.get("--json"):
        keep = lambda r: {k: (d(v) if isinstance(v, datetime.datetime) else v) for k, v in r.items() if v not in (None, "") and k != "Policy no."}
        print(json.dumps([{"name": n, "owns": [keep(r) for r in own], "covered_by_others": [keep(r) for r in cov]} for n, own, cov in result], ensure_ascii=False, indent=1))
        return
    for n, own, cov in result:
        live = [r for r in own if r.get("Status") == "Inforce"]
        gone = [r for r in own if r.get("Status") != "Inforce"]
        print(f"{n}: {len(live)} in force" + (f", {len(gone)} ended" if gone else "") + (f", covered by {len(cov)} more" if cov else ""))
        for r in live + (gone if o.get("--all") else []):
            print("-", line(r, o, True))
            for f in funds:
                if str(f["Policy no."]).lstrip("0") == str(r["Policy no."]).lstrip("0"):
                    print("    fund:", " · ".join(x for x in (str(f["Fund name"]), money(f.get("Fund value")), f"{f['Premium apportionment (%)']}% of premium" if f.get("Premium apportionment (%)") not in (None, "") else "") if x))
        for r in cov:
            if r.get("Status") == "Inforce" or o.get("--all"):
                print("- (owned by someone else)", line(r, o, False))
        if gone and not o.get("--all"):
            print("  Ended:", "; ".join(f"{r['Product name']} ({str(r['Status']).lower()})" for r in gone))
        for c in contacts:
            if toks(c.get("Policyholder")) == toks(n):
                print("  Contact:", " · ".join(f"{k} {d(c[k])}" for k in ("Mobile", "Birth date") if c.get(k)))


if __name__ == "__main__":
    main()
