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
  out=$(./setup.sh background 2>&1); rc=$?
  [ $rc = 0 ] && ok "setup.sh background finished" || bad "setup.sh background (exit $rc)" "$out"
  for j in com.advisorpa.watchdog com.advisorpa.drivesync com.advisorpa.whatsapp; do
    launchctl print "gui/$(id -u)/$j" >/dev/null 2>&1 && ok "$j loaded" || bad "$j not loaded"
  done
  plutil -lint "$HOME/Library/LaunchAgents/com.advisorpa.whatsapp.plist" | grep -q OK && ok "plist files are valid" || bad "plist invalid"
  ./setup.sh remove-background >/dev/null 2>&1
  launchctl print "gui/$(id -u)/com.advisorpa.watchdog" >/dev/null 2>&1 && bad "jobs still loaded after remove-background" || ok "remove-background turns them off"
else
  echo "  (skipped: --quick or not a Mac)"
fi

printf "\n\033[1mResult: %d passed, %d failed\033[0m\n" $PASS $FAIL
for f in ${FAILED[@]+"${FAILED[@]}"}; do echo "  - $f"; done
[ $FAIL = 0 ]
