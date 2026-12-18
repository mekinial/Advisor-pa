"""When did the last WhatsApp check run? (1.6.9)

Every WhatsApp check (the nightly scheduled task, or one the adviser asks for during the day from desktop chat or
Telegram: "check WhatsApp") reads only chats with a message since the last check finished, and updates the drafts on
the To message list. Procedure: .claude/skills/whatsapp-check/SKILL.md

  ./pa wa_check since                 last check: when and which kind
  ./pa wa_check start nightly|now     begin a check: prints the cutoff and the NEW-ROWS JS
                                      (add --dry to test: nothing is saved)
  ./pa wa_check done [--upto HH:MM|YYYY-MM-DDTHH:MM]
                                      the check finished: its start time becomes the next cutoff.
                                      Stopped early (cap, error)? --upto = time of the OLDEST chat you read,
                                      so the next check picks up the rest.

State: Drafts/Follow-ups/wa-check-last.json. Nothing here opens WhatsApp or sends anything.
"""
import sys, os, json, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, "Drafts", "Follow-ups", "wa-check-last.json")
FALLBACK_HOURS = 24  # no check recorded yet: read the last 24 h

# Runs in WhatsApp Web (Claude in Chrome javascript_tool). Reads only the chat LIST (names + time column), no clicks.
# Each row's time: "10:42" / "10:42 am" = today; "Yesterday"; a weekday = within the last week; d/m/yyyy = that day.
# Date-only rows count as the END of that day, so nothing on the cutoff day is missed. Pinned rows stay at the top
# whatever their time, which is why every row is checked, not only the first ones.
JS = r"""(()=>{const CUT=__CUT__,now=new Date(),day=new Date(now.getFullYear(),now.getMonth(),now.getDate());
const W=['sunday','monday','tuesday','wednesday','thursday','friday','saturday'];
function when(t){t=t.trim().toLowerCase();let m=t.match(/^(\d{1,2}):(\d{2})\s*([ap]\.?m\.?)?$/);
 if(m){let h=+m[1];if(m[3]){h=h%12+(m[3][0]=='p'?12:0)}return new Date(day.getTime()+h*36e5+(+m[2])*6e4)}
 if(t=='yesterday')return new Date(day.getTime()-1);
 let i=W.indexOf(t);if(i>=0){let back=(day.getDay()-i+7)%7||7;return new Date(day.getTime()-(back-1)*864e5-1)}
 m=t.match(/^(\d{1,2})\/(\d{1,2})\/(\d{2,4})$/);if(m){let y=+m[3];if(y<100)y+=2000;return new Date(y,+m[2]-1,+m[1],23,59,59)}
 return null}
const out=[],rows=[...document.querySelectorAll('#pane-side [role="row"]')];let older=0;
for(const r of rows){const L=r.innerText.split('\n').map(s=>s.trim()).filter(Boolean);if(!L.length)continue;
 let ts=null,tok='';for(const s of L.slice(1,4)){const w=when(s);if(w){ts=w;tok=s;break}}
 const unread=!!r.querySelector('[aria-label*="unread" i]');
 if(ts&&ts.getTime()<=CUT){older++;continue}
 const pin=!!r.querySelector('[aria-label="Pinned chat"]');
 out.push((ts?'NEW':'??? ')+' | '+L[0]+' | '+(tok||'no time')+(unread?' | UNREAD':'')+(pin?' | pinned':''))}
out.push('-- rows on screen: '+rows.length+', older than the cutoff: '+older+(older?' (reached the cutoff: stop scrolling)':' (scroll the list down and run again)'));
return out.join('\n')})()"""


def load():
    try:
        return json.load(open(STATE, encoding="utf-8"))
    except Exception:
        return {}


def save(d):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    tmp = STATE + ".tmp"
    json.dump(d, open(tmp, "w", encoding="utf-8"), indent=1)
    os.replace(tmp, STATE)


def fmt(t):
    return datetime.datetime.fromisoformat(t).strftime("%a %d %b %H:%M")


def cutoff(d):
    if d.get("last"):
        return datetime.datetime.fromisoformat(d["last"])
    return datetime.datetime.now().replace(second=0, microsecond=0) - datetime.timedelta(hours=FALLBACK_HOURS)


def main():
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    d = load()
    cmd = a[0]
    if cmd == "since":
        print(f"Last check: {fmt(d['last'])} ({d.get('mode', '?')} run)" if d.get("last")
              else f"No check recorded yet: next check reads the last {FALLBACK_HOURS} h")
        if d.get("pending"):
            print(f"A check started {fmt(d['pending']['at'])} ({d['pending']['mode']}) and hasn't finished (or failed).")
    elif cmd == "start":
        mode = a[1] if len(a) > 1 and not a[1].startswith("--") else "now"
        if mode == "4am":
            mode = "nightly"
        if mode not in ("nightly", "now"):
            sys.exit("mode must be nightly or now")
        cut = cutoff(d)
        now = datetime.datetime.now().replace(microsecond=0)
        if "--dry" not in a:
            d["pending"] = {"at": now.isoformat(), "mode": mode}
            save(d)
        print(f"Check started {now:%a %d %b %H:%M} ({mode}{', dry: nothing saved' if '--dry' in a else ''}).")
        print(f"Read chats with a message after: {cut:%a %d %b %H:%M}"
              + ("" if d.get("last") else f" (no earlier check recorded: last {FALLBACK_HOURS} h)"))
        print("NEW-ROWS JS (javascript_tool on the WhatsApp Web tab; NEW = read it, ??? = no time found, look at it):")
        print(JS.replace("__CUT__", str(int(cut.timestamp() * 1000))))
    elif cmd == "done":
        p = d.get("pending")
        if not p:
            sys.exit("No check in progress (run 'start' first).")
        last = p["at"]
        if "--upto" in a:
            v = a[a.index("--upto") + 1]
            last = (datetime.datetime.fromisoformat(v) if "T" in v else
                    datetime.datetime.combine(datetime.date.today(), datetime.time.fromisoformat(v))).isoformat()
            last = min(last, p["at"])
        d.update(last=last, mode=p["mode"], finished=datetime.datetime.now().replace(microsecond=0).isoformat())
        d.pop("pending", None)
        save(d)
        print(f"Check recorded. Next check reads chats after {fmt(last)}.")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
