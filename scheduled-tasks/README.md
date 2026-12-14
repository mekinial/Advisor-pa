# Scheduled tasks

Prompts for the Claude desktop app's scheduled tasks. They need the Google Calendar connector, so they run in
the Claude app, not launchd. During setup Claude creates them from these files. Times are Singapore time.
`<PA>` means the PA folder: replace it with the real full path when creating the task, in quotes
(Mac e.g. "/Users/jane/AdvisorPA"; Windows e.g. "C:\Users\jane\AdvisorPA": the tasks' shell on Windows is Git Bash,
which accepts that form in quotes). Choose the PA folder as each task's folder. The computer must be awake and the
Claude app open for them to run.

| Task | When | File |
|---|---|---|
| Daily To message list | 8:03am daily | daily-to-message.md |
| Morning brief (today's meeting briefs + yesterday's wrap + today, one message; since 1.6.0 also who waits on a reply, meetings without notes, and a ⚠️ Systems line if a job failed) | 8:30am daily | morning-brief.md |
| Nightly meeting briefs (optional: only if they prefer tomorrow's briefs the night before) | 9:07pm daily | nightly-meeting-briefs.md |
| Evening wrap (optional: only if they want a second message at night) | 9:43pm daily | evening-wrap.md |

Default (1.5.1): only the morning brief, so the adviser gets one message a day. If they pick the nightly briefs
and/or evening wrap, create those tasks too; the morning brief then reuses briefs that already exist and the
wrap line simply repeats less.
| Week ahead | Sunday 8:01pm | sunday-week-ahead.md |
| Performance Tracker fill (optional, 1.6.6: config `tracker.enabled`; needs the tracker's connector in the Claude app) | Sunday 9:15pm | sunday-tracker-fill.md |
| Nightly WhatsApp check (optional: whatsapp.enabled; opens chats only if whatsapp.read_chats) | 4:30am daily | nightly-whatsapp-check.md |
| Auto-resume after usage limit (optional) | every 30 min | auto-resume.md |
