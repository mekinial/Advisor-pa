# Changelog

## 1.8.0 (22 Dec 2026)
- **Your FIC, your way.** Say "set up my FIC". The PA asks for your blank FIC, one finished one you're happy with, your clients
  folder and your own rules, one question at a time. After that: "new client <name>", "fill X's FIC", "is X's FIC right?".
  Your layout and rules are saved privately in Data/My Setup, so updates never overwrite them. New: `fic-sheets` skill, `./pa fic`.
- **Client list from your FPMS lists.** Copy your policy lists from FPMS into Excel, save them in Data/FPMS and say "refresh my
  client list". The PA shows what would change first, asks about any heading or status it doesn't know, backs up your
  file, then fills it. It never opens FPMS itself (GE rule). New: `fpms-lists` skill, `./pa fpms_import`.
- **Fixed:** `./pa backup --test` could say "4 of 5 identical" for a good backup (it compared its own log).

## 1.7.0 (22 Dec 2026)
- **Nightly backup.** Your PA folder can be copied to a second drive or external disk at 5am (last 14 days + one a
  month for 6 months). Off until you choose a folder: ask the PA "set up my backup", or fill config.json backup.folder
  and run setup background once (Mac `./setup.sh background`, Windows `setup.cmd background`). `./pa backup --test`
  proves a restore works. The morning brief warns if the newest copy is over 2 days old. It holds client data: keep it on
  your own equipment.
- **A client's policies in one command.** `./pa client_policies "<name>"`: in force, ended, who is covered, next due date;
  `--household` for the family, `--list "<plan>"` for everyone with a plan. Never shows policy numbers.
- **To message list: clearer order, one message per person a day.** New clients (TOP) first, birthday wishes, lapsed and
  overdue premiums, premium due, review due, replies, follow-ups, nudges. Someone you already messaged today waits until
  tomorrow, unless they replied. Prefer new clients last? config.json top.first = false.
- **A list that failed to post is noticed.** The health check shows it, and the next run catches the day up.
- **Plan first, then write.** For a new proposal or full report the PA sends a short plan card (who owns what, amounts,
  riders, what's missing) and writes only after your yes. "Just do it" skips it.
- **Lighter background jobs.** Jobs start without connectors (Google, Zoom...) unless they need them, which uses less of
  your Claude limit. One that turns out to need them is started again with them.
- **Every command on one page.** `Guides/tools.md`, so the PA stops reading scripts to find out how to run them.

## 1.6.9 (18 Dec 2026)
- **WhatsApp check any time.** Say "check WhatsApp" (desktop chat or Telegram) and the PA reads every chat with
  something new since the last check (nightly or on demand), updates the notes and the drafts on today's To message
  list, and re-posts the list in place of the earlier one, so the topic keeps ONE list. New skill
  `.claude/skills/whatsapp-check` (used by the nightly task too), `./pa wa_check` (remembers when the last check ran),
  `./pa daily_reminders --refresh`, and `./pa run_job start ... --chrome` for the Telegram-started check.
  `./pa todo_list add --draft` for someone already on today's list now updates their line instead of adding a second.
  Needs whatsapp.read_chats, as before.
- **Reads the conversation, not the preview.** Chats are picked by name and opened; what was said decides the draft.
- **Non-clients as possible prospects.** Friends and other contacts are read too and noted (internal). Life news or
  money talk shows up in the report under "👀 Possible prospects". No draft and no pipeline entry for them unless they
  asked you something; you decide.
- **Client group chats.** Groups with clients (e.g. a couple + you) can be listed with `./pa wa_notes group-add
  "<group>" "<client>" "<client>"` (also `groups`, `group-of`, `group-remove`) and are then read like a 1:1 client
  chat. Notes go under each member.
- **Week ahead: clashing slots.** When a client suggests a time you're busy, it goes on the To message list as
  "⚠️ Clash" with a reply offering other slots, and the Sunday week ahead lists every clash still open.
- **Pipeline notes that aren't a contact.** `./pa pipeline_update "<name>" --note "..." --no-contact` adds a note
  without changing Last Contact. An exact name now wins over longer names that contain it.

## 1.6.8 (14 Dec 2026)
- **Tracker: TOP row counted.** The Sunday tracker fill now also logs the "TOP — transfer of policies" row: TOP
  intros sent, nudges on them and each TOP client's first reply. If the tracker's API refuses a row, it's typed on
  the tracker website (when Claude in Chrome is connected) or listed for you to type in.

## 1.6.7 (14 Dec 2026)
- **Tracker: your own token.** The Sunday Performance Tracker fill now uses each adviser's own tracker token
  instead of a Claude app connector. Get yours from the tracker's owner, then run `./pa tracker_api token` in a
  terminal and paste it (hidden; saved outside the PA folder, never shared, never in a chat).
  `./pa tracker_api check` shows whether it works. Without a token the Sunday task posts one line saying so.

## 1.6.6 (14 Dec 2026)
- **Overdue and lapsed premiums.** The daily To message list now starts with "🚨 Payments (urgent)": premiums past
  their due date and plans already lapsed, each with where it stands: just pay (still in grace), pay within 14 days
  of the lapse notice, or the reinstatement form + premium by a date, per GE plan family (Tools/premium_rules.py,
  from the GE product and guidelines libraries). The client draft explains it in plain words. `./pa todo_list paid
  "<name>"` closes it.
- **Monthly plans paid by hand.** Monthly plans on GIRO or card still get nothing. Ones paid by hand (cash, or
  MediSave with a cash part) get one reminder every 3 months, 7 days before that month's due date; the first one
  offers to set up GIRO. Reminders also say when a premium is paid by hand and how much.
- Both need 4 optional columns at the end of "All Policies" (in the template now): Payment method, Next premium,
  Cash outlay, Next due date, typed in from your GE policy listing. Without them nothing changes.
- **Performance Tracker on Sundays (optional).** For advisers on the Planners Inc Performance Tracker: a Sunday 9:15pm task logs the week's Business Development counts the PA can see
  (birthday review invites → Repeat & reviews; premium/payment reminders and birthday wishes → CRM touchpoints,
  one per person, with names) and lists sales and reviews for you to confirm. It never answers the tracker's
  daily check-in for you and never logs the TOP row (the tracker fills that itself). Turn on: config.json
  `tracker.enabled`, then ask Claude to add the task (scheduled-tasks/sunday-tracker-fill.md). See the week's
  counts any time: `./pa tracker_week`.

## 1.6.5 (14 Dec 2026)
- **Sign-in alert.** When the PA's Claude sign-in runs out, it answers every Telegram message with "Please run /login"
  and nothing gets through. The watchdog now spots that, posts one "⚠️ sign-in ran out" line with the 2-minute fix
  (open a terminal, `claude`, `/login`), and restarts the PA by itself within 5 minutes of signing in again.
  Check by hand any time: `./pa telegram_watchdog --check-login`. The Mac test covers it.

## 1.6.4 (11 Dec 2026)
- **"PA update ready" note.** Once a day (9am-9pm) the watchdog checks GitHub for a newer kit version and, if there
  is one, posts one line in Telegram General: "📦 PA update ready: 1.6.5 (...). Reply "update the PA" to get it."
  Once per new version, small fixes between versions don't ping, and offline or no-git copies stay silent. Updating
  stays the adviser's choice. Ask any time with `./pa kit_update` (Tools/kit_update.py). Only copies on 1.6.4 or
  later get the note, so this one update still has to be passed on by hand. The Mac test now covers it.

## 1.6.3 (11 Dec 2026)
- **Automatic Mac test.** Every change to the kit is now tested on a fresh Mac on GitHub
  (`tests/mac_test.sh`, "Mac test" under the repo's Actions tab). It runs `./setup.sh`, the Telegram posting
  (including the "only you and the bot" safety check), the WhatsApp reply check, the daily tools and the background
  jobs, using a made-up WhatsApp database and a pretend Telegram, so no logins or client data are needed.
  It can't test the real logins or the macOS permission pop-ups: on a real Mac, `./pa whatsapp_scan test` is still
  the check. Nothing changes for advisers; `Tools/hq.py` only gained a setting the test uses.

## 1.6.2 (11 Dec 2026)
- **Missed-brief check reads the run logs too.** The morning brief doesn't always write its "posted" line on the
  status board, so `./pa health_check --only brief` now also counts a morning-brief run that finished; it only warns
  when the brief didn't run or was cut off.

## 1.6.1 (11 Dec 2026)
- **Morning brief no longer freezes.** It used to call the Google Calendar connector itself; an unattended scheduled
  run can't answer the connector's approval prompt, so it waited ~48 min and was cut off without posting. The daily
  To message task (whose calendar call works) now also saves Drafts/Reminders/calendar-recent.json, and the brief
  reads that file and calls no connectors.
- **A missed brief is caught the next morning:** `./pa health_check --only brief` checks yesterday's brief; the daily
  To message task runs it and posts one ⚠️ Systems line if the brief never posted.
- **Installs need a yes:** CLAUDE.md ground rule: any new skill, app, plugin or package needs the adviser's yes for
  that one item, after seeing its name, source and what it does.

## 1.6.0 (7 Dec 2026)
- **Two message styles.** Everything the adviser reads (chat replies, report-backs, Telegram lines, status board,
  job summaries) now uses a short action-first format: first line = what to do or the answer, numbered steps, at
  most 5 items, what's done and where it is, one next step under 2 minutes. Anything a client sees keeps who / what /
  why / when / where / how. CLAUDE.md "Reports and summaries" holds both (the old 👤📌💡 one-line-per-question style
  is gone); agent playbooks, background job summaries and the status board "done" line follow it.
- **Visual client reports** (Guides/visual-reports.md): page 1 tells the whole story, headings state the point, one
  visual per idea, journeys shown as a track, details at the back, and reports told problem first (SPIN). make_pdf
  has the building blocks (tiles, bars, cards, journey, lanes, timeline, steps), a footer with page numbers on every
  page, no split table rows, and waits for the browser to finish the PDF. New `./pa pdf_pages "<pdf>"` saves each
  page as a picture so the PA checks the layout before handing over. client-report, proposal-writer, meeting-prep
  (agendas) and investment-writer use it.
- **Morning brief checks** (scheduled-tasks/morning-brief.md): `./pa health_check` adds a ⚠️ Systems line only when a
  night or morning job didn't run or failed; `./pa waiting` puts "⏰ Waiting on your reply: Alex 2d (…)" at the
  top; `./pa notes_due` asks once about client meetings of the last 2 days with no notes yet.
- **Draft check before the list posts** (`./pa draft_check`): past dates, weekday/date mismatches, offered times
  that clash with the calendar or config.json schedule.blocks, NRIC/policy-like numbers, two people of one
  household both messaged, the same text for two people. The daily To message task now runs
  `./pa daily_reminders --prepare`, the check, fixes with the new `./pa todo_list redraft` (also `checked`,
  `recheck`), then posts. A closed "Your turn" line no longer gets a "no reply yet" nudge.
- **Learning from what you send** (`./pa draft_learn`, needs whatsapp.read_chats): the nightly check pairs our
  draft with what you actually sent; on Sunday up to 3 patterns go into Voice.md under "## Learned from what you sent".
- **Households** (`./pa households`): likely families from the policies file (a policy covering another person), a
  shared mobile and pipeline entries like "Amy & Ben". You confirm once (and who handles the insurance); then one
  message per household a day, to the handler, and reviews offered to both.
- **Contact number check** (`./pa number_check`): numbers shared by two people in the Contacts sheet; with
  whatsapp.read_chats on, the nightly check opens up to 10 numbers a night (chat header only, nothing typed) and puts
  a "⚠️ Check number" line on the list when WhatsApp shows someone else or no account.
- **Sunday PA report card** (`./pa pa_report`, at the end of the week ahead): drafts sent as written / edited /
  rewritten, mornings the list posted (and nights the WhatsApp check ran, if on), draft mistakes caught, numbers checked.
- Gaps to know: drafts learning and the number check only work with config.json whatsapp.read_chats on; the health
  check only checks the WhatsApp job if whatsapp.enabled and Drive only if drive_sync lists files; the slot check
  uses config.json schedule.blocks and busy.json (no other personal rules); households.json lives in
  Drafts/Follow-ups/ and starts empty. Not ported from the source setup: a weekly scorecard, year-end campaign and
  department leads.
- **After updating:** (1) run the update as usual (it installs the new pypdfium2 package); (2) ask Claude to update
  your scheduled tasks from scheduled-tasks/: morning-brief.md, daily-to-message.md, sunday-week-ahead.md and, if
  you use it, nightly-whatsapp-check.md (the prompts changed); (3) optional, once: `./pa households scan` and reply
  with which pairs are one household.

## 1.5.4 (3 Dec 2026)
- **New folder Build-Your-Team/: teaching material** for advisers who want to build their own agent team organised
  like a business (a chief assistant, departments such as Client Service, Advice & Analysis, Marketing, Admin & Ops,
  and specialists inside each). A plain-words step-by-step guide (what CLAUDE.md, agents, department leads and skills
  are; designing the org chart; work orders down and six-question reports up; ground rules; a start-small path),
  copy-ready templates with blanks (chief CLAUDE.md, department lead, specialist, skill), a one-page org chart and a
  40-minute in-office workshop outline (30-minute cut) with a worksheet. Nothing in it is active: the templates only work once copied into
  .claude/agents/ or .claude/skills/. Your own PA is unchanged.

## 1.5.3 (2 Dec 2026)
- **Slimmer CLAUDE.md (22 KB → 11 KB).** Every chat, scheduled run and background job reads CLAUDE.md first, so it
  now holds only the core: ground rules, status board, reports and summaries, a short Telegram section, pipeline.
  Faster and cheaper runs, and rules are missed less often. Nothing was removed; the detail moved:
  - Telegram line rules (HQ commands, after-meeting notes, PA toolkit, answer buttons, WhatsApp check, the line
    itself) → `Guides/telegram-line.md`. The line's start-up hook (Tools/tg_line_hooks.py) tells it to read the
    guide at every start, restart and compaction.
  - Claims, servicing and pending cases → `.claude/skills/claims-cases`.
  - Product questions → `.claude/skills/product-library`.
  After updating, the Telegram line restarts by itself and picks up the guide.

## 1.5.2 (1 Dec 2026)
- **Reports and summaries answer who, what, why, when, where and how.** New "Reports and summaries" section in
  CLAUDE.md: one-line updates fit all six into one sentence; chat summaries and report-backs use one short line each
  (👤 Who · 📌 What · 💡 Why · 📅 When · 📍 Where · 🛠 How); full reports, briefs and meeting notes open with an
  "At a glance" block (plain headings when client-facing). Unknown answers are said, never guessed. All 8 agent
  playbooks, the status board "done" line and background-job summaries follow it.

## 1.5.1 (26 Nov 2026)
- **One morning message:** the morning brief now also writes today's meeting briefs (PDFs to the Meetings topic, same
  one-page layout) and opens with yesterday's wrap (jobs done, people messaged, failed jobs). The 9pm meeting briefs and
  9:40pm evening wrap are optional, for advisers who prefer evenings (scheduled-tasks/README.md).

## 1.5.0 (26 Nov 2026)
- **Richer meeting briefs**: one-page layout with logistics (place, hard stop, who pays), purpose (intro vs review),
  the person (birthday soon, life details), a policies table, fund mix with % and equity share, gaps to ask about (cover
  not in the insurer file), light talking points, the close, and which numbers to check in the insurer portal.
- **Claims, servicing and pending new cases tracker** (`./pa cases`). One checklist per case ("client: signed claim
  form", "clinic: medical report", "me: fill in the form", "insurer: …"), built from the insurer's own form. `cases ask`
  drafts ONE WhatsApp message listing everything the client must send. A new HQ topic **📎 Claims & servicing** gets one
  board each morning only when a case needs a chase (client every 3 days, clinic 5, insurer 7 after submitting;
  config.json cases.chase_days), plus every Monday. Updates in plain words: "got C1 bill", "chased C1", "submitted C1",
  "close C1 paid". Never names a medical condition, never talks to any insurer system.
- **Nightly WhatsApp check can read chats** (optional, off by default: config.json whatsapp.read_chats). New scheduled
  task scheduled-tasks/nightly-whatsapp-check.md (4:30am) opens recent and quiet client/prospect chats in WhatsApp Web,
  reads one screen, keeps a short private note per person (new `./pa wa_notes`), and decides from the conversation
  (not who spoke last): REPLY / BUMP / NONE, with a draft in the adviser's voice on the To message list. It also
  checks clients with no WhatsApp record yet, closes first messages for people who already have a chat, takes off
  reminders already sent, closes premium reminders when a payment shows, flags claims/servicing requests, and adds or
  updates calendar events. REPLY chats are marked unread again. Opening a chat shows blue ticks; nothing is ever sent.
- **To message list:** `todo_list add --draft "<message>"` (a context draft; a "Your turn:" / "Bump:" draft replaces
  the generic nudge and older Your-turn line, so one line, one message), `todo_list paid "<name>"` (closes the soonest
  premium reminder) and `todo_list answered "<name>" [--since <date>]` (the adviser already replied: Your-turn / nudge
  lines come off). The combined message prefers the context draft. Offered times in a message still waiting to be
  sent (e.g. a carried-over intro) are swapped for fresh free times if they are today or already past.
- **WhatsApp reply check script:** people the adviser already answered (they sent the last message) have their
  "Your turn" / nudge lines taken off the list automatically.
- **New skill add-meeting-to-calendar:** confirmed client meetings go on the adviser's own Google Calendar (no guests,
  no invite): intro 30 min vs review 2 h, 🚗 travel buffers before and after in-person meetings (30 min, 45 for
  far areas), one 🎧 15-min "find a quiet spot" block before a Zoom call, none for phone calls. Events the PA made are
  updated when details change (place agreed, time moved); the adviser's own events are never touched. Automatic only
  if config.json calendar.auto_add_confirmed is true, otherwise offered first. New config.json `calendar` settings
  (home_area, far_areas, lengths, buffers).
- CLAUDE.md, setup guides (Mac, Windows, for Claude), README and config.example.json updated for all of the above.

## 1.4.7 (19 Nov 2026)
- Appointment times: everyone is offered the earliest free weekday + weekend time. Unconfirmed offers never block
  each other (the same time can go to several people until one confirms and it lands in the calendar), so dates no
  longer drift further and further out.

## 1.4.6 (19 Nov 2026)
- One message per person: if someone has several things on the daily To message list (premium, birthday,
  follow-up, intro), they get one line and one combined WhatsApp message. If they messaged last, the button just
  opens the chat (no prefilled text). `done 3` marks all of that person's items.
- First messages: while a transferred client's intro is unsent, their premium / birthday reminders are folded into
  it, so no second "first message" without an intro. If the intro expires unsent, the reminders come back.
- Appointment times: offered within the next 1–2 weeks, as soon as possible. A time offered to someone who never
  replied counts as free again (it only stays held once they reply). Before, unanswered offers kept times blocked
  and later people were pushed weeks out.
- New: `./pa todo_list away "<name>" --until <date>` for clients who are overseas: off the list till then.
- Fix: `daily_reminders --telegram --dry` no longer posts for real.

## 1.4.5 (17 Nov 2026)
- Answer buttons no longer keep popping up after a tap: `telegram_post --clear` removes them, and the PA posts
  its one-line result with it after every answer.

## 1.4.4 (17 Nov 2026)
- Both setup guides: new section "Their own files, and how the PA learns" (Me.md, Preferences.md, Voice.md,
  config.json, Data, Drafts, Forms/Blank, their own bot). Setup now ends by telling them how corrections teach the PA.

## 1.4.3 (17 Nov 2026)
- Gender-neutral wording everywhere (guides, agents, scheduled tasks, tools): the kit is for any adviser, so it
  says "they" / "the adviser" instead of "she" / "her". No behaviour change.

## 1.4.2 (17 Nov 2026)
- Telegram line: the folders it reads (Telegram inbox, its memory folder, product and forms libraries) are now
  created up front, so she trusts them all at the first visible start. Before, a folder that appeared later made the
  hidden line wait on a "trust this folder?" question nobody could see.
- Setup guides checked end to end: Mac (Homebrew "Next steps", version checks, macOS pop-ups to expect), Windows
  (PATH note, paste tip), SETUP-FOR-CLAUDE (she types the /plugin commands; scheduled tasks added in the Claude app
  with the PA folder chosen; when to re-run the visible start; Windows hides the line after setup).

## 1.4.1 (17 Nov 2026)
- "Update the PA" from Telegram now restarts the line straight away on both Mac and Windows (`./pa line restart`
  runs on its own, so stopping the line no longer cuts off the update; before, the watchdog brought it back
  within 5 minutes).
- Windows: PDFs also find Edge/Chrome in their other install folders; `pa` falls back to the py launcher before
  setup; update.sh says "run setup first" if there's no Python environment; guides mention keeping the PA folder
  out of OneDrive.

## 1.4 (17 Nov 2026)
- **Windows support.** The kit now runs on a Mac or a Windows 10/11 PC. New SETUP-GUIDE-WINDOWS.md (the Mac guide
  is now SETUP-GUIDE-MAC.md; SETUP-GUIDE.md says which to use). SETUP-FOR-CLAUDE.md covers both.
- Windows: `setup.cmd` (first-time setup; `setup.cmd background` turns on the line at sign-in, watchdog, Drive sync and
  WhatsApp check with Task Scheduler, no administrator rights), `pa.cmd` (run a tool from PowerShell), `update.cmd`.
  The Telegram line runs hidden in its own console window; `--visible` shows it for first-run questions.
- One command for the Telegram line on both: `./pa line start | stop | status` (Tools/line.py; the Mac still uses
  tmux underneath). Inside Claude Code `./pa …` works on both (Claude Code uses Git Bash on Windows).
- Watchdog: also spots a line stuck on a start-up question (e.g. "trust this folder?") and posts once instead of
  restarting it every 5 minutes.
- Daily list: a new setup without a TOP list now says "No TOP list yet" instead of an error.
- .gitattributes keeps the right line endings for each system.

## 1.3 (16 Nov 2026)
- Financial health check: the FIC importer now reads every table by column heading, so a moved or added column can't
  shift the numbers; it stops and names the heading if one it needs is missing.
- Reads the v3 FIC in one go (Export!A1:AM115) and still reads v2. New from v3: policy Status / Type / Whose Policy /
  Hospital Ward / Rider dropdowns, a legacy target, the date of the review, holdings and risk profile from the
  Investments tab.
- Leaves out policies that aren't in force or that cover a spouse, child or parent (and says so). Flags cash values
  and holdings over a year old, policies with no type, and sample figures left in a renamed copy.

## 1.2.1 (16 Nov 2026)
- Telegram: a dropped connection no longer shows as "Topics is turned off"; the safety check retries 3 times and
  says "couldn't reach Telegram" if it still can't get an answer.

## 1.2 (16 Nov 2026)
- Product questions: answers about a client's policy now use the version of the plan they bought (checked against
  the issue date), and every answer says whether its source is client-facing ✅ or internal 🔒.
- Library search: `index` now also drops files that were deleted, renamed or moved (no more results pointing to
  missing files).

## 1.1 (16 Nov 2026)
- New, optional: WhatsApp reply check (Tools/whatsapp_scan.py), for Mac and Windows. Sorts everyone she has
  messaged into your turn / waiting / unsure by who sent the last message, adds "your turn" people to the To message
  list and posts a report to the Admin topic. Read only, never reads message text.
  Mac: reads WhatsApp's chat database (needs Full Disk Access once). Windows: reads the WhatsApp chat list.
  Turn on with config.json "whatsapp": {"enabled": true}, then ./setup.sh background (runs 4:07am).

## 1.0 (16 Nov 2026)
- First version for Mac: Telegram PA (HQ group, 4 topics, answer buttons, voice notes, background jobs,
  screenshot/status), daily To message list (premium, birthday, TOP intros with free times, done/skip/replied,
  nudges), morning brief, evening wrap, week ahead, meeting briefs, status board with away mode, pipeline updates,
  8 specialist agents, optional financial health check, product-library search, Drive sync, watchdog.
