---
name: fpms-lists
description: Fill or refresh the adviser's client policies file from lists they saved out of FPMS themselves (policy list, in-force lists, due dates, values, contacts). Use whenever they say "FPMS", "refresh / update my client list", "re-check everyone's policies", "here's my policy list", or put a file in Data/FPMS. The PA never opens, logs in to or automates FPMS; they save the lists and the PA does the rest.
---

# FPMS lists → client policies file

**The PA never opens FPMS.** GE does not allow AI tools on its systems, not even to read (CLAUDE.md ground rules). The
adviser logs in, saves the lists, and works from their own files from there on. If they ask you to open FPMS, say so in
one line and offer the steps below. Don't use the browser, computer control or scripts on any GE page.

## First time (ask for ONE list, then the next)
1. "In FPMS, open the list of **all your policies**. Select the table, copy it, paste it into a new Excel file, and save it as
   `Data/FPMS/policies.xlsx`. More than one page? Paste each page under the last one, headings and all." (An export or
   download button on their screen is fine too: .xlsx or .csv.)
2. `./pa fpms_import --columns` shows which headings were recognised (no client data). For each heading under "not used", ask what
   it means if it could matter, then save it in `Data/My Setup/fpms-columns.json`:
   `{"columns": {"due": ["Premium Due"]}, "statuses": {"premium holiday": "Inforce"}}`. Left side = the names the tool lists.
3. Ask for the **in-force lists** the same way (payment method, premium, next due date), then cash and fund values and contacts if
   they want them. Any list works as long as it has the policy number and at least two other columns.
4. `./pa fpms_import` = dry run. Compare the number of rows with the total FPMS shows them: fewer = a page is missing.
5. Go through "could not read" and "differs, yours kept" with them. Ask, never guess, what an unknown status means.
6. After their yes: `./pa fpms_import --go` (makes a copy of the workbook first; close it in Excel).
7. `./pa daily_reminders --dry`, and show them two or three clients to check against FPMS on their own screen.

## Refresh later
"Save new lists over the old ones in Data/FPMS", then steps 4 to 7. Suggest once a month, and after a busy week of new cases.

## Rules
- Lists win for status, premium, due date, payment method and values. Their own sum assured, start date, mobile, email and address stay.
- A policy missing from the lists is only reported. Nothing is deleted.
- Never show policy numbers, IDs or contact details in chat. The lists hold client data: they stay in Data/, never in Drive
  or a message. Offer to delete them once the import is checked; delete only after their yes.
- Premium says "not in the file"? Ask them to look at that one policy and tell you the figure.
- Filling FICs from the file afterwards: `fic-sheets` skill.
