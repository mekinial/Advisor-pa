"""Morning health check (1.6.0): did the night and morning jobs actually run?

A failed run used to be silent: the adviser only noticed when a list didn't arrive. This reads the evidence each job
leaves behind and prints one line per problem, or "All ran" when everything is fine. The morning brief runs it and
adds a "⚠️ Systems" line ONLY when something is wrong (low noise).

  ./pa health_check            human lines (exit 0 = all fine, 1 = problems)
  ./pa health_check --json     same as JSON (for the morning brief)

Checks (today):
  - Nightly WhatsApp check (only if config.json whatsapp.enabled): a follow-up "WhatsApp" start + done line on the
    status board before 8am; "chats not opened" / "couldn't" / a needs line = it ran but couldn't read WhatsApp
    (Chrome closed, logged out, computer asleep).
  - Daily To message list (from 08:15): a follow-up "To message list" done line on the status board, or the
    daily_reminders last-post.json / last-run marker = today; "not sent" / "not re-read" / a needs line = partly failed.
  - Drive copies (only if config.json drive_sync lists files): not older than the local file by more than 30 min.
  - Backup (1.7.0, only if config.json backup.folder is set): the newest one is at most 2 days old.
  - Morning brief (1.6.1): a coordinator "Morning brief posted" done line. `--only brief` checks YESTERDAY's brief;
    the daily To message task runs that, so a brief that froze is caught the next morning, not weeks later.
Nothing here sends anything; it only reads files.
"""
import os, time, sys, json, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOARD = os.path.join(ROOT, "Drafts", "Status", "board.jsonl")
LAST_RUN = os.path.join(ROOT, "Drafts", "Reminders", "last-run.txt")
LAST_POST = os.path.join(ROOT, "Drafts", "Reminders", "last-post.json")
sys.path.insert(0, os.path.join(ROOT, "Tools"))
import pa_config as C  # noqa: E402


def board_today(day=None):
    today = day or datetime.date.today()
    out = []
    try:
        for line in open(BOARD, encoding="utf-8"):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            t = datetime.datetime.fromtimestamp(r.get("t", 0))
            if t.date() == today:
                r["dt"] = t
                out.append(r)
    except FileNotFoundError:
        pass
    return out


def check_whatsapp(rows):
    if not C.CFG.get("whatsapp", {}).get("enabled"):
        return None
    mine = [r for r in rows if r.get("agent") == "follow-up" and r["dt"].hour < 8]
    starts = [r for r in mine if r["kind"] == "start" and "whatsapp" in r["what"].lower()]
    if not starts:
        return "Nightly WhatsApp check didn't start (computer asleep or Claude app closed?)"
    after = [r for r in mine if r["dt"] >= starts[-1]["dt"] and r["kind"] in ("done", "needs")]
    if not after:
        return "Nightly WhatsApp check started but never finished"
    last = after[-1]
    low = last["what"].lower()
    if last["kind"] == "needs" or "not opened" in low or "couldn't" in low or "logged out" in low:
        return f"Nightly WhatsApp check ran but had a problem: {last['what'][:120]}"
    return None


def check_list(rows):
    now = datetime.datetime.now()
    if now.hour < 8 or (now.hour == 8 and now.minute < 15):
        return None
    try:  # 1.7.0: what daily_reminders itself recorded: a crash or a half-sent list shows even if nobody logged it
        post = json.load(open(LAST_POST, encoding="utf-8"))
    except Exception:
        post = {}
    if post.get("date") == str(datetime.date.today()) and not post.get("ok"):
        how = "went out only partly" if str(post.get("what", "")).startswith("Sent") else "did NOT go out on Telegram"
        return f"Today's To message list {how}: {str(post.get('what', ''))[:120]}"
    done = [r for r in rows if r.get("agent") == "follow-up" and r["kind"] in ("done", "needs")
            and "to message" in r["what"].lower()]
    marker = ""
    try:
        marker = open(LAST_RUN, encoding="utf-8").read().strip()
    except FileNotFoundError:
        pass
    if not done and marker != str(datetime.date.today()):
        return "Today's To message list didn't run"
    if done:
        low = done[-1]["what"].lower()
        if "not sent" in low or "not re-read" in low or done[-1]["kind"] == "needs":
            return f"Today's To message list had a problem: {done[-1]['what'][:120]}"
    return None


def check_drive():
    try:
        import drive_sync as ds
    except Exception as e:
        return f"Drive check couldn't load drive_sync.py ({e})"
    if not ds.FILES:          # no Drive sync set up: nothing to check
        return None
    drive = ds.my_drive()
    if not drive:
        return "Google Drive for desktop isn't running: your files aren't syncing to Drive"
    for src, folder in ds.FILES.items():
        dst = os.path.join(drive, folder, os.path.basename(src))
        if not os.path.exists(src):
            return f"local file missing: {os.path.basename(src)}"
        if not os.path.exists(dst):
            return f"Drive copy missing: {os.path.basename(src)}"
        lag = os.path.getmtime(src) - os.path.getmtime(dst)
        if lag > 30 * 60:
            return f"Drive copy of {os.path.basename(src)} is {lag / 3600:.1f} h behind the computer's copy (sync job stuck?)"
    return None


def check_backup():
    try:
        import backup
        p = backup.problem()
        return f"Backup: {p}" if p else None
    except Exception as e:
        return f"Backup check failed ({type(e).__name__})"


def brief_runs(day):
    """(finished, cut off) morning-brief runs that started on `day`, read from Claude's run logs (1.6.2: the brief
    doesn't always log its done line, so the logs are the evidence)."""
    import glob, re
    tag = re.compile(r'scheduled-task name=\\?"morning-brief\\?"')
    fin = stop = 0
    for f in glob.glob(os.path.join(os.path.expanduser("~"), ".claude", "projects", "*", "*.jsonl")):
        try:
            if os.path.getmtime(f) < time.time() - 3 * 86400 or os.path.getsize(f) > 30_000_000:
                continue
            with open(f, encoding="utf-8", errors="replace") as fh:
                head = [next(fh, "") for _ in range(12)]
            line = next((l for l in head if tag.search(l)), None)
            if not line:
                continue
            ts = json.loads(line).get("timestamp", "")
            if datetime.datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().date() != day:
                continue
            with open(f, "rb") as fh:
                fh.seek(max(0, os.path.getsize(f) - 40000))
                tail = fh.read().decode("utf-8", "replace")
        except Exception:
            continue
        msgs = []
        for ln in tail.splitlines():
            try:
                d = json.loads(ln)
            except Exception:
                continue
            if d.get("type") in ("user", "assistant"):
                msgs.append(json.dumps(d, ensure_ascii=False))
        cut = any("doesn't want to proceed" in m or "[Request interrupted" in m or '"isApiErrorMessage": true' in m
                  for m in msgs[-3:])
        stop += cut
        fin += not cut
    return fin, stop


def check_brief(day):
    rows = board_today(day)
    ok = [r for r in rows if r.get("agent") == "coordinator" and r["kind"] == "done"
          and "morning brief posted" in r["what"].lower()]
    if not ok and brief_runs(day)[0]:
        return None
    if not ok:
        when = "yesterday" if day < datetime.date.today() else "today"
        return f"Morning brief didn't post {when} (open its last run in Scheduled tasks to see where it stopped)"
    return None


def main():
    if "--only" in sys.argv and sys.argv[sys.argv.index("--only") + 1:][:1] == ["brief"]:
        probs = [p for p in (check_brief(datetime.date.today() - datetime.timedelta(days=1)),) if p]
    else:
        rows = board_today()
        probs = [p for p in (check_whatsapp(rows), check_list(rows), check_drive(), check_backup()) if p]
    if "--json" in sys.argv:
        print(json.dumps({"ok": not probs, "problems": probs}, ensure_ascii=False))
    else:
        print("All ran ✅" if not probs else "\n".join("⚠️ " + p for p in probs))
    sys.exit(1 if probs else 0)


if __name__ == "__main__":
    main()
