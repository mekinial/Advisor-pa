# Advisor PA kit

A personal admin team for a financial adviser (Planners Inc / Great Eastern, Singapore): a PA on Telegram plus
specialist agents, running in Claude Code on the adviser's own **Mac or Windows PC**.

- **Set up:** SETUP-GUIDE.md picks the guide (SETUP-GUIDE-MAC.md or SETUP-GUIDE-WINDOWS.md) → then Claude follows
  SETUP-FOR-CLAUDE.md (same file for both).
- **Update:** Mac `./update.sh` · Windows `.\update.cmd` · or tell the PA "update the PA" on Telegram.
- **Run a tool:** Mac `./pa <tool> [args]` · Windows `.\pa.cmd <tool> [args]` (list: run it with no tool).
- **Telegram line:** `pa line start | stop | status` on both.

## What's in here (shared, same for everyone)
- CLAUDE.md: the core every chat reads: how the PA and agents work, ground rules (draft only, never contact anyone,
  never connect to GE systems), the two message styles (short action-first for you, who/what/why/when/where/how
  for clients). Guides/telegram-line.md: the Telegram line's full rules (loaded by its start-up hook).
- .claude/agents/: follow-up, admin-forms, data-analyst, meeting-prep, client-report, proposal-writer,
  investment-writer, drive-organizer. .claude/skills/: financial-health-check (optional),
  add-meeting-to-calendar (confirmed meetings + travel buffers on their own calendar), claims-cases (claims,
  servicing and pending cases) and product-library (product questions from their own library).
  Since 1.8.0: fic-sheets (their own FIC sheets: asks for their blank, an example and their rules, then fills and creates) and fpms-lists (client
  policies file from lists they save out of FPMS themselves).
- setup.sh (Mac) / setup.cmd + setup.ps1 (Windows): first-time setup and background jobs.
- Tools/: Telegram (hq.py, telegram_post.py), daily To message list (daily_reminders.py, todo_list.py,
  top_intros.py, slots.py), week ahead, status board, pipeline updates, background jobs, voice notes, PDFs,
  product-library search, Drive sync, the optional WhatsApp reply check (whatsapp_scan.py) and per-person
  WhatsApp notes (wa_notes.py), the claims / servicing / new-case tracker (cases.py), the Telegram line (line.py;
  Mac also start_line.sh / stop_line.sh) and watchdog. Since 1.6.0 also checks that keep the PA honest: job health
  (health_check.py), who's waiting on a reply (waiting.py), meetings without notes (notes_due.py), draft rule
  checks before the list posts (draft_check.py), learning from what you actually sent (draft_learn.py), wrong or
  shared contact numbers (number_check.py), families treated as one (households.py), the Sunday PA report card
  (pa_report.py) and page images of a PDF (pdf_pages.py). Since 1.6.6: overdue / lapsed premiums with each plan's
  grace and reinstatement rules (premium_rules.py) and the Performance Tracker's weekly counts (tracker_week.py, tracker_api.py with your own token). Guides/visual-reports.md: how client PDFs are made visual.
  Since 1.7.0: one client's policies in one command (client_policies.py), a nightly backup to another drive (backup.py),
  every command on one page (Guides/tools.md, checked by tools_check.py) and plan-first proposals (Guides/proposal-plan.md).
- scheduled-tasks/: prompts for the Claude desktop app's scheduled tasks.
- templates/: blank client workbook, pipeline, TOP list, Me/Preferences/Voice starters.
- Build-Your-Team/: teaching material for building your own agent team like a business (chief assistant →
  departments → specialists): a step-by-step guide, copy-ready templates (chief CLAUDE.md, department lead,
  specialist, skill), a one-page org chart and a workshop outline. Read only; nothing in it runs.

## What's NOT in here (private, per adviser, on their own computer only)
config.json, Me.md, Preferences.md, Voice.md, Data/ (clients, pipeline, policies), Drafts/ (everything the
agents write), Forms/Blank/, the Telegram bot token and chat ids (in ~/.claude/channels/telegram/).
These are listed in .gitignore, so they can never be committed or pushed, and updates never touch them.

## Rules that are built in
- Drafts only; nothing is ever sent to clients. Telegram posts go only to their private HQ group, and every tool
  refuses to post if anyone other than them and the bot is in the group.
- No NRIC, policy numbers or bank details in drafts or messages; health notes internal only.
- No AI connection to Great Eastern systems (Lifehub, GE portal): they download files themselves.
