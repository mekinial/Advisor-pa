Post the adviser's "week ahead" summary to their private Telegram group HQ. Read only (except Voice.md in step 4b); never contact clients, never change their calendar. Folder: <PA>.

1. List their Google Calendar events for the next 7 days (tomorrow through 7 days from now), Asia/Singapore.
2. Keep only client meetings and work events they attend (Me.md says how they title client meetings and what to ignore).
3. Write them to <PA>/Drafts/Meetings/week-ahead-meetings.txt, one per line, like "Tue 17 Nov 7:30pm · <you> x Ben" (empty file if none).
4. Run: cd <PA> && ./pa week_ahead --meetings-file "Drafts/Meetings/week-ahead-meetings.txt" --telegram
   It ends with the "🧾 PA report card" (pa_report.py, 1.6.0): drafts sent as written / edited / rewritten, mornings and nights the jobs ran, draft mistakes fixed before posting, numbers checked. Part of the same message: don't post it separately.
4b. **Learn from what they sent (1.6.0).** `./pa draft_learn report`. If it lists pairs: read them and Voice.md. For a pattern that shows in 2+ pairs (they shorten drafts, drop a phrase, ask "when are you free" instead of offering times, fewer emojis…), add ONE dated line per pattern under "## Learned from what you sent" at the end of Voice.md (create the heading if missing), max 3 new lines a week, never a duplicate of an existing line, never client names or message quotes with personal details. Then `./pa draft_learn report --mark`. If you added lines: `./pa telegram_post main "📝 Learned from your sent messages this week: <the new lines, short>. Say 'undo' to drop any."`. No pairs → skip quietly.
5. End with one line: "Week ahead posted" or the error. If the script fails, report it in one or two lines; don't edit scripts or data, don't re-run more than once.
