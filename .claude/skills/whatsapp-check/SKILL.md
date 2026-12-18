---
name: whatsapp-check
description: "The adviser's WhatsApp check: open WhatsApp Web, read every chat with something new since the last check, update the WhatsApp notes and redraft the To message list (no duplicate lines), then re-post today's list. Used by the nightly scheduled task (mode nightly) AND whenever the adviser asks for a check during the day from desktop chat or Telegram (mode now): \"check WhatsApp\", \"run the check\", \"WA check\", \"check my chats\", \"read my WhatsApp and update the drafts\". Never sends anything."
---

# WhatsApp check (nightly and on demand)

Added in 1.6.9. ONE set of steps: the nightly scheduled task (scheduled-tasks/nightly-whatsapp-check.md) runs it in
mode **nightly**; the adviser's own runs (desktop chat or Telegram, any time of day) run it in mode **now**. Both read
only chats with a message since the last check (`./pa wa_check` keeps that time) and both update every affected
draft on the To message list.

Needs config.json `whatsapp.enabled` = true and `whatsapp.read_chats` = true (the adviser accepted that opening a
chat shows blue ticks). If read_chats is false: say so in one line and stop; `./pa whatsapp_scan run` still works.
Work in the PA folder; read CLAUDE.md, Me.md, Preferences.md and Voice.md first. Reports to the adviser: short,
action first (CLAUDE.md "Reports and summaries").

Hard rules: never send a message or contact anyone; in WhatsApp type ONLY a name in the chat search box; never click
in the message box, react, click links, or open photos/files. Don't edit the scripts during a run; if something looks
wrong, say it in the done/needs line.

## How it is started
- **Nightly**: the scheduled task. Follow scheduled-tasks/nightly-whatsapp-check.md in full (it uses the steps and
  rules below).
- **Desktop chat** ("check WhatsApp" / "run the check" at any time): run mode **now** in that chat, with the Claude
  in Chrome tools. Chrome must be open with WhatsApp Web logged in.
- **Telegram** (same words in HQ General): the Telegram line starts a background job, it never reads WhatsApp itself:
  `./pa run_job start follow-up "WhatsApp check now: follow .claude/skills/whatsapp-check/SKILL.md, mode now" --chrome`
  and replies "On it: WhatsApp check (new since <`./pa wa_check since`>), today's list will be replaced in 📲 To message".
- A check already running (`./pa wa_check since` says one started under 30 min ago and hasn't finished, or
  `./pa run_job list` shows a running WhatsApp check) → don't start a second one; say so.

## Mode now: the steps
1. `./pa hq_status start follow-up "WhatsApp check (on demand)"`, then `./pa wa_check start now`. It prints the
   cutoff (the last check, nightly or on demand) and the NEW-ROWS JS.
2. `./pa todo_list recheck`: who is on today's list now (to know whose line to update, not add).
3. Open WhatsApp Web (scheduled-tasks/nightly-whatsapp-check.md Part 2 step 1). Run the NEW-ROWS JS with the
   javascript tool; scroll the chat list and run it again until it says it reached the cutoff. NEW rows = the chats
   to read, picked by name as in "Which chats" below. Cap 40; over 40: clients and client groups first, then newest
   first. Note which were UNREAD.
4. Read each one (nightly step 4: one screen, note, decide REPLY / BUMP / NONE, and every side check: already sent,
   claims, paid, learn from sends, calendar, mark unread).
   **Update, never duplicate:** person already on today's list → `./pa todo_list done` / `paid` /
   `redraft "<name>" "<one message covering everything open for them>" [--what "<line>"]` / `checked`; NOT on the
   list and REPLY/BUMP → `./pa todo_list add` (it refuses to make a second line for someone already showing today and
   updates their line instead). The chat moved on (they replied, paid, agreed a time, the adviser already answered) =
   the old draft no longer fits: redraft or take it off. Everyone else on the list: nothing new in their chat, leave them.
5. `./pa draft_check --log now`, fix each FAIL with `./pa todo_list redraft`, re-run once.
6. Close the WhatsApp Web tab this run opened.
7. `./pa daily_reminders --refresh`: re-posts TODAY's To message list with the new drafts and deletes the earlier
   post, so the topic keeps ONE list. Before the morning post it posts nothing (the morning run uses the new drafts).
   If it says the earlier list could not be removed, add that to the report ("delete the morning list by hand").
8. `./pa wa_check done` (stopped before the cutoff: `--upto <HH:MM of the oldest chat read>`), then
   `./pa hq_status done follow-up "WhatsApp check: <K> chats read, <R> redrafted, <A> added, <D> off → 📲 To message"`.
9. Report (desktop chat reply, or the job summary run_job posts): max 6 lines: who needs a reply first, what changed on
   the list (names + few words), anything skipped and why. No client quotes, nothing sensitive. No separate Admin-topic
   report in mode now (the list itself is the result).

Skipped in mode now: Part 1 list scan, gone quiet, untracked clients, first-message check, number check and the
Admin post. Those stay nightly.

**Test / dry run** ("show me what it would change"): `./pa wa_check start now --dry`, read as above but run NO
`wa_notes` / `todo_list` / `cases` / calendar / Telegram command; list per person the line now on the list and the
draft you would write; `./pa daily_reminders --refresh --dry` shows the list it would post. Mark unread again any
chat that was unread.

## Which chats (both modes)
- **Read the conversation, not the preview.** Choose chats by NAME only, then open each one and read one screen; the
  conversation decides, not the preview or who spoke last.
- Skip: groups that are not client groups (below), channels, broadcast lists, company/brand/bank/delivery accounts,
  and the adviser's partner (name in Me.md, if they gave one).
- **Non-clients are possible prospects.** Friends, family, ex-colleagues and other contacts are read too. Always note
  them (`./pa wa_notes add`, short, internal; start the summary with "non-client"). Look for openings: life news (new
  job, job loss, promotion, wedding, baby, new home, retiring, a death in the family), money/insurance/health-cost
  talk, a business of their own, asking about the adviser's work. Opening found → one line in the report section
  "## 👀 Possible prospects" ("<name>: <signal, few words>"). Do NOT put a draft on the To message list for them
  unless they asked the adviser something still unanswered (then REPLY as usual); never pitch in a social chat; never
  add them to the pipeline (the adviser decides). If the chat was unread before you opened it, mark it unread again
  so the adviser's unread dots don't change.
- **Client groups** (some clients chat with the adviser in a group, e.g. a couple + the adviser): a group listed in
  `./pa wa_notes groups`, or whose name has the client-group word the adviser uses (Me.md, e.g. "CRM"), is read like
  a 1:1 client chat; every other group stays skipped, even if a client is in it. `./pa wa_notes known "<group>"` shows
  its members if listed. Not listed yet → the members are the clients IN the chat (the names under the group title, or
  the senders on screen), not names in the title (a group may be named after the children); match them with
  `./pa wa_notes known` / the pipeline, then `./pa wa_notes group-add "<group>" "<member>" "<member>"` (unsure who →
  say so in the report, don't guess). Note under each member it concerns (`./pa wa_notes add "<member>" "in group
  '<group>': …"`). A REPLY/BUMP line goes under the member who wrote / the main client (one line per household), with
  the what text ending "(reply in group '<group>')" so the adviser sends it there; the draft greets the people in the
  group. Before redrafting someone's line, `./pa wa_notes group-of "<name>"`: if they're in a client group, read that
  too; the newer conversation decides. Never add, leave, mute or change a group.
