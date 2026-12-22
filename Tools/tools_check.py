"""Does Guides/tools.md still match the tools? (1.7.0)
  ./pa tools_check     lists tools missing from the page, and commands or options that no longer exist
"""
import os, re, sys, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
page = open(os.path.join(ROOT, "Guides", "tools.md"), encoding="utf-8").read()
have = {os.path.basename(f)[:-3]: open(f, encoding="utf-8-sig").read() for f in glob.glob(os.path.join(ROOT, "Tools", "*.py"))}
bad = [f"not on the page: {n}" for n in sorted(have) if not re.search(rf"\b{n}\b", page)]
for row in page.splitlines():
    if not row.startswith("|"):
        continue
    cur = None
    for code in re.findall(r"`([^`]+)`", row):
        rest = re.sub(r'"[^"]*"|<[^>]*>', " ", code)
        first, _, after = rest.strip().partition(" ")
        if first in have:
            cur, rest = first, after
        elif cur is None:
            bad.append(f"no such tool: {first}")
            continue
        for w in re.findall(r"--[a-z-]+", rest):
            if w not in have[cur] and w[2:] not in have[cur]:
                bad.append(f"{cur}: option {w} not in the tool")
        cmd = re.match(r"\s*([a-z][a-z-]*)\b", rest)
        if cmd and not re.search(rf"""["'\b]{cmd.group(1)}\b""", have[cur]):
            bad.append(f"{cur}: command {cmd.group(1)} not in the tool")
print("\n".join(bad) if bad else f"Command list matches all {len(have)} tools ✅")
sys.exit(bool(bad))
