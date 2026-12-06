"""Client meetings with no after-meeting notes yet (1.6.0: without notes, the pipeline and follow-ups fall behind).

The morning brief lists the client meetings of the last 2 days from the calendar and asks this which have no notes.
Each meeting is asked about ONCE ("📝 No notes yet: Alex (Thu 3pm). Voice note when free?").

  ./pa notes_due check "YYYY-MM-DD|First name|when" ["YYYY-MM-DD|First name|when" ...]
      prints the ones with no Drafts/Meetings/<date>-<first name>-notes.md (or transcript) and not asked before
  ./pa notes_due asked "YYYY-MM-DD|First name" [...]   remember they were asked about
State: Drafts/Meetings/notes-asked.txt
"""
import os, sys, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MEET = os.path.join(ROOT, "Drafts", "Meetings")
ASKED = os.path.join(MEET, "notes-asked.txt")


def asked():
    try:
        return {l.strip().lower() for l in open(ASKED, encoding="utf-8") if l.strip()}
    except FileNotFoundError:
        return set()


def has_notes(date, first):
    for f in glob.glob(os.path.join(MEET, f"{date}-*")):
        b = os.path.basename(f).lower()
        if first.lower() in b and ("notes" in b or "transcript" in b):
            return True
    return False


def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("check", "asked"):
        sys.exit(__doc__)
    if a[0] == "check":
        done = asked()
        out = []
        for x in a[1:]:
            parts = [p.strip() for p in x.split("|")]
            if len(parts) < 2:
                sys.exit(f'"{x}": use "YYYY-MM-DD|First name|when"')
            date, first, when = parts[0], parts[1], (parts[2] if len(parts) > 2 else "")
            if not has_notes(date, first) and f"{date}|{first}".lower() not in done:
                out.append(f"{first} ({when or date})")
        print("📝 No notes yet: " + ", ".join(out) + ". Voice note when free?" if out else "All meetings have notes.")
    else:
        os.makedirs(MEET, exist_ok=True)
        with open(ASKED, "a", encoding="utf-8") as f:
            for x in a[1:]:
                f.write("|".join(p.strip() for p in x.split("|")[:2]) + "\n")
        print(f"Remembered {len(a) - 1}")


if __name__ == "__main__":
    main()
