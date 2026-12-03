---
name: <skill-name>
description: <What it does, in one sentence>. Use whenever <the situations and the words that should trigger it, e.g. "a client meeting has a confirmed date AND time", "the adviser says 'put it in my calendar'", "a WhatsApp screenshot shows a client agreeing a slot">. <Optional: when NOT to use it.>
---

<!--
TEMPLATE: a skill (a recipe card any agent, or the chief, can use).
Copy this whole folder to .claude/skills/<skill-name>/ (lower case, dashes) and fill every <blank>.
Delete these comment blocks when you're done. Add one line pointing to it in CLAUDE.md.

The description decides when the skill is used: say WHEN, with the real words and situations.
Long material (tables, product notes, checklists) goes in a references/ folder next to this file; say below
which file to read when. Scripts it needs can go in a scripts/ folder or in Tools/.
-->

# <Skill title>

<Two lines: what this is for and what a good result looks like.>

## When to use it
- <Situation 1>
- <Situation 2>
- Not for: <what it doesn't cover, and where to go instead>

## Before you start
- Read: <files, e.g. Me.md for working hours, Preferences.md>
- You need: <the facts that must be known, e.g. "date AND time agreed by both sides">.
  If any is missing, stop and say what's missing. Don't guess.

## Steps
1. <First step, specific: what to read, what to check>
2. <Second step>
3. <…>
4. Save the result to <folder / file pattern>, or <what changes where>.
5. Tell the adviser in one line: `<who>: <what> → <where>, <when>`.

## Checks before you finish
- [ ] Facts only from the files; nothing invented
- [ ] No NRIC, policy numbers, bank details; no health details in anything client-facing
- [ ] Nothing sent or shared; anything that can't be undone had the adviser's yes
- [ ] <Skill-specific check>

## Example
**Input:** <a short made-up example, e.g. "Amy says yes to Thu 3pm at Tampines">
**Result:** <what the skill produces, e.g. "Calendar: 'Amy x <name>: Review', Thu 3–5pm, Tampines; one line to the
adviser">

## Reference files (optional)
- `references/<file>.md`: <what's in it; read it when…>
