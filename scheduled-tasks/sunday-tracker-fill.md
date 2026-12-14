Fill the adviser's Performance Tracker for the week that ends today (Sunday), then post one summary line to their
private Telegram group HQ. Folder: <PA>. Only for advisers who use the Planners Inc Performance Tracker and have its
connector set up in the Claude app (config.json `tracker.enabled`: true). Never contact clients, never delete anything.

1. `cd <PA> && ./pa tracker_week --json`. If `already_logged_by_pa` has a date, stop: "Tracker: week already logged".
2. Check the tracker connector is there: call its `list_years` tool. If there's no such tool or it fails, run
   `./pa telegram_post main "⚠️ Tracker not filled: its connector isn't connected in the Claude app. Reconnect it (Settings > Connectors), then say 'fill the tracker for last week'."`
   and stop.
3. Call the tracker's `get_logging_guide` and follow its rules (it changes; read it each time).
4. Call `list_bd_categories` with `date` = the Sunday. For each row in `bd_rows` from step 1:
   - If that row's category already shows `loggedThisWeek` > 0, don't add to it (it may already hold these). List it
     under "check on the site" instead.
   - Otherwise call `log_bd_activity` once per person: `row` = the key, `date` = that person's date, `times` = 1,
     `names` = [their name as written] (one name per count, the tracker wants them). Use only the rows and people from step 1: never
     add, guess or round a number.
   - Never log the "TOP — transfer of policies" row: the tracker fills it from client profiles itself.
5. Don't call `set_daily_status`, `submit_plans`, `log_week_options`, `add_challenge_rep` or anything that changes a
   client profile. Those need the adviser's own yes (the tracker's rule). Instead, from `pipeline_notes`, list at most
   5 items that look like a tracker entry (a sale accepted or submitted, a review or opening/closing meeting held, a
   pitch), each with what you'd log: "Jeco: sale accepted 6 Dec (ACCP 2), add to profile + submit?". A meeting that
   was only booked or planned is not one. Skip anything unclear.
6. `./pa tracker_week --mark <Sunday>` once step 4 is done (even if nothing needed logging).
7. Post the result: `./pa telegram_post main "📊 Tracker week <Mon d Mon> - <Sun d Mon>: <row> <n>, <row> <n> (or nothing to count). <k> to confirm: <short list>. Reply 'yes 1,3' to log them."`
   One message, no NRIC, policy numbers, bank or health details.
8. End with one line: what was logged, or the error. If something fails, say so in one or two lines; don't edit
   scripts or data, don't retry more than once.
