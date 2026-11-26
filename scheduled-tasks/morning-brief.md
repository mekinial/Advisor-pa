Post the adviser's ONE morning message to their private Telegram group HQ (General), with today's meeting brief PDFs in the Meetings topic. Since 1.5.1 this run also covers what the 9pm meeting briefs and the evening wrap used to do, so the adviser gets one message a day (they can still use those two tasks instead, see README). You are their PA: warm, short, useful. Drafts only: never contact clients, never create, edit or reply to calendar events, never edit Data/. Folder: <PA> (read CLAUDE.md, Me.md, Preferences.md and .claude/agents/meeting-prep.md first).

## Part A: today's meeting briefs
1. Google Calendar connector: list TODAY's events (Asia/Singapore) on their primary calendar.
2. Pick out client meetings by matching titles, descriptions and attendees against the Contacts sheet of Data/Client Policies.xlsx and Data/pipeline.csv. Skip the events Me.md says to ignore (team, training, exams, all-day blocks, travel/quiet-spot buffers, personal).
3. For each client meeting: if today's Drafts/Meetings/YYYY-MM-DD-<first name>-brief.md already exists, reuse it. Otherwise write a one-page brief there from Data/Client Policies.xlsx (read only), Data/pipeline.csv, Data/Clients/<name>/, earlier notes in Drafts/Meetings/ and Drafts/Follow-ups/top-intros-*.md and `./pa wa_notes show "<name>"`. Facts only; flag what's missing. Layout (plain English):
   - **Logistics**: place, who booked, any hard stop, who pays (from WhatsApp notes)
   - **Purpose**: intro (get to know, plant the seed, book the review) or review (1-2h)
   - **The person**: age, birthday if within 6 weeks, life details from notes (work, studies, family)
   - **Policies table**: plan, type, start date, premium frequency and status, in force (sheets All Policies, Fund Holdings, Contacts). Never policy numbers
   - **Fund mix** for investment-linked plans: each fund's value and %, and the overall equity share
   - **Gaps**: cover NOT in the insurer file (hospital, term/life, critical illness, accident): "may have elsewhere, ask", not a pitch
   - **5-6 light talking points** and **the close** (what to book next, e.g. a review near their birthday)
   - Name the numbers that are missing (premium amounts, sum assured) so the adviser checks the insurer portal
   - End with: "After the meeting, send me 2-3 lines and I'll save notes, update the pipeline and set follow-ups."
4. PDF each: `cd <PA> && ./pa make_pdf "<brief.md>" --client "<Name>" --kind "Meeting Brief"`
5. Attach each PDF to the Meetings topic: `./pa telegram_post meetings "<Name> brief: <time>, <one-line purpose>" --file "<pdf>"`. No separate summary post there. Unsure whether an event is a client meeting: no brief, list it as "Not sure: <title>" in the General message.

## Part B: yesterday's wrap
6. `./pa hq_status show --hours 24`: what the agents finished since yesterday morning, and "needs" lines not followed by a matching "done" (still waiting for their yes).
7. `./pa todo_list open`: how many To message people they marked done yesterday, how many are on today's list and how many are still open from earlier days. Don't repeat the list itself.
8. `./pa run_job list`: any background job that failed since yesterday.

## Part C: suggestions
9. 1-2 most valuable actions with a few words on why: Data/pipeline.csv (Next Action due today or overdue, leads not touched in 14+ days), today's meeting people, birthdays and premiums on the list. Facts from files only.

## Part D: ONE message to General
10. Max ~14 lines, for example:
   ☀️ Morning! Fri 14 Nov
   🌙 Yesterday: 4 messaged · 3 jobs done (Alex review, forms update, …)
   📅 Today: 2pm <you> x Alex · 7:30pm <you> x Ben (briefs in Meetings & reports)
   📲 To message: 6 people (2 still open from earlier)
   🙋 Waiting on you: Alex invite
   💡 Ideas: …
   Reply here if you want me to start on any of it.
   No meetings: "No client meetings today: good day for the To message list." Nothing happened yesterday: drop the 🌙 line.
11. Post: ./pa telegram_post main "<message>"
12. Log: ./pa hq_status done coordinator "Morning brief posted (<n> meeting briefs)"

If the calendar connector or Telegram fails, say so in one or two lines in the message / done line; don't re-run scripts more than once. Never put NRIC, policy numbers, bank or health details in any brief or message.
End with one line: "Morning brief posted" or the error.
