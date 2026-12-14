"""What happens when a premium is overdue, per GE plan family (kit 1.6.6, from 11 Dec 2026).

Every number here comes from the GE Product / Guidelines libraries (sources listed per rule). Used by
daily_reminders.py to tell the adviser,
for an overdue premium, whether the client can still just pay, or now needs the reinstatement form as well, and by
when. Internal: the sources marked 🔒 are never quoted to clients; the client drafts use plain words only.

stage(product, due, today) -> dict(stage, act_by, note, client, form) or None for general insurance.
Stages: grace (just pay) · auto (lapsed, but paying within 14 days of the lapse notice brings it back, no form)
· reinstate (form + missed premium) · apl (cash value plan: GE may cover it with a policy loan, else it lapses)
· holiday (account value plan: premium holiday, cover runs on the account value) · closed (window over)
· check (plan's terms not in the files).
"""
import calendar
import datetime

FORM_LIFE, FORM_AH, FORM_LTC = "CS101", "CS231", "CS604"
SRC_AH = "A&H Freelook, Grace & Reinstatement Table (🔒, 1 Apr 2024)"
SRC_LIFE = "Reinstatement of Life Policy guideline (🔒, Jan 2024): auto-reinstatement if paid within 14 days of the lapse run"

# (name contains, rule). First match wins, so the specific names come first.
# kind: term = lapses after grace · apl = cash value (APL) · account = premium holiday · ah = accident & health
#       (form CS231) · health = SupremeHealth · ltc = CareShield / ElderShield · unknown = not in the files
# window: ("from_due", days) | ("after_grace", days) | ("from_lapse_months", n)
RULES = [
    ("GOGREAT", dict(kind="unknown", grace=30, src="GoGreat Term Life PIP has no reinstatement clause in the files")),
    ("COMPLETE FLEXI LIVING", dict(kind="unknown", grace=30, src="not in the Product Library")),
    ("LIVING ASSUR", dict(kind="unknown", grace=30, src="Living Assurance Policy Plus: only a PIS, no grace/reinstatement wording")),
    ("SUPREMEHEALTH", dict(kind="health", grace=60, window=("from_due", 365), form="(GSH form: confirm on Lifehub)",
                           src=SRC_AH + ": grace 60 days, reinstate within 1 year of the due date (renewals on/after 1 Feb 2024)")),
    ("TOTALCARE", dict(kind="ah", grace=30, window=("after_grace", 15), form=FORM_AH, alt_window=("from_due", 365),
                       src="GREAT TotalCare contract GTC02/24 (✅): reinstate within 15 days after the grace period. "
                           "Newer contracts (GTC11/25R, GTC2 04/26) allow 1 year from the renewal date: check this client's version on Lifehub")),
    ("HOSPITAL CASH", dict(kind="ah", grace=30, window=("after_grace", 15), form=FORM_AH,
                           src="GREAT Hospital Cash contract 06/23 cl. 6.1 (✅): 15 days after the grace period (the 2024 A&H table says 60 days from due; contract used)")),
    ("MEDICASH", dict(kind="ah", grace=30, window=("after_grace", 15), form=FORM_AH,
                      src="Supreme MediCash policy wording cl. 6.1 (PIP): 15 days after the grace period")),
    ("PINKLIFE", dict(kind="ah", grace=30, window=("from_due", 180), form=FORM_AH, src=SRC_AH + ": 180 days from due")),
    ("CARESHIELD", dict(kind="ltc", grace=75, window=("after_grace", 180), form=FORM_LTC,
                        src="GREAT CareShield Supreme contract cl. 5.3 and 7.1 (✅): grace 75 days, reinstate within 180 days after it")),
    ("ELDERSHIELD", dict(kind="ltc", grace=75, window=("after_grace", 180), form=FORM_LTC,
                         src="ElderShield PIP cl. 9.2-9.3: grace 75 days, reinstate within 180 days after it")),
    ("ACCIDENTCARE", dict(kind="ah", grace=30, window=("from_due", 90), form=FORM_AH, src=SRC_AH + ": 90 days from due")),
    ("PROTECTOR", dict(kind="ah", grace=30, window=("from_due", 90), form=FORM_AH,
                       src=SRC_AH + ": Essential/Golden/Junior/Personal Protector and Protector Active, 90 days from due")),
    ("GREAT TERM", dict(kind="term", grace=30, window=("from_lapse_months", 6), form=FORM_LIFE,
                        src="GREAT Term / GREAT Term 2 contract cl. 7 and 9 (✅): 30 days' grace, reinstate within 6 months of lapse. " + SRC_LIFE)),
    ("FAMILY CARE", dict(kind="term", grace=30, window=("from_lapse_months", 6), form=FORM_LIFE,
                         src="GREAT Family Care contract cl. 7 and 9 (✅): 30 days' grace, 6 months. " + SRC_LIFE)),
    ("WEALTH MULTIPLIER", dict(kind="apl", grace=30, window=("from_lapse_months", 6), form=FORM_LIFE,
                               src="GREAT Wealth Multiplier 3 PIP Section D (🔒): APL if enough cash value, else lapse; reinstate within 6 months")),
    ("MULTIPLIER", dict(kind="apl", grace=30, window=("from_lapse_months", 36), form=FORM_LIFE,
                        src="Supreme Multiplier Series PIP (🔒) p.89 and p.92: APL if enough cash value, else lapse; reinstate within 3 years")),
    ("FLEXI CASHBACK", dict(kind="apl", grace=30, window=("from_lapse_months", 36), form=FORM_LIFE,
                            src="Flexi Cashback contract (✅) cl. 8: lapses unless it has a surrender value; reinstate within 3 years")),
    ("LIFE ADVANTAGE", dict(kind="account", grace=30, window=("from_lapse_months", 36), form=FORM_LIFE,
                            src="GREAT Life Advantage / III contract cl. 7.7, 9 and 40 (✅): unpaid after grace = premium holiday; lapses only "
                                "if the account value runs out; reinstate within 3 years. GLA 4: the no-lapse guarantee stops if premiums "
                                "aren't paid in the first 10 years (Product Summary p.32)")),
    ("WEALTH ADVANTAGE", dict(kind="account", grace=30, window=("from_lapse_months", 6), form=FORM_LIFE,
                              src="GREAT Wealth Advantage 2/3/4 contract (✅) reinstatement clause: premium holiday; lapses only if the "
                                  "account value runs out; reinstate within 6 months")),
    ("SUPREMELIFE", dict(kind="account", grace=30, window=("from_lapse_months", 36), form=FORM_LIFE,
                         src="GreatLink SupremeLife contract cl. 13 and 16 (✅): ends only if the investment value is nil; reinstate within 3 years")),
]


def rule(product):
    p = str(product or "").upper()
    for key, r in RULES:
        if key in p:
            return r
    return dict(kind="unknown", grace=30, src="plan not matched in premium_rules.py")


def _months(d, n):
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    return datetime.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def window_end(r, due):
    w = r.get("window")
    if not w:
        return None
    grace_end = due + datetime.timedelta(r["grace"])
    if w[0] == "from_due":
        return due + datetime.timedelta(w[1])
    if w[0] == "after_grace":
        return grace_end + datetime.timedelta(w[1])
    return _months(grace_end + datetime.timedelta(1), w[1])  # from_lapse_months


def d(x):
    return f"{x.day} {x:%b %Y}"


def stage(product, due, today, lapsed=False):
    """Where an overdue premium stands today. None for general insurance (renewals, not reinstatement).
    lapsed=True (13 Dec 2026): GE's file already shows the plan as Lapsed, so "just pay" / premium holiday / APL no
    longer apply: it's reinstatement (form + premium) while the window is open, else closed."""
    r = rule(product)
    grace_end = due + datetime.timedelta(r["grace"])
    wend = window_end(r, due)
    form = r.get("form", "")
    out = dict(rule=r, grace_end=grace_end, window_end=wend, form=form, src=r["src"])
    if lapsed:
        k = r["kind"]
        if k == "unknown":
            return dict(out, stage="check", act_by=None, note="❓ GE shows it lapsed, terms not in files: check Lifehub")
        auto_end = grace_end + datetime.timedelta(15)
        if k == "term" and grace_end < today <= auto_end:
            return dict(out, stage="auto", act_by=auto_end,
                        note=f"⚠️ lapsed, pay full by ~{d(auto_end)} (14 days from lapse notice): no form")
        if wend and today <= wend:
            return dict(out, stage="reinstate", act_by=wend,
                        note=f"📝 GE shows it lapsed: form {form} + premium by {d(wend)}")
        return _closed(out, r, due, today, wend)
    if today <= grace_end:
        return dict(out, stage="grace", act_by=grace_end, note=f"✅ just pay by {d(grace_end)} (grace)")
    k = r["kind"]
    if k == "unknown":
        return dict(out, stage="check", act_by=None, note=f"❓ grace ended {d(grace_end)}, terms not in files: check Lifehub")
    if k == "account":
        return dict(out, stage="holiday", act_by=None,
                    note=f"✅ just pay (premium holiday since {d(grace_end)}; form {form} only if GE lapsed it)")
    if k == "apl":
        return dict(out, stage="apl", act_by=None,
                    note=f"❓ APL or lapsed since {d(grace_end)}: check Lifehub (lapsed → pay within 14 days of notice, "
                        f"then {form} by ~{d(wend)})")
    if k == "term":
        auto_end = grace_end + datetime.timedelta(15)
        if today <= auto_end:
            return dict(out, stage="auto", act_by=auto_end,
                        note=f"⚠️ lapsed, pay full by ~{d(auto_end)} (14 days from lapse notice): no form")
    if wend and today <= wend:
        return dict(out, stage="reinstate", act_by=wend, note=f"📝 lapsed: form {form} + premium by {d(wend)}")
    return _closed(out, r, due, today, wend)


def _closed(out, r, due, today, wend):
    """Past the reinstatement window. A plan whose newer contract versions allow longer (alt_window) is a check."""
    alt = r.get("alt_window")  # 13 Dec 2026: e.g. TotalCare: newer contracts allow 1 year from the renewal date
    if alt and wend:
        aend = window_end(dict(r, window=alt), due)
        if today <= aend:
            return dict(out, stage="check", act_by=aend,
                        note=f"❓ {d(wend)} window over on the older contract; newer versions allow until {d(aend)}: "
                            "check this client's version on Lifehub")
    return dict(out, stage="closed", act_by=None,
                note=f"⛔ reinstatement window ended {d(wend)}: new application" if wend else "❓ check Lifehub")


def client_sentence(st, products):
    """One or two plain sentences for the WhatsApp draft (no form codes, no clause talk)."""
    s, ab = st["stage"], st.get("act_by")
    if s == "grace":
        return (f"It's still within the grace period, so paying by {d(ab)} keeps your {products} "
                "going as usual, no forms needed.")
    if s == "auto":
        return (f"Your {products} would have lapsed after the grace period, but if the full amount is paid within "
                f"14 days of Great Eastern's lapse letter (around {d(ab)}), it comes back on its own, no forms needed. "
                "The PayNow QR code on the letter is the fastest way.")
    if s == "reinstate":
        return (f"Your {products} has lapsed, so to bring it back we'll need a short reinstatement form with some "
                f"health questions, plus the missed premium. This has to be done by {d(ab)}, but the sooner the "
                "better, as anything that happens before it's reinstated isn't covered. I can prepare the form for you.")
    if s == "apl":
        return (f"Once the grace period is over, Great Eastern may cover the premium for your {products} with a loan "
                "from the plan's cash value, which builds up interest. Paying it soon keeps things simple.")
    if s == "holiday":
        return (f"Your {products} is now on a premium holiday, so the plan's charges are being taken from its "
                "value. Paying the premium gets it back on track, no forms needed.")
    return ""  # check / closed: the adviser decides what to say
