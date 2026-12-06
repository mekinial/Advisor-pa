"""Learn from what the adviser actually sends (1.6.0).

The nightly WhatsApp check (when it reads chats) sees the adviser's sent messages. When it reads a chat where they
sent a message since we drafted one for that person, it logs the pair (our draft vs what they sent). Once a week the
Sunday run reads the report and writes up to 3 short, dated patterns into Voice.md ("## Learned from what you sent"),
only patterns seen in 2+ pairs. Drafts then need less editing. Local only, internal: never shown to clients.

  ./pa draft_learn log "<name>" "<what you sent>" [--date YYYY-MM-DD]
      pairs it with that person's newest draft from the To message list (last 14 days); skips if there is none,
      or if this exact message was logged already
  ./pa draft_learn report [--days 7] [--mark]
      pairs since the last report: how many were sent as-is / lightly edited / rewritten, length and emoji habits,
      then each pair (draft → sent) for the reader to spot patterns. --mark = remember this report was read
  ./pa draft_learn stats     totals so far

File: Drafts/Follow-ups/draft-vs-sent.jsonl. Never log NRIC, policy numbers, bank or health details: if the sent
message has any, don't log it.
"""
import os, sys, json, re, difflib, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "Drafts", "Follow-ups", "draft-vs-sent.jsonl")
MARK = os.path.join(ROOT, "Drafts", "Follow-ups", "draft-vs-sent.mark")
sys.path.insert(0, os.path.join(ROOT, "Tools"))
import todo_list as td  # noqa: E402

EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")


def rows():
    try:
        return [json.loads(l) for l in open(LOG, encoding="utf-8") if l.strip()]
    except FileNotFoundError:
        return []


def newest_draft(st, name):
    people, bad = td.resolve_refs(st, [name])
    if len(people) != 1:
        return None, (bad[0] if bad else f"'{name}' matches no one on the list")
    who = people[0]
    since = str(datetime.date.today() - datetime.timedelta(days=14))
    cands = [it for it in st["items"].values() if td._who(it) == who and it.get("draft")
             and max(it.get("done", ""), it.get("checked", ""), it.get("show_from", ""), it.get("added", "")) >= since]
    if not cands:
        return None, f"no draft for {who} in the last 14 days"
    it = max(cands, key=lambda i: (i.get("done", ""), i.get("checked", ""), i.get("show_from", "")))
    return (who, it), None


def kind(r):
    s = r["similarity"]
    return "as-is" if s >= 0.9 else "light edit" if s >= 0.6 else "rewrote"


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cmd = a[0]
    if cmd == "log":
        if len(a) < 3:
            sys.exit('usage: log "<name>" "<what you sent>" [--date YYYY-MM-DD]')
        date = str(datetime.date.today())
        if "--date" in a:
            i = a.index("--date"); date = a[i + 1]; del a[i:i + 2]
        name, sent = a[1], a[2].strip()
        st = td.load()
        hit, err = newest_draft(st, name)
        if err:
            print("Not logged:", err); return
        who, it = hit
        if any(r["who"] == who and r["sent"] == sent for r in rows()):
            print("Already logged"); return
        draft = it["draft"].strip()
        r = {"date": date, "who": who, "line": it.get("detail", ""), "draft": draft, "sent": sent,
             "similarity": round(difflib.SequenceMatcher(None, draft.lower(), sent.lower()).ratio(), 2)}
        os.makedirs(os.path.dirname(LOG), exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"Logged {who}: {kind(r)} (similarity {r['similarity']})")
    elif cmd in ("report", "stats"):
        days = int(a[a.index("--days") + 1]) if "--days" in a else 7
        allr = rows()
        if cmd == "stats":
            sel = allr
        else:
            last = open(MARK, encoding="utf-8").read().strip() if os.path.exists(MARK) else ""
            since = max(last, str(datetime.date.today() - datetime.timedelta(days=days)))
            sel = [r for r in allr if r["date"] > since or (not last and r["date"] >= since)]
        if not sel:
            print("No draft/sent pairs to learn from yet."); return
        k = {}
        for r in sel:
            k[kind(r)] = k.get(kind(r), 0) + 1
        avg = lambda xs: sum(xs) / len(xs)
        print(f"{len(sel)} pairs: " + ", ".join(f"{v} {n}" for n, v in k.items()))
        print(f"length: drafts {avg([len(r['draft']) for r in sel]):.0f} chars, sent {avg([len(r['sent']) for r in sel]):.0f}")
        print(f"emojis per message: drafts {avg([len(EMOJI.findall(r['draft'])) for r in sel]):.1f}, "
              f"sent {avg([len(EMOJI.findall(r['sent'])) for r in sel]):.1f}")
        print(f"question marks: drafts {avg([r['draft'].count('?') for r in sel]):.1f}, sent {avg([r['sent'].count('?') for r in sel]):.1f}")
        if cmd == "report":
            for r in sel:
                if kind(r) != "as-is":
                    print(f"\n## {r['who']} ({r['date']}, {kind(r)})\n  draft: {r['draft']}\n  sent:  {r['sent']}")
            if "--mark" in a:
                open(MARK, "w", encoding="utf-8").write(max(r["date"] for r in sel))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
