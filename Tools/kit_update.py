"""Tell the adviser when a newer version of the PA kit is out (1.6.4).

  ./pa kit_update            check now and print what's new (nothing printed = up to date)
  ./pa kit_update --post     the same, and post one line in Telegram General if there is a new version
  ./pa kit_update --auto     what the watchdog runs every 5 min: checks at most once a day, only 9am-9pm,
                             posts once per new version, stays silent on any problem (offline, no git...)

How: `git fetch` (reads the public kit on GitHub, sends nothing about the adviser), then compares this copy's
CHANGELOG.md with the one on GitHub. Only new version numbers are announced, so small fixes between versions
don't ping anyone; they come along with the next update. Getting the update stays their choice: they reply
"update the PA" (CLAUDE.md) or run ./update.sh / update.cmd. Remembers what it told them in
Drafts/Status/kit-update.json.
"""
import os, sys, re, json, time, subprocess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pa_config as C

ROOT = C.ROOT
STATE = os.path.join(ROOT, "Drafts", "Status", "kit-update.json")
DAY = 20 * 3600          # check at most this often in --auto
RETRY = 2 * 3600         # after a failed fetch (offline), try again this much later
HOURS = (9, 21)          # --auto only posts between 9am and 9pm


def git(*args, timeout=60):
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0", GCM_INTERACTIVE="never")  # never wait for a password prompt
    r = C.run_hidden(["git", "-C", ROOT, *args], capture_output=True, text=True, encoding="utf-8",
                     errors="replace", timeout=timeout, env=env)
    if r.returncode != 0:
        raise RuntimeError((r.stderr or r.stdout).strip()[:300])
    return r.stdout


def versions(text):
    """[(version tuple, 'x.y.z', headline)] from a CHANGELOG, newest first."""
    out, cur = [], None
    for ln in text.splitlines():
        m = re.match(r"##\s+(\d+(?:\.\d+)+)\b", ln)
        if m:
            cur = [tuple(int(x) for x in m.group(1).split(".")), m.group(1), ""]
            out.append(cur)
        elif cur is not None and not cur[2]:
            b = re.search(r"\*\*(.+?)\*\*", ln)
            if b:
                cur[2] = b.group(1).strip().rstrip(".:")
    return [tuple(v) for v in out]


def load():
    try:
        return json.load(open(STATE, encoding="utf-8"))
    except Exception:
        return {}


def save(st):
    os.makedirs(os.path.dirname(STATE), exist_ok=True)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(st, f, indent=2)


def whats_new():
    """The new versions on GitHub that this copy doesn't have yet (newest first), or []."""
    git("rev-parse", "--abbrev-ref", "@{u}")                      # no upstream (not a git copy) -> error
    git("fetch", "--quiet")
    if int(git("rev-list", "--count", "HEAD..@{u}").strip() or 0) == 0:
        return []
    try:
        mine = open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8").read()
    except OSError:
        mine = ""
    have = max((v[0] for v in versions(mine)), default=(0,))
    return [v for v in versions(git("show", "@{u}:CHANGELOG.md")) if v[0] > have]


def message(new):
    def short(t):
        return t if len(t) <= 60 else t[:57].rstrip() + "..."
    parts = [f"{v[1]} ({short(v[2])})" if v[2] else v[1] for v in new[:3]]
    if len(new) > 3:
        parts.append(f"+{len(new) - 3} more")
    return ("📦 PA update ready: " + ", ".join(parts) + '. Reply "update the PA" to get it '
            "(your own files are never touched). Details: CHANGELOG.md.")


def main():
    auto = "--auto" in sys.argv
    post = auto or "--post" in sys.argv
    st = load()
    now = time.time()
    if auto:
        if not (HOURS[0] <= time.localtime().tm_hour < HOURS[1]):
            return
        if now - st.get("checked", 0) < DAY:
            return
    try:
        new = whats_new()
    except Exception as e:
        if auto:
            st["checked"] = now - DAY + RETRY
            save(st)
            return
        sys.exit(f"Couldn't check for updates: {e}")
    st["checked"] = now
    if not new:
        save(st)
        if not auto:
            print("Up to date.")
        return
    text = message(new)
    if not post:
        save(st)
        print(text)
        return
    if st.get("told") == new[0][1]:
        save(st)
        if not auto:
            print(text + "\n(already posted in Telegram earlier)")
        return
    r = C.run_hidden(C.PY + [os.path.join(ROOT, "Tools", "telegram_post.py"), "main", text],
                     capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
    if r.returncode == 0:
        st["told"] = new[0][1]
    elif not auto:
        print("Couldn't post to Telegram: " + (r.stderr or r.stdout).strip()[:300])
    save(st)
    if not auto:
        print(text)


if __name__ == "__main__":
    main()
