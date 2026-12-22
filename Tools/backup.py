"""Nightly backup of your PA folder to another drive (1.7.0). Off until config.json backup.folder is set.

  ./pa backup            make today's backup now (replaces today's earlier one)
  ./pa backup --status   what's there and how old
  ./pa backup --test     restore 5 random files from the newest one to a temp folder and compare

config.json: "backup": {"folder": "D:/PA Backup"} (Mac, e.g. "/Volumes/MyDisk/PA Backup"). Use a second drive or an
external disk: a copy on the same disk is lost with it. The backup holds client data, so keep it on your own equipment;
a cloud folder only if your company's data rules allow it.

One zip a day. Keeps the last 14 days plus the first one of each of the last 6 months; removes only its own
advisor-pa-YYYY-MM-DD.zip files. Runs 5:00am with the other background jobs. ./pa health_check (morning brief) warns
when the newest one is over 2 days old.
In it: this PA folder (Data, Drafts, Forms, your settings, the kit itself), what Claude remembers for this folder, your
scheduled tasks and the client policies file. Left out: video and audio, the Python environment, sign-ins and tokens
(you sign in again after a restore), chat transcripts.
To restore: open the zip and copy the file or folder back. "PA/" = this folder, "home/" = your user folder.
"""
import os, sys, re, time, zipfile, datetime, random, tempfile, hashlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pa_config as C

HOME = os.path.expanduser("~")
DEST = C.path(C.CFG.get("backup", {}).get("folder", ""))
LOG = os.path.join(C.ROOT, "Drafts", "Status", "backup.log")
NAME = re.compile(r"^advisor-pa-(\d{4}-\d\d-\d\d)\.zip$")
CLAUDE = os.path.join(HOME, ".claude")
SOURCES = [C.ROOT, os.path.join(CLAUDE, "scheduled-tasks"), C.POLICIES_XLSX,
           os.path.join(CLAUDE, "projects", re.sub(r"[^A-Za-z0-9]", "-", C.ROOT), "memory")]
SKIP_DIR = {"node_modules", "__pycache__", ".git", ".venv", "venv"}
SKIP_EXT = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".wav", ".mp3", ".m4a", ".ogg", ".pyc", ".tmp"}
SKIP_NAME = re.compile(r"^(\.env.*|\.credentials.*|.*token.*\.(json|txt)|~\$.*|\.DS_Store)$", re.I)
STORED = {".pdf", ".png", ".jpg", ".jpeg", ".xlsx", ".docx", ".pptx", ".zip"}  # already compressed


def log(msg):
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(time.strftime("%Y-%m-%d %H:%M ") + msg + "\n")


def arcname(f):
    for root, lab in ((C.ROOT, "PA"), (HOME, "home")):
        try:
            rel = os.path.relpath(f, root)
        except ValueError:  # another drive (Windows)
            continue
        if not rel.startswith(".."):
            return lab + "/" + rel.replace(os.sep, "/")
    return "other/" + os.path.basename(f)


def original(arc):
    lab, _, rel = arc.partition("/")
    return os.path.join(C.ROOT if lab == "PA" else HOME, *rel.split("/"))


def files():
    seen = set()
    for s in SOURCES:
        if not s or not os.path.exists(s):
            continue
        for d, subs, names in (os.walk(s) if os.path.isdir(s) else [(os.path.dirname(s), [], [os.path.basename(s)])]):
            subs[:] = [x for x in subs if x.lower() not in SKIP_DIR]
            for n in names:
                f = os.path.join(d, n)
                key = os.path.realpath(f).lower()
                if key in seen or os.path.splitext(n)[1].lower() in SKIP_EXT or SKIP_NAME.match(n):
                    continue
                seen.add(key)
                yield f


def backups():
    if not DEST or not os.path.isdir(DEST):
        return []
    return sorted((m.group(1), os.path.join(DEST, n)) for n in os.listdir(DEST) if (m := NAME.match(n)))


def prune():
    have = backups()
    keep = {d for d, _ in have[-14:]}
    months = {}
    for d, _ in have:
        months.setdefault(d[:7], d)
    keep |= {months[m] for m in sorted(months)[-6:]}
    gone = [p for d, p in have if d not in keep]
    for p in gone:
        os.remove(p)
    return len(gone)


def make():
    if not DEST:
        sys.exit("Backup is off: set config.json backup.folder to a folder on another drive first.")
    inside = os.path.normcase(os.path.realpath(DEST) + os.sep).startswith(os.path.normcase(os.path.realpath(C.ROOT) + os.sep))
    if inside:
        sys.exit("Backup folder is inside the PA folder: pick one on another drive.")
    if not os.path.isdir(os.path.dirname(DEST)):  # e.g. the external disk isn't plugged in: don't make the folder elsewhere
        log("FAILED: backup drive not found"); sys.exit(f"Backup failed: {os.path.dirname(DEST)} not found (drive not connected?)")
    part = None
    t, n, missed = time.time(), 0, []
    try:
        os.makedirs(DEST, exist_ok=True)
        out = os.path.join(DEST, f"advisor-pa-{datetime.date.today()}.zip")
        part = out + ".part"
        with zipfile.ZipFile(part, "w", zipfile.ZIP_DEFLATED, compresslevel=3) as z:
            for f in files():
                kind = zipfile.ZIP_STORED if os.path.splitext(f)[1].lower() in STORED else zipfile.ZIP_DEFLATED
                try:
                    with open(f, "rb") as h:
                        data = h.read()
                    info = zipfile.ZipInfo(arcname(f), time.localtime(max(os.path.getmtime(f), 315619200))[:6])
                    z.writestr(info, data, kind, 3)
                    n += 1
                except OSError as e:
                    missed.append(f"{os.path.basename(f)} ({type(e).__name__})")
        with zipfile.ZipFile(part) as z:
            bad = z.testzip()
        if bad or n < 20:
            raise RuntimeError(f"check failed: {bad or f'only {n} files'}")
        os.replace(part, out)  # the earlier one stays until the new one is checked
    except Exception as e:
        if part and os.path.exists(part):
            os.remove(part)
        log(f"FAILED: {type(e).__name__} {e}")
        sys.exit(f"Backup failed: {e}")
    gone = prune()
    msg = (f"ok {os.path.basename(out)}: {n} files, {os.path.getsize(out) / 1e6:.0f} MB, {time.time() - t:.0f} s"
           + (f", {gone} old removed" if gone else "")
           + (f", {len(missed)} in use and skipped: {', '.join(missed[:5])}" if missed else ""))
    log(msg)
    print(msg)


def problem(now=None):
    """One line for the health check, or None (also None when backups are off)."""
    if not DEST:
        return None
    have = backups()
    if not have:
        return "no backup of your PA folder found (./pa backup; is the backup drive connected?)"
    age = ((now or datetime.date.today()) - datetime.date.fromisoformat(have[-1][0])).days
    return f"last backup is {age} days old (see Drafts/Status/backup.log)" if age > 2 else None


def unchanged(info, f):
    """Not edited since it was backed up (the backup's own log always is: its last line is written after the zip)."""
    return os.path.normcase(f) != os.path.normcase(LOG) and os.path.getmtime(f) <= time.mktime(info.date_time + (0, 0, -1)) + 2


def test():
    if not backups():
        sys.exit("No backup to test yet: ./pa backup")
    d, p = backups()[-1]
    with zipfile.ZipFile(p) as z, tempfile.TemporaryDirectory() as tmp:
        names = [i.filename for i in z.infolist() if not i.filename.startswith("other/") and os.path.exists(original(i.filename))
                 and unchanged(i, original(i.filename))]
        pick, ok = random.sample(names, min(5, len(names))), 0
        for i in pick:
            with open(z.extract(i, tmp), "rb") as a, open(original(i), "rb") as b:
                ok += hashlib.md5(a.read()).digest() == hashlib.md5(b.read()).digest()
    print(f"restored {len(pick)} random files from {d}: {ok} of {len(pick)} identical to the originals"
          + ("" if ok == len(pick) else ": NOT OK, make a new backup and test again"))


if __name__ == "__main__":
    if "--status" in sys.argv:
        for d, p in backups():
            print(d, f"{os.path.getsize(p) / 1e6:.0f} MB")
        print("Backup is off (config.json backup.folder is empty)" if not DEST else problem() or "Backup is up to date ✅")
    elif "--test" in sys.argv:
        test()
    else:
        make()
