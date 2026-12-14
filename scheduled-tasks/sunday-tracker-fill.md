Fill the adviser's Performance Tracker for the week that ends today (Sunday), then post one summary line to their
private Telegram group HQ. Folder: <PA>. Only for advisers who use the Planners Inc Performance Tracker and saved
their own token (`./pa tracker_api token`, config.json `tracker.enabled`: true). Never contact clients, never delete
anything. Every tracker call goes through `./pa tracker_api call <tool> '<json args>'` (it uses their token; never
read, print or ask for the token).

1. `cd <PA> && ./pa tracker_week --json`. If `already_logged_by_pa` has a date, stop: "Tracker: week already logged".
2. `./pa tracker_api check`. If it says "Not working", run
   `./pa telegram_post main "⚠️ Tracker not filled: <its reason in a few words>. At the computer: ./pa tracker_api token, then say 'fill the tracker for last week'."`
   and stop.
3. `./pa tracker_api call get_logging_guide '{}'` and follow its rules (it changes; read it each time).
4. `./pa tracker_api call list_bd_categories '{"date": "<Sunday>"}'`. For each row in `bd_rows` from step 1:
   - If that row's category already shows `loggedThisWeek` > 0, don't add to it (it may already hold these). List it
     under "check on the site" instead.
   - Otherwise call `log_bd_activity` once per person (`./pa tracker_api call log_bd_activity '{...}'`): `row` = the key, `date` = that person's date, `times` = 1,
     `names` = [their name as written] (one name per count, the tracker wants them). Use only the rows and people from step 1: never
     add, guess or round a number.
   - The "TOP — transfer of policies" row (bd-cold-top) IS logged like the others, even though the tracker's note
     says it fills it from profiles (profiles only count TOP clients, not the outreach).
   - If the API refuses or fails for a row: if Claude in Chrome is connected, type that row's number on the tracker
     website instead (the right year > My sheet > that row and week) and say so; otherwise put "<row> <n>: type it in
     by hand" in the step 7 post. Never retry a refused call more than once.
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
