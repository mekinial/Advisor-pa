"""Telegram line watchdog. Run every 5 minutes in the background (Mac: launchd job "com.advisorpa.watchdog" from
./setup.sh background; Windows: Task Scheduler task "AdvisorPA watchdog" from setup.cmd background).
It restarts the line when:
  1. the line isn't running at all;
  2. it has waited 15+ min for an approval nobody answered (Drafts/Status/stuck-alert.json from tg_stuck_alert.py);
  3. it is hung: their last message started a turn, the turn never finished, and there has been no activity
     for 20+ min (read from the activity log Drafts/Office/events.jsonl, session id from tg-line.json).
After a restart the line reloads the recent chat (tg_line_hooks.py) and a "🔄 Back" line is posted in General.
Never starts a second copy. Logs to Drafts/Status/watchdog.log.
`./pa telegram_watchdog --check-login` only reports whether the sign-in has run out.
Also runs the once-a-day "PA update ready" check (Tools/kit_update.py --auto).
It also spots a line that is stuck on a start-up question (e.g. "trust this folder?") and says so once instead of
restarting it every 5 minutes, because restarting can't answer the question.
It also spots an expired Claude sign-in (every reply is "Please run /login"), says so once and restarts the line
once they have signed in again (1.6.5).
Start/stop go through Tools/line.py (Mac: hidden tmux session "pa-line"; Windows: hidden console window).
"""
import os, sys, json, time, subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pa_config as C
import line as L

ROOT = C.ROOT
ST = os.path.join(ROOT, "Drafts", "Status")
LOGF = os.path.join(ST, "watchdog.log")
STUCK = os.path.join(ST, "stuck-alert.json")
LINE = os.path.join(ST, "tg-line.json")
EVENTS = os.path.join(ROOT, "Drafts", "Office", "events.jsonl")
PY = C.PY
OFF = L.OFF                          # "./pa line stop" creates this so the watchdog leaves the line stopped
STARTUP_FLAG = os.path.join(ST, "startup-stuck.flag")
LOGIN_FLAG = os.path.join(ST, "login-expired.flag")


def log(t):
    os.makedirs(ST, exist_ok=True)
    with open(LOGF, "a", encoding="utf-8") as f:
        f.write(time.strftime("%d/%m/%Y %H:%M:%S") + "  " + t + "\n")


def line_pids():
    return L.pids()


def start():
    L.start()


def post(text):
    C.run_hidden(PY + [os.path.join(ROOT, "Tools", "telegram_post.py"), "main", text], capture_output=True, timeout=90)


def restart(reason, note):
    log(f"Telegram line {reason} - restarting")
    L.stop(keep_on=True)
    time.sleep(4)
    start()
    time.sleep(45)
    post(note)


def hung_minutes():
    """Minutes since the line's last activity, if its current turn never finished; else 0."""
    try:
        sid = json.load(open(LINE))["session_id"][:8]
        with open(EVENTS, "rb") as f:
            f.seek(0, 2); f.seek(max(0, f.tell() - 400_000))
            lines = f.read().decode("utf-8", "ignore").splitlines()[1:]
    except Exception:
        return 0
    evs = []
    for ln in lines:
        try:
            e = json.loads(ln)
        except ValueError:
            continue
        if e.get("s") == sid:
            evs.append(e)
    if not evs:
        return 0
    last_prompt = max((i for i, e in enumerate(evs) if e["ev"] == "UserPromptSubmit"), default=-1)
    if last_prompt < 0 or any(e["ev"] == "Stop" for e in evs[last_prompt:]):
        return 0
    return (time.time() - evs[-1]["t"]) / 60


def _transcript():
    """The line's own chat transcript (~/.claude/projects/<folder>/<session id>.jsonl), or None."""
    try:
        sid = json.load(open(LINE))["session_id"]
    except Exception:
        return None
    base = os.path.join(os.path.expanduser("~"), ".claude", "projects")
    try:
        for d in os.listdir(base):
            f = os.path.join(base, d, sid + ".jsonl")
            if os.path.exists(f):
                return f
    except OSError:
        pass
    return None


def login_expired():
    """True if the line's latest reply was Claude's short 'Please run /login' error (its sign-in ran out)."""
    f = _transcript()
    if not f:
        return False
    try:
        with open(f, "rb") as fh:
            fh.seek(0, 2); fh.seek(max(0, fh.tell() - 300_000))
            lines = fh.read().decode("utf-8", "ignore").splitlines()[1:]
    except OSError:
        return False
    for ln in reversed(lines):
        try:
            e = json.loads(ln)
        except ValueError:
            continue
        if e.get("type") != "assistant":
            continue
        c = (e.get("message") or {}).get("content")
        if isinstance(c, list) and any(isinstance(p, dict) and p.get("type") == "tool_use" for p in c):
            return False   # it's working (replies go out through the Telegram reply tool)
        text = " ".join(p.get("text", "") for p in c if isinstance(p, dict)) if isinstance(c, list) else str(c or "")
        if not text.strip():
            continue
        # Only Claude's own short error, not a normal reply that happens to mention /login.
        return len(text) < 200 and "Please run /login" in text
    return False


def signed_in():
    """True if `claude auth status` says they are signed in (used after an expiry alert)."""
    if os.environ.get("PA_WATCHDOG_TEST_SIGNED_IN"):
        return os.environ["PA_WATCHDOG_TEST_SIGNED_IN"] == "1"
    try:
        out = C.run_hidden([C.claude_bin(), "auth", "status"], capture_output=True, text=True, timeout=60).stdout
        return json.loads(out).get("loggedIn") is True
    except Exception:
        return False


def main():
    if os.path.exists(OFF):
        return  # they stopped the line on purpose
    if not line_pids():
        log("Telegram line was down - restarted")
        start()
        return
    # 1.6.5: when the Claude sign-in runs out, the line answers every message with "Please run /login" and nothing
    # reaches them. Restarting can't fix that: tell them once, then restart once they have signed in again.
    if login_expired():
        if os.path.exists(LOGIN_FLAG):
            if signed_in():
                os.remove(LOGIN_FLAG)
                restart("signed in again after expiry", "🔄 Back: signed in again. Resend anything I missed.")
            return
        open(LOGIN_FLAG, "w").close()
        log("Telegram line sign-in expired - told them, not restarting")
        post("⚠️ The PA's Claude sign-in ran out, so it can't reply. Fix at the computer (2 min): open a terminal, "
             "type claude, then /login, sign in and close it. The PA restarts by itself within 5 minutes.")
        return
    if os.path.exists(LOGIN_FLAG):
        os.remove(LOGIN_FLAG)
        log("Telegram line sign-in OK again")
    if os.path.exists(STUCK) and time.time() - os.path.getmtime(STUCK) > 15 * 60:
        os.remove(STUCK)
        restart("waited 15 min for an approval", "🔄 Back: a step needed your OK and nobody answered, so I skipped it "
                "and restarted. I still remember our chat; tell me if you want to retry it.")
        return
    # A copy that started after the saved session never reached SessionStart (tg_line_hooks.py writes tg-line.json),
    # so it is waiting on a start-up question in its window. Say so once; don't restart it.
    try:
        saved = json.load(open(LINE)).get("started", 0)
    except Exception:
        saved = 0
    proc = L.started_at()
    if proc and proc > saved + 60:
        if time.time() - proc > 10 * 60 and not os.path.exists(STARTUP_FLAG):
            open(STARTUP_FLAG, "w").close()
            log("Telegram line stuck at start-up (a question on screen?) - not restarting")
            post("⚠️ The Telegram line is stuck at start-up (probably a question on screen, like trusting a folder). "
                 "At the computer: ./pa line stop, then ./pa line start --visible and answer it.")
        return
    if os.path.exists(STARTUP_FLAG):
        os.remove(STARTUP_FLAG)
    m = hung_minutes()
    if m > 20:
        restart(f"hung for {m:.0f} min", "🔄 Back: I got stuck on your last message and restarted. "
                "I still remember our chat; resend it if I don't pick it up.")


def kit_update():
    """Once a day (9am-9pm): a line in General when a newer kit version is out (Tools/kit_update.py, 1.6.4).
    Its own process with a time limit, so a slow or failed check never holds up the watchdog."""
    try:
        C.run_hidden(PY + [os.path.join(ROOT, "Tools", "kit_update.py"), "--auto"], capture_output=True, timeout=150)
    except Exception:
        pass


if __name__ == "__main__":
    if "--check-login" in sys.argv:  # ./pa telegram_watchdog --check-login (1.6.5): only report, change nothing
        print("Sign-in expired: the PA's last reply was 'Please run /login'. Run claude, then /login."
              if login_expired() else "Sign-in OK (no 'Please run /login' reply from the PA)")
        sys.exit(0)
    try:
        main()
    finally:
        kit_update()
