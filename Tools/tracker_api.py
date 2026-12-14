"""The Planners Inc Performance Tracker, with the adviser's OWN token (1.6.7).

    ./pa tracker_api token                 save your token (you paste it at a hidden prompt; it's never shown)
    ./pa tracker_api check                 is the token there and working? (lists the tracker years)
    ./pa tracker_api call <tool> '<json>'  call one tracker tool, e.g. ./pa tracker_api call list_years '{}'
    ./pa tracker_api tools                 the tracker's tool names

Each adviser gets their own token from the tracker's owner. It is kept in a file outside the PA folder
(~/.advisor-pa/tracker-token, readable only by you), so it is never shared, never in the kit, never in a chat.
Claude never asks for it, never reads it out and never writes it anywhere else: `token` is for the adviser to run.
"""
import sys, os, json, getpass, urllib.request, urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pa_config as C

URL = (C.CFG.get("tracker") or {}).get("url") or "https://performance-tracker-chi-nine.vercel.app/api/mcp"
TOKEN_FILE = os.environ.get("PA_TRACKER_TOKEN_FILE") or os.path.join(os.path.expanduser("~"), ".advisor-pa", "tracker-token")


def token():
    try:
        t = open(TOKEN_FILE, encoding="utf-8").read().strip()
    except OSError:
        return ""
    return t


def save_token():
    print("Paste your Performance Tracker token (from the tracker's owner) and press Enter.")
    print("Nothing shows while you paste; that's normal.")
    t = getpass.getpass("Token: ").strip()
    if not t:
        sys.exit("No token given; nothing saved.")
    os.makedirs(os.path.dirname(TOKEN_FILE), exist_ok=True)
    with open(TOKEN_FILE, "w", encoding="utf-8") as f:
        f.write(t)
    try:
        os.chmod(TOKEN_FILE, 0o600)
    except OSError:
        pass
    print("Saved. Checking it works...")
    check()


def _rpc(method, params=None):
    t = token()
    if not t:
        raise RuntimeError("No tracker token yet: run ./pa tracker_api token")
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}).encode()
    req = urllib.request.Request(URL, data=body, method="POST", headers={
        "Authorization": "Bearer " + t, "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            out = r.read().decode("utf-8", "ignore")
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            raise RuntimeError("The tracker refused the token (expired or wrong): get a new one from the tracker's "
                               "owner, then ./pa tracker_api token")
        raise RuntimeError(f"Tracker error {e.code}")
    if out.startswith("event:") or "data:" in out[:20]:
        out = "\n".join(l[5:] for l in out.splitlines() if l.startswith("data:"))
    d = json.loads(out)
    if "error" in d:
        raise RuntimeError("Tracker: " + str(d["error"].get("message", d["error"])))
    return d["result"]


def call(name, args=None):
    res = _rpc("tools/call", {"name": name, "arguments": args or {}})
    txt = "".join(c.get("text", "") for c in res.get("content", []))
    if res.get("isError"):
        raise RuntimeError(f"{name}: {txt[:300]}")
    try:
        return json.loads(txt)
    except ValueError:
        return txt


def check():
    try:
        years = call("list_years")
    except Exception as e:
        print(f"Not working: {e}")
        return False
    cur = [str(y["year"]) for y in years if y.get("current")]
    print("Tracker OK. Years: " + ", ".join(f"{y['year']}" + (" (current)" if y.get("current") else "")
                                             + (" (read-only)" if not y.get("writable", True) else "") for y in years))
    return bool(cur or years)


def main():
    a = sys.argv[1:]
    cmd = a[0] if a else "check"
    if cmd == "token":
        save_token()
    elif cmd == "check":
        sys.exit(0 if check() else 1)
    elif cmd == "tools":
        try:
            print("\n".join(t["name"] for t in _rpc("tools/list")["tools"]))
        except Exception as e:
            sys.exit(f"Not working: {e}")
    elif cmd == "call" and len(a) >= 2:
        try:
            args = json.loads(a[2]) if len(a) > 2 else {}
        except ValueError:
            sys.exit("The arguments must be JSON in single quotes, e.g. '{\"date\": \"2026-12-13\"}'")
        try:
            print(json.dumps(call(a[1], args), ensure_ascii=False, indent=1))
        except Exception as e:
            sys.exit(str(e))
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
