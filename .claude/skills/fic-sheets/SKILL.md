---
name: fic-sheets
description: The adviser's own FIC (Financial Inventory Check) Google Sheets - set up the PA for their version by asking for their sheet, an example and their rules, then find, read, fill, check and create client FICs. Use whenever they say "set up my FIC", "new client", "make an FIC for X", "fill / update / fix X's FIC", "is X's FIC right", or a job needs a client's FIC link. For analysing the numbers (gaps, health check, legacy) use financial-health-check after this.
---

# FIC: set up, then read, fill and create

Run `./pa fic setup` first. If it isn't 6 of 6, offer the setup; for a one-off read you can go on without it.
Their own layout, links and rules live in `Data/My Setup/` (private, never part of updates). **Never edit this skill or
the layout in assets/ for one adviser**: change their copy. Their `fic-rules.md` and Preferences.md win over this page.

## Setup (about 20 minutes, ask ONE thing at a time, wait for the answer)
1. "Send me the link to the **blank FIC** you copy for each client." → `./pa fic master "<link>"`. None? Ask whether their
   leader or team has one they may use. Don't invent a sheet.
2. Read the headings row of its policies tab with the Sheets connector (row 6 in the standard layout, columns A to AZ),
   save it as a JSON list in Drafts/Status, `./pa fic check <file>`. Doesn't match → fix
   `Data/My Setup/fic-layout.json` with them (column letters, first row, client cells, and `clear` = every cell that holds
   sample figures in THEIR blank), show the changes in plain words, check again. Look at the client cells and the
   `clear` list yourself too: the check covers only the policies headings. Cells with formulas never go in `clear`.
3. "Send me one **finished FIC you're happy with**." → `./pa fic example "<link>"`. Read it and learn: where they put
   critical illness, children's plans, hospital plan notes, who pays. Tell them the patterns you see and ask if they're right.
4. "Which **Drive folder** holds your clients?" → `./pa fic folder "<link>"`.
5. Search Drive for "Financial Inventory Check" (or the name they use), show the list, and after their yes `./pa fic add` each.
6. **Their rules.** Offer the default for each, write the answer as one "- " line in `Data/My Setup/fic-rules.md`:
   - Critical illness and early critical illness: separate amounts, never added together? (default: yes)
   - A child's plan: kept out of the parent's cover totals, premium still counted? (default: yes)
   - A spouse's plan on their sheet: cover boxes blank? (default: yes)
   - Policy numbers in the FIC: yes or no? (default: no; if yes, they never leave the FIC)
   - Hospital plans: what should the note say (ward, deductible, pre-authorisation)?
   - Anything they always correct when someone else fills their FIC?
7. **Prove it:** pick a client together, make one test copy, they check it before you make any others.
When they correct a filled FIC later, add the rule to `fic-rules.md` and say "📌 Noted for next time".

## Fill rules (defaults; theirs win)
- Every cover amount goes in its own box as a number. Terminal illness = same as death unless the plan says otherwise.
- Late-stage CI rider → CI box only; early-to-late rider → early CI box only; accident plans → the accident boxes.
- Yearly premium = a full year's amount. Single premium: leave it empty and note the one-off amount.
- What a plan covers comes from their product library (`product-library` skill) or the policy itself, never from memory.
- A figure identical to the blank's sample is the template, not the client: treat it as missing.
- Never type over a formula. Never guess: leave it blank and say what's missing.

## New client
1. Already there? `./pa fic find "<name>"`, `./pa households show "<name>"`, a Drive search. Same family → same folder.
2. Copy the master into their folder as "<Full name> Financial Inventory Check". Never share it.
3. `./pa fic new "<full name>" Drafts/Status/fic-new.json` (`--blank` for a lead). In the copy: clear the `clear` ranges,
   insert `insert_rows` rows above `insert_above_row` (inherit from above, copy the formulas down), write the `updates` as
   if typed. Then delete the file: it holds policy numbers. If their rule is no policy numbers, remove `number` from
   their layout first.
4. Work through its "to check by hand" list: cover boxes, family table, plan types; then the fact-find answers.
5. **Check:** read the layout's `check_ranges`. No #REF!/#N/A, no sample figures, the premium total equals the rows, every
   plan's type fits, empty rows have no type. A "ready" tick can show on a $0: go by the figures.
6. `./pa fic add "<Full name>" "<link>"`, `./pa pipeline_update "<name>" --note "FIC set up"`.
7. Tell them: the link, what's filled, the 5 most important things still missing.

Changing the blank or many FICs at once: plan → their yes → keep a copy → try one file → they look → then the rest.
