"""Daily WhatsApp reminder list (drafts only - nothing is sent).

Reads "Client Policies.xlsx" (sheets: All Policies, Contacts) and writes
Drafts/Reminders/reminders-YYYY-MM-DD.html with one tap-to-open WhatsApp link per client.

Rules (agreed with the adviser, 12 Nov 2026):
- Premium reminder 14 days before each due date, for in-force regular-premium policies paid
  Yearly / Half Yearly / Quarterly. Single-premium policies get none.
  General insurance (no premium status) is treated as a yearly renewal.
- 1.6.6, only if "All Policies" has the payment columns (Payment method, Next premium, Cash outlay, Next due date,
  typed in from the adviser's GE policy listing; all optional):
  - the reminder says whether it's paid by hand (Cash, or MediSave with a cash part) and how much;
  - monthly plans on GIRO / card get nothing; hand-paid monthly ones get one reminder every 3 months (MONTHLY_EVERY),
    7 days before that month's due date, the first one offering GIRO;
  - overdue premiums (Next due date passed, or a hand-paid one with no date) and plans already Lapsed go on the
    "🚨 Payments (urgent)" list with where they stand: just pay (grace), pay within 14 days of the lapse notice, or
    reinstatement form + premium by a date (premium_rules.py, per GE plan family). Daily runs only.
- Birthday review invite 30 days before the birthday.
- Only contacts with "Send reminders" = Yes (i.e. clients with policies in the file, not themselves).
- No policy numbers in messages.
- 1.7.0, order of the list: new clients (TOP; config top.first = false puts them last), birthday wishes today, premium
  reinstatement, premium lapsed, overdue but in grace, premium due, review due, they replied, follow-ups, nudges.
  One message per person a day: someone already messaged today waits until tomorrow, unless they replied.

Usage:  py daily_reminders.py [YYYY-MM-DD] [--days N]
  default date = today; --days N previews N days starting at that date (one combined file).
  Without --days, it also catches up any days missed since the last run (max 7).
  --prepare (1.6.0): put today's lines on the To message list without posting (so ./pa draft_check can run first).
  --refresh (1.6.9): re-post TODAY's list with the updated drafts and take the earlier post down (one list in the
  topic). Used after a WhatsApp check. Nothing is posted if today's list isn't out yet. --dry = preview.
"""
import sys, os, re, datetime, calendar, html, urllib.parse
from collections import defaultdict
from openpyxl import load_workbook

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pa_config as C  # this adviser's settings (config.json)
XLSX = C.POLICIES_XLSX
OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "Drafts", "Reminders")
STATE = os.path.join(OUT_DIR, "last-run.txt")
LAST_POST = os.path.join(OUT_DIR, "last-post.json")  # 1.7.0: result of the last --telegram run (health_check reads it)
PREMIUM_LEAD, BIRTHDAY_LEAD = 14, 30
STEP = {"Yearly": 12, "Half Yearly": 6, "Quarterly": 3}
# 14 Nov 2026 (the adviser): friends / ex-advisers who get NO "birthday review" invite; they get a plain birthday
# wish on the day instead (added to the To message list by todo_list.py add). Upper-case policyholder names.
NO_BIRTHDAY_REVIEW = C.upper_set(C.LISTS["no_birthday_review"])  # config.json lists.no_birthday_review
FREQ_WORD = {"Yearly": "yearly", "Half Yearly": "half-yearly", "Quarterly": "quarterly"}
# 1.6.6: hand-paid monthly plans get a reminder every MONTHLY_EVERY months, MONTHLY_LEAD days before that month's due
# date; overdue once the file's Next due date is MONTHLY_OVERDUE_AFTER days past; skipped MONTHLY_STOP_BEHIND+ days behind.
MONTHLY_EVERY, MONTHLY_LEAD, MONTHLY_OVERDUE_AFTER, MONTHLY_STOP_BEHIND = 3, 7, 14, 90
GIRO_LINE = " If you'd like it to go out on its own each month, I can help you set up GIRO, just let me know!"
COMPANY = C.ME.get("company") or "the insurer"


def add_months(d, n, day):
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    return datetime.date(y, m, min(day, calendar.monthrange(y, m)[1]))


def due_dates_between(issue, step, start, end, expiry):
    """All due dates (anniversaries of issue every `step` months) within [start, end]."""
    out, k = [], 0
    d = issue
    # jump close to start
    k = max(0, ((start.year - issue.year) * 12 + start.month - issue.month) // step - 1)
    while True:
        d = add_months(issue, k * step, issue.day)
        if d > end: break
        if d >= start and d > issue and (expiry is None or d <= expiry):
            out.append(d)
        k += 1
    return out


def fmt(d): return d.strftime("%d/%m/%Y")


def load():
    wb = load_workbook(XLSX, read_only=True, data_only=True)
    ph = wb["Contacts"]
    hdr = [c.value for c in next(ph.iter_rows(max_row=1))]
    contacts = {}
    for r in ph.iter_rows(min_row=2, values_only=True):
        rec = dict(zip(hdr, r))
        if rec.get("Send reminders") == "Yes":
            contacts[rec["Policyholder"]] = rec
    pol = wb["All Policies"]
    phdr = [c.value for c in next(pol.iter_rows(max_row=1))]
    policies = [dict(zip(phdr, r)) for r in pol.iter_rows(min_row=2, values_only=True)]
    return contacts, policies


# 14 Nov 2026 (the adviser): no WhatsApp, Telegram only. Telegram can't prefill text, so the button just opens the chat.
TELEGRAM_ONLY = {" ".join(k.upper().split()): v for k, v in C.LISTS["telegram_only"].items()}  # config.json lists.telegram_only


def wa_link(contact, text):
    if contact and str(contact.get("Policyholder", "")).upper() in TELEGRAM_ONLY:
        return TELEGRAM_ONLY[str(contact["Policyholder"]).upper()]
    link = contact.get("WhatsApp link") if contact else None
    return f"{link}?text={urllib.parse.quote(text)}" if link else None


def top_not_introduced():
    """14 Nov 2026 (the adviser): transferred (TOP) clients who haven't had their intro yet must get one in ANY first
    message (premium / birthday), config.json me.intro.
    TOP = in TOP-contacts-phone.vcf; introduced = in top-already-messaged.csv or their TOP intro marked done."""
    import re, json, csv
    fu = os.path.join(os.path.dirname(OUT_DIR), "Follow-ups")
    top, done = {}, set()
    if not os.path.exists(os.path.join(fu, "TOP-contacts-phone.vcf")):
        return {}  # optional file (vCard export of TOP clients, NOTE "Previous adviser: <name>"); none = no intro swap
    try:
        card = {}
        for line in open(os.path.join(fu, "TOP-contacts-phone.vcf"), encoding="utf-8"):
            if line.startswith("FN:"):
                card = {"fn": line[3:].strip()}
            elif line.startswith("NOTE:") and "Previous adviser:" in line:
                m = re.match(r"(.*?) \(TOP .*\)$", card.get("fn", ""))
                prev = line.split("Previous adviser:")[1].split("(")[0].strip().split()
                if m:
                    top[" ".join(m.group(1).upper().replace(",", "").split())] = prev[-1] if prev else ""
        done |= {" ".join(r["Name"].upper().replace(",", "").split())
                 for r in csv.DictReader(open(os.path.join(fu, "top-already-messaged.csv"), encoding="utf-8"))}
        st = json.load(open(os.path.join(fu, "todo-list.json"), encoding="utf-8"))
        done |= {" ".join(k[2:].upper().replace(",", "").split()) for k, v in st["items"].items()
                 if k.startswith("T|") and v.get("status") == "done"}
    except Exception as e:
        print("TOP intro check skipped:", type(e).__name__, e)
    return {n: prev for n, prev in top.items() if n not in done}


def with_intro(text, call, prev):
    """Swap the plain "Hi X," opener for the adviser's intro (TOP clients not yet introduced)."""
    who = f", taking over from {prev}" if prev else ""
    for opener in (f"Hi {call}, ", f"Hi {call}! "):
        if text.startswith(opener):
            rest = text[len(opener):]
            return (f"Hi {call}! {C.intro()}{who} \U0001F60A\n\n"
                    + rest[0].upper() + rest[1:])
    return text


def pay_note(prods, due):
    """(flag for the list, sentence for the message) from the policies workbook's payment columns: Payment method,
    Next premium, Cash outlay, Next due date (1.6.6: optional; typed in from the adviser's GE policy listing).
    "By hand" = nothing collects it automatically: method Cash, or MediSave only with a cash part on top.
    The amount is quoted only when the workbook's Next due date is this same due date; a later year's premium
    is not known yet, so then it just says the amount is to be confirmed."""
    known = [p for _, _, p in prods if p.get("Payment method")]
    if not known:
        return "", ""
    by_hand, hand, unsure = 0.0, False, False
    for p in known:
        m = str(p["Payment method"])
        amt = p.get("Next premium") if m == "Cash" else (p.get("Cash outlay") or 0) if m == "MediSave" else 0
        if m != "Cash" and not amt:
            continue  # GIRO, card, or MediSave covers all of it
        hand = True
        nd = p.get("Next due date")
        if amt and nd and nd.date() == due:
            by_hand += amt
        else:
            unsure = True
    if not hand:
        return ("auto-paid" if len(known) == len(prods) else ""), ""
    if by_hand and not unsure:
        return (f"💵 by hand ${by_hand:,.2f}",
                f" ${by_hand:,.2f} of this isn't on GIRO or card, so it needs to be paid by then.")
    return "💵 by hand, amount to confirm", " This one isn't on GIRO or card, so it needs to be paid by then."


def paid_log():
    """{NAME: [dates]} of premiums the adviser confirmed paid ("./pa todo_list paid", logged in contact-log.csv)."""
    import csv
    out = defaultdict(list)
    try:
        for r in csv.DictReader(open(os.path.join(os.path.dirname(OUT_DIR), "Follow-ups", "contact-log.csv"),
                                     encoding="utf-8")):
            if str(r.get("Status", "")).startswith("paid"):
                out[str(r["Name"]).upper()].append(datetime.date.fromisoformat(r["Date"]))
    except Exception as e:
        print("Paid log check skipped:", type(e).__name__, e)
    return out


def hand_paid(p):
    """True when nothing collects this plan's premium automatically (pay_note's "by hand")."""
    return pay_note([(p["Product name"], p["Premium frequency"], p)], None)[0].startswith("💵")


def giro_offered():
    """Names (upper case) who were already sent a monthly reminder with the GIRO offer (To message list, done)."""
    import json
    try:
        st = json.load(open(os.path.join(os.path.dirname(OUT_DIR), "Follow-ups", "todo-list.json"), encoding="utf-8"))
        return {str(v.get("name", "")).upper() for k, v in st["items"].items()
                if k.startswith("P|") and "monthly by hand" in str(v.get("detail", "")) and v.get("status") == "done"}
    except Exception as e:
        print("GIRO offer check skipped:", type(e).__name__, e)
        return set()


def monthly_items(contacts, policies, start, end):
    """1.6.6: hand-paid monthly plans
    get a reminder every MONTHLY_EVERY months, MONTHLY_LEAD days before that month's due date (GE's day of the month
    if the file has it, else the issue date's). Skipped when the file shows the client paid ahead of that date, or
    MONTHLY_STOP_BEHIND+ days behind (then it's the overdue list's job). The first one offers GIRO."""
    groups = defaultdict(list)
    for p in policies:
        name = p["Policyholder"]
        if name not in contacts or p["Status"] != "Inforce" or p["Premium status"] != "Regular": continue
        if p["Premium frequency"] != "Monthly" or not p["Issue date"] or not hand_paid(p): continue
        nd = p["Next due date"].date() if p.get("Next due date") else None
        if nd and nd < start - datetime.timedelta(MONTHLY_STOP_BEHIND): continue
        base = nd or p["Issue date"].date()
        exp = p["Premium expiry date"].date() if p["Premium expiry date"] else None
        lo, hi = start + datetime.timedelta(MONTHLY_LEAD), end + datetime.timedelta(MONTHLY_LEAD)
        k = ((lo.year - base.year) * 12 + lo.month - base.month) // MONTHLY_EVERY - 1
        while True:
            due = add_months(base, k * MONTHLY_EVERY, base.day)
            k += 1
            if due > hi: break
            if due < lo or due <= p["Issue date"].date() or (exp and due > exp) or (nd and due < nd): continue
            groups[(name, due)].append(p)
    # One message per person per round: plans due within 14 days of each other share the earliest reminder.
    merged = []
    for (name, due) in sorted(groups, key=lambda x: (x[0], x[1])):
        if merged and merged[-1][0] == name and (due - merged[-1][1]).days <= 14:
            merged[-1][2].append((due, groups[(name, due)]))
        else:
            merged.append((name, due, [(due, groups[(name, due)])]))
    offered, items = giro_offered(), []
    for name, due, parts in merged:
        c = contacts[name]
        call = c.get("Call them") or name.title()
        ps = [p for _, pp in parts for p in pp]
        products = " and ".join(sorted({p["Product name"] for p in ps}))
        amt = sum(p.get("Next premium") or 0 for p in ps if p.get("Payment method") == "Cash") + \
            sum(p.get("Cash outlay") or 0 for p in ps if p.get("Payment method") == "MediSave")
        if len(parts) == 1:
            text = (f"Hi {call}, just a friendly reminder that the monthly premium for your {products} is due on "
                    f"{fmt(due)}, as it isn't on GIRO or card.")
        else:
            each = " and ".join(f"{' and '.join(sorted({p['Product name'] for p in pp}))} on {fmt(dd)}" for dd, pp in parts)
            text = (f"Hi {call}, just a friendly reminder that the monthly premiums for your {each} are coming up, "
                    "as they aren't on GIRO or card.")
        if name.upper() not in offered:
            text += GIRO_LINE
        else:
            text += " Let me know if you have any questions!"
        flag = f"💵 monthly by hand" + (f" ${amt:,.2f}/mo" if amt else "") + f" · every {MONTHLY_EVERY} months"
        items.append((due - datetime.timedelta(MONTHLY_LEAD), "Premium due", name, c, text,
                      f"Due {fmt(due)} - {products} || {flag}"))
    return items


OVERDUE_LOOKBACK = 3 * 366  # older than this: too stale to act on from the file
OVERDUE_META = {}  # (name, due) -> (stage key, act-by date) for send_telegram


def overdue_items(contacts, policies, today, intro):
    """1.6.6: premiums past their due date, with each plan's own grace / reinstatement rules
    (premium_rules.py) so the adviser knows whether the client can just pay or now needs the reinstatement form too.
    Overdue = GE's own Next due date (policies workbook) is before today, or, with no GE date, a premium paid by
    hand whose due date has passed. Skipped when the adviser logged it paid (./pa todo_list paid) after it fell due.
    Only clients with Send reminders = Yes; yearly / half-yearly / quarterly regular premiums, like the reminders."""
    import premium_rules as pr
    paid = paid_log()
    groups = defaultdict(list)
    for p in policies:
        name = p["Policyholder"]
        lapsed = p["Status"] == "Lapsed"
        if name not in contacts or p["Status"] not in ("Inforce", "Lapsed") or p["Premium status"] != "Regular": continue
        monthly = p["Premium frequency"] == "Monthly"
        if p["Policy type"] == "General" or not p["Issue date"]: continue
        if p["Premium frequency"] not in STEP and not monthly: continue
        nd = p.get("Next due date")
        if lapsed and not nd: continue  # lapsed long ago with no date in the file: can't tell where it stands
        if monthly and not lapsed:  # monthly: only hand-paid plans with GE's date, 14+ days behind
            if not nd or not hand_paid(p) or nd.date() > today - datetime.timedelta(MONTHLY_OVERDUE_AFTER): continue
            if nd.date() < today - datetime.timedelta(365): continue  # a year+ behind: known, not a missed payment
        if nd:
            due = nd.date()
        else:
            flag, _ = pay_note([(p["Product name"], p["Premium frequency"], p)], None)
            if not flag.startswith("💵"): continue  # auto-paid or payment method unknown: can't tell it's overdue
            exp = p["Premium expiry date"].date() if p["Premium expiry date"] else None
            past = due_dates_between(p["Issue date"].date(), STEP[p["Premium frequency"]],
                                     today - datetime.timedelta(400), today - datetime.timedelta(1), exp)
            if not past: continue
            due = past[-1]
        if not (today - datetime.timedelta(OVERDUE_LOOKBACK) <= due < today): continue
        if any(x >= due - datetime.timedelta(45) for x in paid.get(name.upper(), [])): continue
        groups[(name, due)].append(p)
    asof = datetime.date.fromtimestamp(os.path.getmtime(XLSX))
    items = []
    for (name, due), ps in groups.items():
        c = contacts[name]
        call = c.get("Call them") or name.title()
        stages = [(p["Product name"], pr.stage(p["Product name"], due, today, lapsed=p["Status"] == "Lapsed")) for p in ps]
        any_lapsed = any(p["Status"] == "Lapsed" for p in ps)
        any_monthly = any(p["Premium frequency"] == "Monthly" for p in ps)
        by_stage = defaultdict(list)
        for prod, st in stages:
            by_stage[st["stage"]].append((prod, st))
        products = " and ".join(sorted({x[0] for x in stages}))
        payflag, _ = pay_note([(p["Product name"], p["Premium frequency"], p) for p in ps], due)
        if payflag == "auto-paid":
            payflag = "auto-pay didn't go through?"
        text = (f"Hi {call}, a gentle reminder that the {'monthly ' if any_monthly else ''}premium for your {products} "
                f"was due on {fmt(due)}, and " + (f"{COMPANY}'s records now show it as lapsed." if any_lapsed
                                                  else f"it doesn't show as paid on {COMPANY}'s side yet."))
        for s in ("grace", "auto", "apl", "holiday", "reinstate"):
            if s in by_stage:  # plans in the same stage can have different dates: quote the earliest
                first = min((x[1] for x in by_stage[s]), key=lambda st: st.get("act_by") or datetime.date.max)
                text += " " + pr.client_sentence(first, " and ".join(sorted({x[0] for x in by_stage[s]})))
        if any_lapsed and not any(s in by_stage for s in ("auto", "reinstate")):
            text += " Let me check what's needed to bring it back and get back to you."
        if any_monthly:
            text += GIRO_LINE
        text += " If it's already been paid, please ignore this 🙏"
        key = " ".join(name.upper().replace(",", "").split())
        if key in intro:
            text = with_intro(text, call, intro[key])
        per = {prod: st["note"] for prod, st in stages}
        adv = next(iter(per.values())) if len(set(per.values())) == 1 else " | ".join(f"{p}: {k}" for p, k in per.items())
        acts = [st["act_by"] for _, st in stages if st.get("act_by")]
        stage_key = "+".join(sorted(by_stage))
        if any_monthly:  # a monthly date goes stale fast: say how fresh the file is
            payflag = " · ".join(x for x in (payflag, f"monthly · file {asof:%d %b}") if x)
        detail = f"Due {fmt(due)} - {products} || {adv}" + (f" · {payflag}" if payflag else "")
        OVERDUE_META[(name, due)] = (stage_key, min(acts) if acts else due)
        items.append((today, "Premium overdue", name, c, text, detail))
    return items


def build(start, end, catchup=False):
    """catchup = a daily run (not a --days preview): also adds the overdue list."""
    contacts, policies = load()
    intro = top_not_introduced()
    items = []  # (remind_date, kind, name, contact, text, detail)

    # premiums
    groups = defaultdict(list)
    for p in policies:
        if p["Status"] != "Inforce": continue
        if p["Premium status"] not in ("Regular", None): continue
        freq = p["Premium frequency"]
        if freq not in STEP or not p["Issue date"]: continue
        if p["Premium status"] is None and p["Policy type"] != "General": continue
        issue = p["Issue date"].date()
        exp = p["Premium expiry date"].date() if p["Premium expiry date"] else None
        if p["Policy type"] == "General": exp = None  # end of cover = renewal, not end of premiums
        lo, hi = start + datetime.timedelta(PREMIUM_LEAD), end + datetime.timedelta(PREMIUM_LEAD)
        nd = p.get("Next due date")
        if nd and freq == "Yearly" and hasattr(nd, "month"):
            # 1.6.6: GE's own due date (from the policy listing) beats one worked out from the issue date
            dues = sorted({d for y in (lo.year, hi.year)
                           for d in [datetime.date(y, nd.month, min(nd.day, calendar.monthrange(y, nd.month)[1]))]
                           if lo <= d <= hi})
        else:
            dues = due_dates_between(issue, STEP[freq], lo, hi, exp)
        for due in dues:
            groups[(p["Policyholder"], due, p["Policy type"] == "General")].append((p["Product name"], freq, p))
    for (name, due, gi), prods in groups.items():
        c = contacts.get(name)
        call = (c or {}).get("Call them") or "there"
        products = " and ".join(sorted({x[0] for x in prods}))
        payflag, paytext = pay_note(prods, due)
        if gi:
            text = (f"Hi {call}, just a friendly reminder that your {products} "
                    f"{'policies are' if len(prods) > 1 else 'policy is'} due for renewal on {fmt(due)}. "
                    "Let me know if anything has changed or if you have any questions!")
        else:
            words = sorted({FREQ_WORD[x[1]] for x in prods})
            text = (f"Hi {call}, just a friendly reminder that the {'/'.join(words)} premium for your "
                    f"{products} is due on {fmt(due)}.{paytext} Let me know if you have any questions!")
        key = " ".join(name.upper().replace(",", "").split())
        if key in intro:
            text = with_intro(text, call, intro[key])
        items.append((due - datetime.timedelta(PREMIUM_LEAD), "Premium due", name, c, text,
                      f"Due {fmt(due)} - {products}" + (f" || {payflag}" if payflag else "")))

    for it in monthly_items(contacts, policies, start, end):  # 1.6.6: hand-paid monthly plans
        key = " ".join(it[2].upper().replace(",", "").split())
        items.append(it[:4] + (with_intro(it[4], (it[3] or {}).get("Call them") or it[2].title(), intro[key])
                               if key in intro else it[4],) + it[5:])

    if catchup:  # 1.6.6, daily runs only: overdue premiums and where they stand (grace / lapsed / reinstatement)
        items += overdue_items(contacts, policies, end, intro)

    # birthdays
    for name, c in contacts.items():
        dob = c.get("Birth date")
        if not dob: continue
        if name.upper() in NO_BIRTHDAY_REVIEW: continue
        dob = dob.date()
        for y in (start.year, start.year + 1):
            try: bd = dob.replace(year=y)
            except ValueError: bd = datetime.date(y, 3, 1)  # 29 Feb
            rd = bd - datetime.timedelta(BIRTHDAY_LEAD)
            if start <= rd <= end:
                call = c.get("Call them") or name.title()
                text = (f"Hi {call}! Your birthday is coming up next month \U0001F389 Before then, I'd love to "
                        "catch up over coffee and do a quick review of your coverage, to make sure everything "
                        "still fits where you are now. Are you free sometime in the next few weeks?")
                key = " ".join(name.upper().replace(",", "").split())
                if key in intro:
                    text = with_intro(text, call, intro[key])
                items.append((rd, "Birthday review", name, c, text, f"Birthday {bd.strftime('%d %b')}"))
    items.sort(key=lambda x: (x[0], x[1], x[2]))
    return items


def write_html(items, start, end, path):
    title = f"Reminders {fmt(start)}" + (f" to {fmt(end)}" if end != start else "")
    rows = []
    for rd, kind, name, c, text, detail in items:
        link = wa_link(c, text)
        check = " <span class='chk'>check name</span>" if c and c.get("Name to check") else ""
        btn = (f"<a class='btn' href='{html.escape(link)}'>Open WhatsApp</a>" if link
               else "<span class='nolink'>No mobile on file</span>")
        rows.append(f"<div class='card'><div class='top'><span class='tag {'b' if kind.startswith('B') else 'p'}'>"
                    f"{kind}</span> <b>{html.escape(name)}</b>{check}<span class='d'>{fmt(rd)}</span></div>"
                    f"<div class='det'>{html.escape(detail)}</div><div class='msg'>{html.escape(text)}</div>{btn}</div>")
    body = "\n".join(rows) or "<p>No reminders today.</p>"
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"""<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>
<title>{title}</title><style>
body{{font-family:system-ui,sans-serif;max-width:720px;margin:0 auto;padding:16px;background:#f6f7f9;color:#1d2433}}
h1{{font-size:20px}} .card{{background:#fff;border-radius:10px;padding:12px 14px;margin:10px 0;box-shadow:0 1px 3px #0001}}
.top{{display:flex;gap:8px;align-items:center;flex-wrap:wrap}} .d{{margin-left:auto;color:#667;font-size:13px}}
.tag{{font-size:12px;padding:2px 8px;border-radius:10px;color:#fff}} .p{{background:#1f4e78}} .b{{background:#c2185b}}
.det{{color:#556;font-size:13px;margin:4px 0}} .msg{{background:#eef6ee;border-radius:8px;padding:8px 10px;font-size:14px;margin:6px 0}}
.btn{{display:inline-block;background:#25d366;color:#fff;text-decoration:none;padding:7px 14px;border-radius:8px;font-weight:600}}
.nolink{{color:#a33;font-size:13px}} .chk{{background:#fff2cc;font-size:11px;padding:1px 6px;border-radius:6px}}
</style></head><body><h1>{title}</h1><p>{len(items)} message(s) to review. Tap a button to open the chat with the message typed; edit if needed, then send.</p>
{body}</body></html>""")


def record_post(ok, what):
    """1.7.0: what happened to today's Telegram post, for health_check (a crash used to go unnoticed)."""
    import json
    now = datetime.datetime.now()
    with open(LAST_POST, "w", encoding="utf-8") as f:
        json.dump({"date": str(now.date()), "time": f"{now:%H:%M}", "ok": bool(ok), "what": str(what)[:200]}, f, ensure_ascii=False)


def main():
    args = sys.argv[1:]
    days = None
    telegram = "--telegram" in args
    if telegram: args.remove("--telegram")
    dry = "--dry" in args
    if dry: args.remove("--dry")
    prepare = "--prepare" in args  # 1.6.0: register today's lines, no post, last-run marker unchanged
    if prepare: args.remove("--prepare")
    # 1.6.9: every WhatsApp check (nightly or on demand) updates the drafts: --refresh re-posts TODAY's list with the
    # new drafts and deletes the earlier post(s), so the topic keeps ONE list. Not posted yet today -> no post (the
    # morning run posts it). Only the list, nothing else repeated. --dry = preview.
    refresh = "--refresh" in args
    if refresh: args.remove("--refresh")
    if "--days" in args:
        i = args.index("--days"); days = int(args[i + 1]); del args[i:i + 2]
    today = datetime.date.fromisoformat(args[0]) if args else datetime.date.today()
    os.makedirs(OUT_DIR, exist_ok=True)
    if days:
        start, end = today, today + datetime.timedelta(days - 1)
        path = os.path.join(OUT_DIR, f"preview-{today}-{days}d.html")
    else:
        start = end = today
        if os.path.exists(STATE):
            last = datetime.date.fromisoformat(open(STATE).read().strip())
            if last < today: start = max(last + datetime.timedelta(1), today - datetime.timedelta(6))
        path = os.path.join(OUT_DIR, f"reminders-{today}.html")
    if refresh:
        import todo_list as td
        if str(today) not in td.load().get("lists", {}):
            print("Today's list isn't posted yet: the morning run posts it with the updated drafts. Nothing posted.")
            return
        items = build(start, end, catchup=True)  # same as a second morning run that day (lines already on the list stay)
        print(send_telegram(items, dry=dry, refresh=True)); return
    items = build(start, end, catchup=not days)
    write_html(items, start, end, path)
    if prepare:
        print(send_telegram(items, prepare=True)); return
    # A --dry run never moves the last-run marker; with --telegram (1.7.0) it moves only once the list is really up, so a
    # failed day is caught up by the next run instead of being marked as done.
    if not days and not dry and not telegram:
        open(STATE, "w").write(str(today))
    n_p = sum(1 for x in items if x[1] == 'Premium due'); n_b = sum(1 for x in items if x[1] == 'Birthday review')
    n_o = sum(1 for x in items if x[1] == 'Premium overdue')
    print(f"{len(items)} reminders ({n_p} premium, {n_b} birthday" + (f", {n_o} overdue" if n_o else "")
          + f") {fmt(start)}-{fmt(end)}")
    print(path)
    if telegram and not dry:  # 1.4.6: --telegram --dry used to post for real
        try:
            res = send_telegram(items)
        except Exception as e:
            record_post(False, f"crashed: {type(e).__name__}: {e}")
            raise
        up = not res.startswith("Telegram not sent")
        record_post(up and not res.endswith(" failed"), res)
        if up and not days:
            open(STATE, "w").write(str(today))
        print(res)
        try:  # 1.5.0: Claims & servicing board, its own topic; a problem here never blocks the list
            import cases
            print(cases.post())
        except Exception as e:
            print("Cases board skipped:", type(e).__name__, e)
    elif dry:
        print(send_telegram(items, dry=True))




# Telegram lives in hq.py (refactored 16 Nov 2026). These names stay so older callers keep working.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # -P runs leave Tools off the path
import hq
from hq import HQ_TOPICS, topic_id
_call = hq.api
TG_PROBLEM = None


def _tg():
    """HQ token, chat and state folder after the safety check (see hq.connect). Sets TG_PROBLEM."""
    global TG_PROBLEM
    r = hq.connect()
    TG_PROBLEM = hq.PROBLEM
    return r


TOP_PER_DAY = int(C.TOP["per_day"])  # transferred (TOP) clients added to each day's list, highest priority first


def top_today(base, today):
    """The next TOP_PER_DAY transferred clients not shown before (each person appears once).
    Re-running on the same day shows the same people. Returns (people, module globals, shown, file)."""
    import json, runpy
    f = os.path.join(base, "top-shown.json")
    shown = json.load(open(f)) if os.path.exists(f) else {}
    argv = sys.argv
    sys.argv = [argv[0]]  # top_intros reads its own flags; give it none (no files written, nothing sent)
    try:
        g = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "top_intros.py"),
                           run_name="top_lib")
    finally:
        sys.argv = argv
    people = g["people"]
    todays = {n for n, d in shown.items() if d == str(today)}
    pick = [p for p in people if p["full"] in todays] if todays else \
           [p for p in people if p["full"] not in shown][:TOP_PER_DAY]
    return pick, g, shown, f


def _msg_text(url):
    return urllib.parse.unquote(url.split("?text=", 1)[1]) if url and "?text=" in url else ""


_SLOT_RX = None


def refresh_slots(it, day, hold=True):
    """1.5.0: if a waiting message (e.g. a carried-over intro) offers times ("Sat 21 Nov at 11am") that are today
    or already past, swap in fresh free times (slots.pick_for) before the list is posted.
    Changes it["url"] in place. Returns True if changed."""
    import re
    global _SLOT_RX
    if _SLOT_RX is None:
        _SLOT_RX = re.compile(r"(Mon|Tue|Wed|Thu|Fri|Sat|Sun) (\d{1,2}) (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"
                              r" at \d{1,2}(?:\.\d{2})?(?:am|pm)")
    t = _msg_text(it.get("url"))
    found = list(_SLOT_RX.finditer(t)) if t else []
    if not found:
        return False

    def when(m):
        d = datetime.datetime.strptime(f"{m.group(2)} {m.group(3)} {day.year}", "%d %b %Y").date()
        return d.replace(year=d.year + 1) if (day - d).days > 180 else d
    if all(when(m) > day for m in found):
        return False
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import slots
    two = slots.pick_for(str(it.get("name")), day)
    if not two or len(found) > 2:
        return False
    new = t
    for m, s in sorted(zip(found, two), key=lambda x: -x[0].start()):
        new = new[:m.start()] + slots.say(s) + new[m.end():]
    it["url"] = it["url"].split("?text=")[0] + "?text=" + urllib.parse.quote(new)
    if hold:  # not on a --dry preview
        try:
            slots.hold(str(it.get("name")), two)
        except Exception:
            pass
    return True


def combine(items):
    """1.4.6: one WhatsApp message for several items for the same person. The intro (if any) goes first; the
    others follow without their own "Hi X," opener. A bare "floating this up" nudge is dropped when there is
    something real to say. If they messaged last ("Your turn"), no prefilled text: the adviser replies in the chat.
    Returns (url, detail)."""
    import re
    turns = [it for it in items if str(it.get("detail", "")).startswith("Your turn")]
    if len(turns) > 1:
        items = [it for it in items if it not in turns[:-1]]
    texts = [(it, _msg_text(it.get("url"))) for it in items]
    ctx = [(it, t) for it, t in texts if it.get("context") and t]
    if ctx:  # 1.5.0: a reply/bump written from the chat itself (todo_list add --draft) beats the stock texts;
        # other reminders (e.g. a premium) still join as "Also, ...", but not a stock intro
        texts = ctx[-1:] + [(it, t) for it, t in texts if not it.get("context") and t and "servicing adviser" not in t]
        turns = []
    real = [(it, t) for it, t in texts if t and "just floating this up" not in t]
    if not real:
        real = [(it, t) for it, t in texts if t]
    if turns:
        real = []
    # A hand-made follow-up that introduces the adviser beats the standard intro.
    real.sort(key=lambda x: (0 if x[0]["section"] == "📌 Follow-ups" and "servicing adviser" in x[1]
                             else 1 if "servicing adviser" in x[1] else 2))
    parts = []
    for i, (it, t) in enumerate(real):
        if i:
            if "servicing adviser" in t:  # a second intro: the first one already says it
                continue
            t = re.sub(r"^Hi [^,!\n]{1,40}[,!]\s*", "", t)
            t = ("Also, " + (t[0].lower() if not t.startswith(("I ", "I'")) else t[0]) + t[1:]) if t else t
        parts.append(t.strip())
    base = next((it["url"].split("?text=")[0] for it in items if it.get("url")), None)
    url = (base + "?text=" + urllib.parse.quote("\n\n".join(parts))) if base and parts else base
    detail = " + ".join(dict.fromkeys(x for it in items for x in [it["section"].split(" ", 1)[-1] + (f" ({it['detail']})" if it["detail"] else "")] if x))
    return url, detail


SECTION_ORDER = ["🚨 Payments (urgent)", "📌 Follow-ups", "🔁 Nudge (no reply yet)", "💰 Premium due", "🎂 Birthday review", "👋 New clients (TOP)", "⏳ Still open"]


def send_telegram(items, dry=False, prepare=False, refresh=False):
    """ONE daily list in HQ's "To message" topic: follow-ups due, premium reminders, birthday reviews,
    today's TOP intros, and anything not yet marked done/skip ("Still open", up to 7 days), numbered,
    with one WhatsApp button per person (2 per row). They reply "done 1 3" / "skip 2" in General
    (todo_list.py). Splits into extra messages only if there are more than 14 people."""
    import json, time
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import todo_list as td
    day = datetime.date.today()
    token, chat, base = _tg() if not (dry or prepare) else (None, None, os.path.join(os.path.expanduser("~"), ".claude", "channels", "telegram", "hq"))
    if not token and not (dry or prepare):
        return f"Telegram not sent: {TG_PROBLEM}"
    st = td.load()
    for rd, kind, name, c, text, detail in items:
        who = (c or {}).get("Call them") or name.title()
        if kind == "Premium overdue":  # 1.6.6: one line per stage, so it comes back when the stage changes
            detail, _, note = detail.partition(" || ")
            due, _, prods = detail.partition(" - ")
            dd = datetime.datetime.strptime(due.replace("Due ", ""), "%d/%m/%Y").date()
            stage_key, act_by = OVERDUE_META.get((name, dd), ("", dd))
            prods = prods if len(prods) <= 40 else prods[:38] + "…"
            key, sec, det = f"O|{name}|{dd:%Y-%m-%d}|{stage_key}", "🚨 Payments (urgent)", f"due {dd:%d %b} · {prods} · {note}"
            it = td.register(st, key, sec, name, who, det, wa_link(c, text),
                             "⚠️ name" if c and c.get("Name to check") else "", day)
            if isinstance(it, dict):
                it.setdefault("due", act_by.isoformat())
            continue
        if kind == "Premium due":
            detail, _, payflag = detail.partition(" || ")  # 1.6.6: how it's paid (pay_note), kept whole
            due, _, prods = detail.partition(" - ")
            dd = datetime.datetime.strptime(due.replace("Due ", ""), "%d/%m/%Y")
            prods = prods if len(prods) <= 40 else prods[:38] + "…"
            key, sec, det = (f"P|{name}|{dd:%Y-%m-%d}", "💰 Premium due",
                             f"due {dd:%d %b} · {prods}" + (f" · {payflag}" if payflag else ""))
        else:
            key, sec, det = f"B|{name}|{rd.year}", "🎂 Birthday review", detail.replace("Birthday ", "bday ")
        td.register(st, key, sec, name, who, det, wa_link(c, text),
                    "⚠️ name" if c and c.get("Name to check") else "", day)
    top, left, g, shown, sf = [], 0, None, {}, None
    try:
        top, g, shown, sf = top_today(base, day)
        left = sum(1 for p in g["people"] if p["full"] not in shown and p not in top)
        if refresh:  # 1.6.9: re-post of today's list: today's TOP intros were already counted as shown
            left = sum(1 for p in g["people"] if p["full"] not in shown)
    except SystemExit as e:  # no TOP list yet: normal for a new setup
        print("TOP intros skipped:", e)
    except Exception as e:  # TOP list broken: still send the reminders
        print("TOP intros skipped:", type(e).__name__, e)
    for p in top:
        if p.get("slots") and not dry and not prepare and not refresh:  # hold their offered times so nobody else is offered them
            g["_slots"].hold(p["full"], p["slots"])
        what = p["reason"].split(";")[0]
        if p["tier"] in (8, 9) or what.startswith(("Savings", "Investment")):
            what = ""
        chk = g["key_check"](p)
        url = p["wa"] + "?text=" + urllib.parse.quote(p["msg"]) if p["wa"] else None
        td.register(st, "T|" + p["full"], "👋 New clients (TOP)", p["full"], p["first"] or p["full"].title(), what,
                    url, " · ".join(x for x in (p.get("flag", ""), ("⚠️ " + chk) if chk else "") if x), day)
    # 1.4.6: one first message per person. While a TOP intro is open, their premium / birthday items are covered
    # by it (the intro already asks to meet and, where due, mentions the premium). If the intro expires or is
    # dropped without being sent, the reminder comes back.
    open_top = {k[2:] for k, v in st["items"].items() if k.startswith("T|") and v["status"] == "open"}
    for k, v in st["items"].items():
        if k[:2] in ("P|", "B|") and v["status"] == "open" and v["name"] in open_top:
            v["status"] = "covered by intro"
        elif v["status"] == "covered by intro" and v["name"] not in open_top and \
                st["items"].get("T|" + v["name"], {}).get("status") != "done":
            v["status"] = "open"
    try:
        td.add_nudges(st, day)
    except Exception as e:
        print("Nudges skipped:", type(e).__name__, e)
    new, old = td.due_today(st, day)
    if prepare:  # 1.6.0: put today's lines on the list without posting, so the draft check (and a chat re-read)
        td.save(st)  # can fix every draft (todo_list redraft) before the real post
        return f"Prepared: {len(set(td._who(st['items'][k]) for k in new + old))} people on today's list (not posted)"
    # 1.7.0: fixed order (see the top of this file); inside each heading the soonest deadline / due date first.
    URG = SECTION_ORDER[0]
    HEAD = ["👋 New clients (TOP)", "🎂 Birthday wishes (today)", "📝 Premium reinstatement (form needed)",
            "⚠️ Premium lapsed", "⏰ Overdue, still in grace", "💰 Premium due", "🎂 Review due", "💬 They replied",
            "📌 Follow-ups", "🔁 Nudges", "👋 New clients (TOP)"]
    STAGE_RANK = {"reinstate": 2, "auto": 3, "apl": 3, "holiday": 3, "check": 3, "closed": 3, "grace": 4}
    SEC_RANK = {"👋 New clients (TOP)": 0 if C.TOP.get("first", True) else 10, "🎂 Birthday today": 1, "💰 Premium due": 5, "🎂 Birthday review": 6,
                "📌 Follow-ups": 8, "🔁 Nudge (no reply yet)": 9}

    def rank(k):
        it = st["items"][k]
        if it["section"] == URG:
            parts = (k.split("|")[3] if k.count("|") >= 3 else "").split("+")
            return min([STAGE_RANK.get(x, 3) for x in parts if x] or [3])
        if str(it.get("detail", "")).startswith("Your turn"):
            return 7
        return SEC_RANK.get(it["section"], 8)

    def prio(k):
        it = st["items"][k]
        r = rank(k)
        if it["section"] == URG:
            when = it.get("due", "9")
        elif k.startswith("P|"):
            when = k.split("|")[2]
        elif it["section"] == "👋 New clients (TOP)":
            when = ""  # TOP intros keep their own priority order
        else:
            when = it["show_from"]
        return (r, when)
    def tel(it):
        m = re.search(r"wa\.me/(\d+)|phone=(\d+)", it.get("url") or "")
        return (m.group(1) or m.group(2)) if m else None
    # A line with no number but a short name ("MEI") belongs to the one numbered person whose name starts
    # with it ("MEI TEST PERSON"); two or more matches stay apart (can't tell who).
    numbered = {}
    for v in st["items"].values():
        if v.get("status") == "open" and tel(v):
            numbered.setdefault(td._who(v), tel(v))

    def person(it):  # one person = one WhatsApp number (the same client can be on the list under two names)
        t = tel(it)
        if t:
            return ("tel", t)
        w = td._who(it)
        hits = {n for full, n in numbered.items() if full == w or full.startswith(w + " ")}
        return ("tel", hits.pop()) if len(hits) == 1 else ("name", w)
    sent_today = {person(v) for v in st["items"].values()
                  if v.get("status") == "done" and v.get("done") == str(day) and not v.get("merged")}
    sent_today |= {("name", td._who(v)) for v in st["items"].values()
                   if v.get("status") == "done" and v.get("done") == str(day) and not v.get("merged")}
    held = [k for k in new + old if (person(st["items"][k]) in sent_today or ("name", td._who(st["items"][k])) in sent_today)
            and rank(k) != 7]
    if held:
        print(f"Held until tomorrow (already messaged today): {len({person(st['items'][k]) for k in held})} people")
    rows = sorted([k for k in new + old if k not in held], key=prio)
    if not rows:
        td.save(st)
        return "Nothing to message today; no Telegram post"

    # 1.4.6: one line + one message per person: group their items, keeping the first one's place.
    for k in rows:  # 1.5.0: no past dates in a message waiting to be sent
        try:
            refresh_slots(st["items"][k], day, hold=not dry)
        except Exception as e:
            print("Slot refresh skipped:", type(e).__name__, e)
    groups, where = [], {}
    for k in rows:
        w = person(st["items"][k])  # 1.7.0: by WhatsApp number first, so one message per person a day
        if w in where:
            groups[where[w]].append(k)
        else:
            where[w] = len(groups); groups.append([k])
    rows = groups
    thread = topic_id(token, chat, base, "to-message") if not dry else None
    CH, sent, failed, nums, ids = 14, 0, 0, {}, []
    for start in range(0, len(rows), CH):
        part = rows[start:start + CH]
        head = f"<b>📲 To message — {day:%a %d %b}</b> ({len(rows)})"
        if refresh:
            head += f" · updated {datetime.datetime.now():%H:%M}"
        if len(rows) > CH:
            head += f" · part {start // CH + 1}"
        lines, buttons, section = [head], [], None
        for n, ks in enumerate(part, start + 1):
            k = ks[0]
            it = dict(st["items"][k])
            if len(ks) > 1:
                it["url"], it["detail"] = combine([st["items"][x] for x in ks])
            sec = HEAD[rank(k)]
            if sec == "👋 New clients (TOP)" and left:
                sec += f" · {left} more to come"
            if sec != section:
                section = sec
                lines += ["", f"<b>{html.escape(sec)}</b>"]
            since = f"since {datetime.date.fromisoformat(it['show_from']):%a}" if k in old else ""
            extra = " · ".join(x for x in (it["detail"], it["flag"], since, "" if it["url"] else "no mobile") if x)
            lines.append(f"{n}. {html.escape(it['label'])}" + (f" — {html.escape(extra)}" if extra else ""))
            if it["url"]:
                buttons.append({"text": f"{n}. {it['label']}", "url": it["url"]})
            nums[str(n)] = ks if len(ks) > 1 else k
        lines += ["", "Tap a name: WhatsApp opens with the message ready.",
                  "Then reply in General: <code>done 1 3</code> · <code>skip 2</code> · <code>replied Jason</code> (they replied: no nudge)"]
        msg = dict(chat_id=chat, text="\n".join(lines), parse_mode="HTML", disable_web_page_preview=True,
                   reply_markup={"inline_keyboard": [buttons[i:i + 2] for i in range(0, len(buttons), 2)]})
        if thread:
            msg["message_thread_id"] = thread
        if dry:
            print(msg["text"]); print("buttons:", len(buttons)); sent += 1; continue
        r = _call(token, "sendMessage", **msg)
        sent += bool(r.get("ok"))
        if r.get("ok"):
            ids.append((r.get("result") or {}).get("message_id"))
        failed += not r.get("ok")
        if not r.get("ok"):
            print("Telegram error:", r.get("description"))
        time.sleep(1.1)
    if dry:
        return f"DRY RUN: {len(rows)} people, nothing saved or sent"
    # 1.6.9: remember the post's message ids, so a later check the same day can replace it (--refresh)
    posted = st.setdefault("posted", {})
    old_ids = posted.get(str(day), [])
    gone, kept = 0, []
    if refresh and not failed:  # the new list is up in full: take the earlier one(s) down, one list in the topic
        for mid in old_ids:
            ok = mid and _call(token, "deleteMessage", chat_id=chat, message_id=mid).get("ok")
            gone += bool(ok)
            if not ok:
                kept.append(mid)
    elif refresh:  # a part failed: keep the old list up too, so nothing is lost
        kept = old_ids
    posted[str(day)] = [i for i in ids if i] + kept
    for d in sorted(posted)[:-7]:  # keep a week
        posted.pop(d)
    st["lists"][str(day)] = nums
    td.save(st)
    if refresh:
        note = (f"earlier list removed ({gone} message(s))" if gone else
                "earlier list could NOT be removed (posted before 1.6.9 or too old): delete it by hand"
                if not old_ids or kept else "")
        return (f"Today's list re-posted: {sent} message(s), {len(rows)} people; {note}" +
                (f", {failed} failed" if failed else ""))
    if top and sf and not failed:
        for p in top:
            shown.setdefault(p["full"], str(day))
        json.dump(shown, open(sf, "w"))
    return f"Sent to Telegram: {sent} message(s), {len(rows)} people ({len(new)} new, {len(old)} still open)" + \
           (f", {failed} failed" if failed else "")


if __name__ == "__main__":
    main()
