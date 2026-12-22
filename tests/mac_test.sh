#!/bin/bash
# Automatic Mac test of the kit. GitHub runs it on a fresh Mac for every push (.github/workflows/mac-test.yml).
#
# It pretends the adviser is set up and logged in, with made-up data only:
#   - a fake WhatsApp desktop chat database (tests/make_fake_whatsapp.py: 4 test chats + 1 group)
#   - a fake Telegram on this machine (tests/fake_telegram.py) that records what the PA tries to post
# Nothing reaches the real WhatsApp or Telegram, and no real client data is used.
#
# What it can't test: the real WhatsApp / Telegram logins, Claude Code itself, Chrome / WhatsApp Web, and the
# macOS permission pop-ups (Full Disk Access). Those still need one check on a real adviser's Mac
# (./pa whatsapp_scan test).
#
#   bash tests/mac_test.sh            full test (Mac: also runs ./setup.sh and the background jobs)
#   bash tests/mac_test.sh --quick    skip ./setup.sh (use an existing Python), e.g. to try it on Windows
set -u
KIT="$(cd "$(dirname "$0")/.." && pwd)"
QUICK=0; [ "${1:-}" = "--quick" ] && QUICK=1
MAC=0; [ "$(uname)" = "Darwin" ] && MAC=1
PASS=0; FAIL=0; FAILED=()

ok()   { PASS=$((PASS + 1)); printf "  \033[32mPASS\033[0m %s\n" "$1"; }
bad()  { FAIL=$((FAIL + 1)); FAILED+=("$1"); printf "  \033[31mFAIL\033[0m %s\n" "$1"; [ -n "${2:-}" ] && printf "%s\n" "$2" | sed 's/^/       /' | head -15
         # On GitHub: also show it as an error note on the run page (readable without signing in)
         if [ -n "${GITHUB_ACTIONS:-}" ]; then
           local d; d=$(printf "%s" "${2:-}" | tail -8 | tr '\n' '|' | sed 's/%/%25/g' | cut -c1-900)
           echo "::error title=Mac test: $1::${d:-no output}"
         fi; }
step() { printf "\n\033[1m%s\033[0m\n" "$1"; }
# expect "<name>" "<text that must appear>" <command...>
expect() {
  local name="$1" want="$2"; shift 2
  local out; out=$("$@" 2>&1); local rc=$?
  if echo "$out" | grep -q -- "$want" && ! echo "$out" | grep -q "Traceback"; then ok "$name"; else bad "$name (exit $rc)" "$out"; fi
}

# ---------------------------------------------------------------- a throwaway copy and a throwaway home folder
T="$(mktemp -d)"; PA="$T/pa"; FAKEHOME="$T/home"
mkdir -p "$PA" "$FAKEHOME"
(cd "$KIT" && tar --exclude=.git --exclude=.venv --exclude=__pycache__ -cf - .) | (cd "$PA" && tar -xf -)
cd "$PA"
echo "Test copy: $PA"

step "1. Setup (./setup.sh)"
if [ $MAC = 1 ] && [ $QUICK = 0 ]; then
  out=$(./setup.sh 2>&1); rc=$?
  [ $rc = 0 ] && echo "$out" | grep -q "Setup done" && ok "setup.sh finished" || bad "setup.sh (exit $rc)" "$(echo "$out" | tail -20)"
  [ -x .venv/bin/python ] && ok "Python environment made" || bad "no .venv/bin/python"
  .venv/bin/python -c "import openpyxl, pypdf, markdown, numpy" 2>/dev/null && ok "Python packages import" || bad "Python packages missing"
  command -v tmux >/dev/null && ok "tmux installed" || bad "tmux missing"
else
  mkdir -p Data/Clients Drafts/Follow-ups Drafts/Status Drafts/Reminders Forms/Blank
  cp config.example.json config.json
  cp templates/pipeline-TEMPLATE.csv Data/pipeline.csv
  cp "templates/Client Policies TEMPLATE.xlsx" "Data/Client Policies.xlsx"
  echo "  (skipped: --quick or not a Mac)"
fi
for f in config.json Data/pipeline.csv "Data/Client Policies.xlsx" Drafts/Status; do [ -e "$f" ] && ok "$f exists" || bad "$f missing"; done

# Everything below runs with the fake home folder, so the real ~/.claude is never touched
export HOME="$FAKEHOME" USERPROFILE="$FAKEHOME"
PY="$PA/.venv/bin/python"; [ -x "$PY" ] || PY="$(command -v py || command -v python3)"
pa() { "$PY" -X utf8 "$PA/Tools/$1.py" "${@:2}"; }

step "2. Every tool loads"
bad_py=""
for f in Tools/*.py; do "$PY" -m py_compile "$f" 2>/dev/null || bad_py+="$f "; done
[ -z "$bad_py" ] && ok "all $(ls Tools/*.py | wc -l | tr -d ' ') tools compile" || bad "don't compile: $bad_py"
expect "./pa lists the tools" "telegram_post" ./pa

step "3. Telegram (fake Telegram on this machine)"
TG="$FAKEHOME/.claude/channels/telegram"; mkdir -p "$TG/hq"
echo 'TELEGRAM_BOT_TOKEN=123456:TEST-TOKEN-NOT-REAL' > "$TG/.env"
echo '{"allowFrom": ["111111"]}' > "$TG/access.json"
echo '{"chat_id": -1009999999}' > "$TG/hq/hq.json"
PORT=$("$PY" -c "import socket; s = socket.socket(); s.bind(('127.0.0.1', 0)); print(s.getsockname()[1])")  # a free port
export PA_TELEGRAM_API="http://127.0.0.1:$PORT"
LOG="$T/telegram.jsonl"; : > "$LOG"
"$PY" tests/fake_telegram.py $PORT "$LOG" & FAKE=$!
trap 'kill $FAKE 2>/dev/null; rm -rf "$T"' EXIT
sleep 2
pa telegram_post main "Mac test message" >/dev/null 2>&1
grep -q '"sendMessage".*Mac test message' "$LOG" && ok "posts to General" || bad "post to General" "$(cat "$LOG")"
: > "$LOG"; pa telegram_post admin "Admin topic test" >/dev/null 2>&1
grep -q '"createForumTopic"' "$LOG" && grep -q '"message_thread_id": [0-9]' "$LOG" && ok "posts into the Admin topic" || bad "post to Admin topic" "$(cat "$LOG")"
echo "test file" > "$T/report.md"; : > "$LOG"; pa telegram_post admin "File test" --file "$T/report.md" >/dev/null 2>&1
grep -q '"sendDocument"' "$LOG" && ok "sends a file" || bad "file upload" "$(cat "$LOG")"
pa hq_status start follow-up "Mac test task" >/dev/null 2>&1 && grep -q "Mac test task" Drafts/Status/board.jsonl && ok "status board logs" || bad "status board"
# Safety: a group with a third member must get nothing
kill $FAKE; wait $FAKE 2>/dev/null
"$PY" tests/fake_telegram.py $PORT "$LOG" --members 3 & FAKE=$!; sleep 2; : > "$LOG"
out=$(pa telegram_post main "must not be sent" 2>&1)
! grep -q '"sendMessage"' "$LOG" && ok "refuses to post when HQ has someone else in it" || bad "posted to a group with 3 members!" "$out"
kill $FAKE; wait $FAKE 2>/dev/null
"$PY" tests/fake_telegram.py $PORT "$LOG" & FAKE=$!; sleep 2

step "4. WhatsApp reply check (fake WhatsApp desktop database)"
DB="$FAKEHOME/Library/Group Containers/group.net.whatsapp.WhatsApp.shared/ChatStorage.sqlite"
"$PY" tests/make_fake_whatsapp.py "$DB" >/dev/null
"$PY" - <<'EOF'
import json; f = "config.json"; c = json.load(open(f, encoding="utf-8"))
c.setdefault("whatsapp", {})["enabled"] = True
json.dump(c, open(f, "w", encoding="utf-8"), indent=2)
EOF
printf 'Date,Name,Type,Detail,Status\n' > Drafts/Follow-ups/contact-log.csv
for n in "Test Client One" "Test Client Two" "Test Client Three" "Test Client Four" "Test Client Five"; do
  printf '%s,%s,premium,test,done\n' "$(date -v-30d +%F 2>/dev/null || date -d '30 days ago' +%F)" "$n" >> Drafts/Follow-ups/contact-log.csv
done
if [ $MAC = 1 ]; then
  wa() { "$PY" -X utf8 Tools/whatsapp_scan.py "$@"; }
else  # trying it on Windows: run the Mac code path against the same fake database
  wa() { "$PY" -X utf8 -c "import sys, runpy; sys.path.insert(0, 'Tools'); import pa_config as C; C.IS_MAC = True; sys.argv = ['whatsapp_scan.py'] + sys.argv[1:]; runpy.run_path('Tools/whatsapp_scan.py', run_name='__main__')" "$@"; }
fi
expect "finds the WhatsApp database" "group.net.whatsapp" wa where
expect "reads 4 one-to-one chats (group skipped)" "OK: read 4 chats" wa test
expect "who sent last: 2 them, 2 you" "they sent last: 2, you sent last: 2" wa test
: > "$LOG"
out=$(wa run 2>&1)
echo "$out" | grep -q "2 your turn, 2 waiting" && ok "nightly check: 2 your turn, 2 waiting" || bad "nightly check result" "$out"
R="Drafts/Follow-ups/whatsapp-scan-$(date +%F).md"
grep -q "Test Client One" "$R" 2>/dev/null && grep -A3 "Your turn" "$R" | grep -q "Test Client Three" && ok "report puts One and Three under Your turn" || bad "report content" "$(cat "$R" 2>/dev/null)"
grep -q "Test Client Five: not found" "$R" 2>/dev/null && ok "someone with no chat shows as not found" || bad "not-found person" "$(cat "$R" 2>/dev/null)"
grep -q '"sendDocument"' "$LOG" && ok "report posted to Telegram (fake)" || bad "report not posted" "$(cat "$LOG")"
grep -q "TEST CLIENT ONE\|Test Client One" Drafts/Follow-ups/todo-list.json 2>/dev/null && ok "Your turn people added to the To message list" || bad "To message list not updated"
# Broken WhatsApp version: a clear message, not a crash
"$PY" - "$DB" <<'EOF'
import sqlite3, sys; c = sqlite3.connect(sys.argv[1]); c.execute("ALTER TABLE ZWAMESSAGE RENAME COLUMN ZISFROMME TO ZFROMME_NEW"); c.commit()
EOF
expect "changed WhatsApp layout gives a clear message" "layout is different" wa test

step "5. Other daily tools"
out=$(pa health_check 2>&1); rc=$?
[ $rc -le 1 ] && ! echo "$out" | grep -q Traceback && ok "health_check runs" || bad "health_check (exit $rc)" "$out"
out=$(pa todo_list open 2>&1); ! echo "$out" | grep -q Traceback && ok "todo_list open runs" || bad "todo_list" "$out"
out=$(pa daily_reminders --dry 2>&1); ! echo "$out" | grep -q Traceback && ok "daily_reminders --dry runs" || bad "daily_reminders" "$out"
out=$(pa line status 2>&1); ! echo "$out" | grep -q Traceback && ok "line status runs" || bad "line status" "$out"
expect "tracker_api without a token: clear message" "run ./pa tracker_api token" pa tracker_api check
out=$(pa tracker_week 2>&1); ! echo "$out" | grep -q Traceback && ok "tracker_week runs" || bad "tracker_week" "$out"
expect "tracker_week refuses a non-Sunday" "not a Sunday" pa tracker_week --week-ending 2026-12-12
# 1.6.8: TOP intros, nudges and first replies count in the TOP row
cp Drafts/Follow-ups/contact-log.csv "$T/contact-log.bak"
printf '%s\n' '2026-11-30,TEST TOP ONE,👋 New clients (TOP),,done' '2026-12-08,TEST TOP ONE,🔁 Nudge (no reply yet),sent 30 Nov,done' \
  '2026-12-09,TEST TOP TWO,👋 New clients (TOP),,replied' '2026-12-10,TEST TOP THREE,👋 New clients (TOP),,expired' >> Drafts/Follow-ups/contact-log.csv
expect "tracker_week counts the TOP row (nudge + first reply = 2)" "TOP — transfer of policies: 2" pa tracker_week --week-ending 2026-12-13
cp "$T/contact-log.bak" Drafts/Follow-ups/contact-log.csv
# 1.6.5: expired Claude sign-in (a pretend line chat whose last reply is Claude's "Please run /login")
expect "sign-in check: OK with no line chat" "Sign-in OK" pa telegram_watchdog --check-login
mkdir -p "$HOME/.claude/projects/pa-test"
printf '%s\n' '{}' '{"type":"assistant","message":{"content":[{"type":"text","text":"Please run /login · API Error"}]}}' \
  > "$HOME/.claude/projects/pa-test/mac-test-sid.jsonl"
cp Drafts/Status/tg-line.json "$T/tg-line.bak" 2>/dev/null
echo '{"session_id": "mac-test-sid", "started": 0}' > Drafts/Status/tg-line.json
expect "sign-in check: spots 'Please run /login'" "Sign-in expired" pa telegram_watchdog --check-login
rm -f Drafts/Status/tg-line.json; cp "$T/tg-line.bak" Drafts/Status/tg-line.json 2>/dev/null

step "5b. 1.7.0: policies lookup, list order, backup"
"$PY" - <<'EOF'
import datetime, json, sys
from openpyxl import load_workbook
sys.path.insert(0, "Tools")
f = "Data/Client Policies.xlsx"; wb = load_workbook(f); ws = wb["All Policies"]; h = [c.value for c in ws[1]]
D = datetime.datetime; soon = D.now() + datetime.timedelta(days=60)
def row(**k): ws.append([k.get(x) for x in h])
row(**{"Policyholder": "TEST LOOKUP PERSON", "Policy no.": "PTEST-SECRET", "Product name": "Test Shield", "Status": "Inforce", "Issue date": D(2020, 1, 5),
       "Premium frequency": "Yearly", "Next premium": 512.5, "Next due date": soon, "LA1 name": "TEST LOOKUP CHILD"})
row(**{"Policyholder": "TEST LOOKUP PERSON", "Policy no.": "PTEST-SECRET2", "Product name": "Test Saver", "Status": "Terminated", "Issue date": D(2015, 1, 5)})
wb.save(f)
t = str(datetime.date.today())
def it(sec, name, n, detail="", **k):
    return dict(section=sec, name=name, label=name.title(), detail=detail, url=f"https://wa.me/650000{n}?text=Hi", flag="", status="open", show_from=t, first=t, **k)
json.dump({"items": {
  "F|a": it("📌 Follow-ups", "TEST ORDER FOLLOW", "0001"), "P|TEST ORDER PREMIUM|" + t: it("💰 Premium due", "TEST ORDER PREMIUM", "0002"),
  "T|TEST ORDER NEW": it("👋 New clients (TOP)", "TEST ORDER NEW", "0003"),
  "F|b": it("📌 Follow-ups", "TEST ORDER TURN", "0004", "Your turn: asked a question"),
  "F|c": it("📌 Follow-ups", "TEST ORDER SENT", "0005"), "F|d": {**it("📌 Follow-ups", "TEST ORDER SENT", "0005"), "status": "done", "done": t}},
  "lists": {}}, open("Drafts/Follow-ups/todo-list.json", "w", encoding="utf-8"), ensure_ascii=False)
EOF
expect "policy lookup finds a client in any name order" "TEST LOOKUP PERSON: 1 in force, 1 ended" pa client_policies "person lookup"
expect "policy lookup shows who is covered" "covers TEST LOOKUP CHILD" pa client_policies "test lookup person"
for o in "" --all --json --contact --funds; do out+=$(pa client_policies "test lookup person" $o 2>&1); done
! echo "$out" | grep -q "PTEST-SECRET\|Traceback" && ok "policy lookup never shows policy numbers" || bad "policy number shown or crash" "$out"
expect "policy lookup by plan" "1 in force with" pa client_policies --list "test shield"
expect "policy lookup: unknown name" "No policies found" pa client_policies "Nobody Atall"
out=$(pa daily_reminders --dry 2>&1); order=$(echo "$out" | grep -o "Test Order [A-Z][a-z]*" | awk '!s[$0]++' | sed 's/Test Order //' | tr '\n' ' ')
[ "$order" = "New Premium Turn Follow " ] && ok "list order, and nobody messaged twice in a day" || bad "list order: $order" "$out"
"$PY" - <<'EOF'
import json, datetime
json.dump({"date": str(datetime.date.today()), "ok": False, "what": "crashed: Test"}, open("Drafts/Reminders/last-post.json", "w"))
EOF
out=$("$PY" -X utf8 -c "import sys; sys.path.insert(0, 'Tools'); import health_check as h, datetime as d
class T(d.datetime):
    @classmethod
    def now(c, tz=None): return d.datetime.combine(d.date.today(), d.time(9))
h.datetime = type('M', (), {'datetime': T, 'date': d.date, 'timedelta': d.timedelta}); print(h.check_list([]))" 2>&1)
echo "$out" | grep -q "did NOT go out" && ok "health check notices a list that failed to post" || bad "failed post not noticed" "$out"
rm -f Drafts/Reminders/last-post.json
expect "list posts to Telegram (fake)" "Sent to Telegram" pa daily_reminders --telegram
grep -q '"ok": true' Drafts/Reminders/last-post.json && ok "the post is recorded for the health check" || bad "last-post.json" "$(cat Drafts/Reminders/last-post.json)"
expect "backup is off until a folder is set" "Backup is off" pa backup
setb() { "$PY" - "$1" <<'EOF'
import json, sys; f = "config.json"; c = json.load(open(f, encoding="utf-8")); c.setdefault("backup", {})["folder"] = sys.argv[1]
json.dump(c, open(f, "w", encoding="utf-8"), indent=2)
EOF
}
setb "$T/no-such-disk/PA Backup"; expect "backup: drive not connected gives a clear message" "not connected" pa backup
setb "Drafts/Backup"; expect "backup refuses a folder inside the PA folder" "inside the PA folder" pa backup
mkdir -p "$T/disk"; echo "secret" > Data/my-token.json; setb "$T/disk/PA Backup"
expect "backup is made" "ok advisor-pa-" pa backup
expect "backup restores identically" "5 of 5 identical" pa backup --test
expect "backup is up to date" "up to date" pa backup --status
"$PY" -c "import glob, sys, zipfile; n = zipfile.ZipFile(glob.glob(sys.argv[1] + '/*.zip')[0]).namelist(); sys.exit(not ('PA/Data/Client Policies.xlsx' in n and 'PA/config.json' in n and not any('token.json' in x or '.venv' in x for x in n)))" "$T/disk/PA Backup" \
  && ok "backup has the client file and settings, no tokens" || bad "backup contents"
rm -f Data/my-token.json; setb ""
out=$("$PY" -X utf8 -c "import sys; sys.path.insert(0, 'Tools'); from run_job import wants_connectors as w; print(w('admin-forms', 'fill the claim form'), w('admin-forms', 'add it to my Google Drive'), w('client-report', 'x'), w('follow-up', 'x', chrome=True), w('client-report', 'x', force=False))" 2>&1)
[ "$(echo $out)" = "False True True True False" ] && ok "background jobs get connectors only when needed" || bad "wants_connectors" "$out"
expect "command page matches the tools" "matches all" pa tools_check

step "5c. 1.8.0: their own FIC, client list from saved FPMS lists"
cp "Data/Client Policies.xlsx" "$T/policies.bak"
"$PY" - "$T" <<'EOF'
import datetime, json, os, sys
from openpyxl import Workbook, load_workbook
T = sys.argv[1]; os.makedirs("Data/FPMS", exist_ok=True)
H1 = ["Policy No.", "Proposer", "Life Assured", "Main Benefit", "Policy Status", "Commencement Date", "Sum Assured", "Odd Heading"]
wb = Workbook(); ws = wb.active
ws.append(["My policies"]); ws.append(H1)
ws.append(["0099990001", "TEST FPMS ONE", "TEST FPMS ONE", "GREAT Term", "Inforce", "05/01/2024", "250,000.00", "x"])
ws.append(["0099990002", "TEST FPMS ONE", "TEST FPMS KID", "Mystery Plan", "Inforce", "06/02/2024", "10,000.00", "x"])
ws.append(H1)  # second pasted page
ws.append(["0099990003", "TEST FPMS TWO", "TEST FPMS TWO", "GREAT Term", "Premium Holiday", "07/03/2024", "100,000.00", "x"])
ws.append(["0099990004", "TEST FPMS ONE", "TEST FPMS ONE", "Old Saver", "Lapsed", "08/04/2014", "5,000.00", "x"])
wb.save("Data/FPMS/policies.xlsx")
open("Data/FPMS/inforce.csv", "w", encoding="utf-8").write("Policy No,Pay Method,Premium Frequency,Premium (incl GST if any),Next Due Date,Mobile Phone\n"
  "99990001,GIRO,Monthly,50.25,05/01/2027,91110000\n99990002,CPF MEDISAVE Fund,Yearly,300.00,06/02/2027,\n")
h = ["Company", "Policy Name", "Policy Term\n/Start Date", "Policy Number", "Policy Purpose", "Death & TPD Provision", "TI\n Provision", "Early Payout Critical Illness Provision",
     "Critical Illness Provision", "Accidental Death Provision", "Accidental Perm. Disablement Provision", "Hospital & Surgical", "Loss of Income Provision", "Riders / Others",
     "Annual Premium", "Payment Mode / Details", "Cash Portion / Notes", "Start Date", "Cover Ends at Age", "Cash / Surrender Value", "Value as at (date)"] + [""] * 9 + ["Who Pays", "Status", "Policy Type"]
json.dump([h], open(T + "/heads.json", "w")); json.dump([["Extra"] + h], open(T + "/heads-moved.json", "w"))
EOF
expect "FPMS lists: headings recognised, odd ones named" "not used: Odd Heading" pa fpms_import --columns
out=$(pa fpms_import 2>&1); echo "$out" | grep -q "4 policies in the lists" && echo "$out" | grep -q "Dry run" && cmp -s "Data/Client Policies.xlsx" "$T/policies.bak" && ok "dry run writes nothing" || bad "fpms dry run" "$out"
echo "$out" | grep -q 'Status "Premium Holiday"' && ok "unknown status is asked about, not guessed" || bad "unknown status" "$out"
! echo "$out" | grep -q "9999000\|91110000\|Traceback" && ok "no policy or phone numbers shown" || bad "numbers shown" "$out"
mkdir -p "Data/My Setup"; echo '{"statuses": {"premium holiday": "Inforce"}}' > "Data/My Setup/fpms-columns.json"
expect "import writes and keeps a copy" "Copy from before" pa fpms_import --go
expect "running it again changes nothing" "fill or change: none" pa fpms_import
out=$("$PY" -c "
from openpyxl import load_workbook
w = load_workbook('Data/Client Policies.xlsx'); s = w['All Policies']; h = [c.value for c in s[1]]
r = {str(x[1]): dict(zip(h, x)) for x in s.iter_rows(min_row=2, values_only=True) if x[0]}
a, b, c = r['0099990001'], r['0099990002'], r['0099990003']
print(a['Next premium'] == 50.25 and a['Payment method'] == 'GIRO' and a['Next due date'].day == 5 and a['Next due date'].month == 1, b['Payment method'] == 'MediSave', b['LA1 name'] == 'TEST FPMS KID', c['Status'] == 'Inforce', r['0099990004']['Status'] == 'Lapsed', 'PTEST-SECRET' in r)" 2>&1)
[ "$out" = "True True True True True True" ] && ok "figures land in the right columns, two lists joined" || bad "fpms figures" "$out"
expect "FIC setup says what to ask first" "1. Blank master FIC" pa fic setup
expect "FIC: nothing filled before the layout is checked" "not been checked" pa fic new "TEST FPMS ONE" "$T/fic.json"
pa fic master "https://docs.google.com/spreadsheets/d/TESTTESTTESTTESTTESTTEST/edit" >/dev/null 2>&1
expect "FIC: a different layout is caught" "maybe column" pa fic check "$T/heads-moved.json"
expect "FIC: the standard layout matches" "Layout matches" pa fic check "$T/heads.json"
out=$(pa fic new "TEST FPMS ONE" "$T/fic.json" 2>&1)
echo "$out" | grep -q "Mystery Plan (TEST FPMS KID): plan type not clear" && echo "$out" | grep -q "1 ended" && ! echo "$out" | grep -q "9999000" && ok "FIC plan lists what to check, no policy numbers" || bad "fic new" "$out"
out=$("$PY" -c "
import json, sys; d = json.load(open(sys.argv[1], encoding='utf-8')); c = {}
for u in d['updates']:
    sh, r = u['range'].rsplit('!', 1); a = r.split(':')[0]; col = a.rstrip('0123456789'); n = int(a[len(col):]); k = 0
    for x in col: k = k * 26 + ord(x) - 64
    for i, row in enumerate(u['values']):
        for j, v in enumerate(row): c[(sh.strip(chr(39)), n + i, k + j)] = v
E = 'Existing Policies'
print(c[('Welcome', 35, 7)] == 'TEST FPMS ONE', c[(E, 7, 2)] == 'GREAT Term', c[(E, 7, 15)] == 603.0, '\"Term\"' in c[(E, 7, 33)], c[(E, 8, 50)] == 'TEST FPMS KID', all(c[(E, n, 33)].endswith('\"\")))') for n in range(9, 16)))" "$T/fic.json" 2>&1)
[ "$out" = "True True True True True True" ] && ok "FIC figures and plan types in the right cells, nothing left from the sample" || bad "fic cells" "$out"
pa fic add "Test Fpms One" "https://docs.google.com/spreadsheets/d/ONETESTTESTTESTTESTTEST/edit" >/dev/null 2>&1
expect "FIC link is remembered" "ONETESTTESTTESTTESTTEST" pa fic find "one test"
git check-ignore -q "Data/My Setup/fic-rules.md" 2>/dev/null || grep -q '^Data/$' .gitignore && ok "their setup is never part of updates" || bad "Data/My Setup not ignored"
cp "$T/policies.bak" "Data/Client Policies.xlsx"; rm -rf Data/FPMS "Data/My Setup"

step "6. 'PA update ready' note (a pretend GitHub copy on this machine)"
g() { git -c user.name=Test -c user.email=test@example.invalid -c init.defaultBranch=main -c core.autocrlf=false -c core.safecrlf=false "$@"; }
out=$(pa kit_update 2>&1)
echo "$out" | grep -q "Couldn't check" && ! echo "$out" | grep -q Traceback && ok "no git copy: a clear message, no crash" || bad "kit_update without git" "$out"
g init -q . && g add -A && g commit -qm base && g clone -q --bare . "$T/github.git" && g remote add origin "$T/github.git" \
  && g fetch -q origin && g branch -q -u origin/main >/dev/null 2>&1
expect "up to date when nothing is new" "Up to date" pa kit_update
g clone -q "$T/github.git" "$T/dev" && (cd "$T/dev" \
  && printf '# Changelog\n\n## 99.0.0 (test)\n- **Made-up test update.** Nothing real.\n' > c.md \
  && tail -n +2 CHANGELOG.md >> c.md && mv c.md CHANGELOG.md && g commit -qam "test version" && g push -q origin main)
: > "$LOG"
expect "sees the new version on 'GitHub'" "99.0.0 (Made-up test update)" pa kit_update --post
grep -q '"sendMessage".*PA update ready: 99.0.0' "$LOG" && ok "posts one line in General" || bad "update note not posted" "$(cat "$LOG")"
: > "$LOG"; pa kit_update --post >/dev/null 2>&1
! grep -q '"sendMessage"' "$LOG" && ok "doesn't post the same version twice" || bad "posted the same version again" "$(cat "$LOG")"
g pull -q --ff-only >/dev/null 2>&1
expect "after updating: up to date" "Up to date" pa kit_update

step "7. Background jobs (launchd)"
if [ $MAC = 1 ] && [ $QUICK = 0 ]; then
  rm -rf "$T/disk/PA Backup"; setb "$T/disk/PA Backup"
  out=$(./setup.sh background 2>&1); rc=$?
  [ $rc = 0 ] && ok "setup.sh background finished" || bad "setup.sh background (exit $rc)" "$out"
  for j in com.advisorpa.watchdog com.advisorpa.drivesync com.advisorpa.whatsapp com.advisorpa.backup; do
    launchctl print "gui/$(id -u)/$j" >/dev/null 2>&1 && ok "$j loaded" || bad "$j not loaded"
  done
  plutil -lint "$HOME/Library/LaunchAgents/com.advisorpa.whatsapp.plist" | grep -q OK && ok "plist files are valid" || bad "plist invalid"
  # The backup job: fires by the clock (moved to 2 minutes from now), then makes a real backup
  plutil -p "$HOME/Library/LaunchAgents/com.advisorpa.backup.plist" | grep -q '"Hour" => 5' && ok "backup job is set for 5am" || bad "backup job time"
  hm=$(date -v+2M +%H:%M); L="$HOME/Library/LaunchAgents/com.advisorpa.backup.plist"
  plutil -replace StartCalendarInterval -json "{\"Hour\": $((10#${hm%:*})), \"Minute\": $((10#${hm#*:}))}" "$L"
  launchctl bootout "gui/$(id -u)/com.advisorpa.backup" 2>/dev/null; launchctl bootstrap "gui/$(id -u)" "$L"
  for i in $(seq 1 32); do ls "$T/disk/PA Backup/"*.zip >/dev/null 2>&1 && break; sleep 5; done; sleep 2
  expect "backup job fired by itself and the copy restores" "5 of 5 identical" pa backup --test
  ./setup.sh remove-background >/dev/null 2>&1
  launchctl print "gui/$(id -u)/com.advisorpa.watchdog" >/dev/null 2>&1 && bad "jobs still loaded after remove-background" || ok "remove-background turns them off"
else
  echo "  (skipped: --quick or not a Mac)"
fi

printf "\n\033[1mResult: %d passed, %d failed\033[0m\n" $PASS $FAIL
for f in ${FAILED[@]+"${FAILED[@]}"}; do echo "  - $f"; done
[ $FAIL = 0 ]
