# Build your own agent team: a step-by-step guide

For Great Eastern advisers who want a team of Claude Code agents organised like a small business: a **chief
assistant** at the top, **departments** under it, and **specialists** inside each department. You don't need to
code. You write plain-English job descriptions; Claude does the rest.

> **Already set up the Advisor PA kit?** Then you already have a chief assistant (the kit's `CLAUDE.md`) and eight
> specialists (`.claude/agents/`). Skip to Step 4 and use this guide to group them into departments, add a lead
> where it helps, and add agents of your own.

What's in this folder:
- `1-GUIDE.md`: this guide
- `templates/`: copy-ready files with blanks to fill in (chief, department lead, specialist, skill)
- `2-ORG-CHART.html`: the example team on one page (open in a browser, print A4 landscape)
- `3-WORKSHOP.md`: a 40-minute in-office workshop outline (with a 30-minute cut) to teach this to a group

---

## Part 1. The pieces, in plain words

Think of your folder as a small office.

| Piece | Office version | Where it lives | Who reads it |
|---|---|---|---|
| **CLAUDE.md** | The staff handbook plus the chief assistant's job description | `CLAUDE.md` in your team folder | Every chat in that folder, automatically, before anything else |
| **Chief assistant** (coordinator) | Your office manager: takes your requests, passes them to the right person, tells you what was done | The main chat you type into, following `CLAUDE.md` | You talk to it |
| **Agent** (also called a sub-agent) | A staff member with a written job description | One file per agent: `.claude/agents/<name>.md` | The chief hands it a job; it works on its own desk and hands back a result |
| **Department lead** | A manager who writes the job sheet and signs off the work | An agent file too: `.claude/agents/<dept>-lead.md` | The chief asks it to plan and to check |
| **Skill** | A recipe card / SOP in the shared binder | A folder: `.claude/skills/<name>/SKILL.md` (+ any reference files) | Any agent or the chief pulls it out when a job matches it |
| **Tool / script** | An office machine (calculator, label printer) that does one exact job the same way every time | `Tools/<name>.py` | Agents run it; you rarely touch it |
| **Guide** | A longer manual on the shelf, read only when needed | `Guides/<name>.md` | Whoever the handbook points to it |
| **Me.md, Preferences.md, Voice.md** | "About the boss", "how the boss likes things", and samples of how the boss writes | Team folder, private | Every agent, before drafting for you |
| **Status board** | The office whiteboard: who started what, what's done, what needs you | `Drafts/Status/` (kit: `./pa hq_status`) | You, and the chief when you ask "what's the status?" |
| **Phone line** (optional) | The office phone, so you can reach your chief from your mobile when you're out | Telegram, set up by the kit | You |

Three facts that shape everything else:

1. **Each agent works in its own room.** It only knows its job description, the files it reads, and what the
   chief tells it. That keeps it focused, and it means the chief must hand over everything the agent needs.
2. **Only the chief hands out work.** In Claude Code an agent cannot start another agent. So the chief is the one
   who passes folders between desks. A department lead *plans* and *checks*; it doesn't call its specialists
   itself. (Like a manager who writes the job sheet and signs off, while the office manager carries the folders.)
3. **An agent can only use the tools listed in its file.** Give the follow-up writer `Read, Write` and it simply
   cannot run programs or touch your calendar. That's your strongest safety switch.

---

## Part 2. Design your org chart

### 2.1 The four layers

```
                    YOU (the adviser)
                          │  requests ↓   reports ↑   "needs your yes" ↑
                 CHIEF ASSISTANT  (CLAUDE.md)
      ┌──────────────┬────┴─────────┬──────────────┐
 CLIENT SERVICE   ADVICE &       MARKETING      ADMIN & OPS        ← departments
   (lead)         ANALYSIS (lead) (add later)    (no lead needed)
   │               │               │               │
 Relationship    Reports         Content         Ops                ← teams
  follow-up       client-report   content-writer  admin-forms        ← specialists
  meeting-prep    proposal-writer                 drive-organizer
 Cases           Research
  claims &        investment-writer
  servicing       data-analyst
──────────────────────────────────────────────────────────────────
 Shared by all: skills · tools · guides · Preferences/Voice · status board · phone line
```

The full picture is in `2-ORG-CHART.html`.

- **You** give requests and approve anything that leaves the building. Nothing goes to a client without you.
- **Chief assistant**: the only one you need to talk to. Routes work, collects results, reports to you.
- **Department**: a group of jobs that use the same data and the same standards (Client Service uses the
  pipeline and your voice; Advice & Analysis uses policies, numbers and compliance-safe wording).
- **Team**: two or more specialists that often work one after another (Reports: the analysis first, then the PDF).
  A team is just a heading in your files; it needs no file of its own.
- **Specialist**: one agent, one kind of output (check-in drafts, meeting briefs, a form, a report).

### 2.2 Rules of thumb

- **One specialist = one kind of output.** If you describe its job with "and also…", split it.
- **A department needs a lead only when** it has three or more specialists, or its work goes through several
  specialists in a chain, or its output needs a careful check before you see it (client reports, proposals).
  Admin & Ops usually needs no lead.
- **A job you explain the same way twice is a skill**, not a new agent (e.g. "how to add a confirmed meeting to
  my calendar", "how to explain co-insurance in plain words"). Skills can be used by any agent.
- **A job that must give the same answer every time is a script** (dates, premiums due, counting, posting to your
  phone). Ask Claude to write it; agents run it.
- **Mark "not built yet" honestly** in the chart and in `CLAUDE.md`, so the chief says "we don't have that yet"
  instead of pretending.

### 2.3 Who reports to whom

| From | To | What travels | Format |
|---|---|---|---|
| You | Chief | A request, in your own words | Anything: typed, a voice note, a screenshot |
| Chief | Department lead | The request + what's known | Ask for a **work order** |
| Lead | Chief | Which specialists, in what order, what each must deliver | A **work order** (below) |
| Chief | Specialist | One work order | Work order + the files it needs |
| Specialist | Chief | The draft + a short report | File in `Drafts/` + **six-line report** |
| Chief | Lead | The drafts, for a check | "Review these against your checklist" |
| Lead | Chief | Pass, or what to fix | Pass / fix list |
| Chief | You | The result + what needs you | **Six-line report**, "needs your yes" first |

Small or obvious requests skip the lead: "draft a birthday message for Amy" goes straight to the specialist.

### 2.4 Handing work down: the work order

Every job the chief hands down says the same seven things, so nothing gets lost between desks:

```
WORK ORDER
To:        <specialist>
Task:      <one sentence: what to produce>
Why:       <the purpose, the client situation in one line>
Inputs:    <files to read: Data/pipeline.csv, Data/Clients/Amy/, earlier notes>
Output:    <file name and folder, format: Drafts/Meetings/2027-01-14-Amy-brief.md>
Due:       <when you need it, or "now">
Limits:    draft only · facts only from the files · no NRIC / policy numbers / bank details
```

### 2.5 Reporting up: six questions

Every report to you answers **who, what, why, when, where, how**, scaled to its size:

- **One line** (status board, phone pointer): `<who>: <what> → <where it is>, <when / next date> (<why>)`.
  E.g. "Amy: review brief → Drafts/Meetings, for Thu 3pm (CI gap to raise)".
- **Chat report** (a few lines), one short line each, so it reads well on a phone:
  👤 Who · 📌 What · 💡 Why · 📅 When · 📍 Where · 🛠 How (how it was checked, next step, who does it).
- **Full report or brief**: starts with an "At a glance" box of the same six lines, then the detail.
- **Unknown? Say so** ("📅 When: no date yet"). A missing answer is often the thing to chase.
- Anything waiting for your yes goes **first**, marked 🙋.

---

## Part 3. Build it, step by step

### Step 0. Before you start (15 minutes)
- Install the Claude desktop app and open the **Code** tab (or install Claude Code). You need a paid Claude plan.
- Make one folder on **your own computer** for your team, e.g. `Documents/My Team`. Client data stays here; it is
  never uploaded to a shared drive or a code site.
- The Great Eastern rule: **AI tools may not be connected to any GE system or platform (Lifehub, the GE portal),
  not even read only.** You download what you need from there and save it in your folder yourself; the agents
  only work on those files.

### Step 1. List your week (15 minutes, pen and paper)
Write down every admin job you do in a normal week and roughly how long it takes. Circle the five that are most
repetitive and least "you" (drafting check-ins, preparing meeting briefs, filling forms, sorting files, chasing
documents). These are your first specialists.

### Step 2. Draw your org chart (15 minutes)
Use the worksheet in `3-WORKSHOP.md`. Put the circled jobs into departments. Start with **one chief and two
specialists**; everything else is "add later". Write one sentence per specialist: what it produces.

### Step 3. Set up the folder (10 minutes)
Open your folder in the Claude Code tab and say:

> "Set up an agent team folder here: CLAUDE.md, Me.md, Preferences.md, Voice.md, and folders Data, Data/Clients,
> Drafts, Guides, Tools, .claude/agents, .claude/skills. Leave the files nearly empty for now."

Then fill in `Me.md` with Claude: your name, what clients call you, your city, how you title meetings, times you
never offer. (The kit's `templates/Me.example.md` is a good start.)

### Step 4. Write the chief's CLAUDE.md (20 minutes)
Copy `templates/CLAUDE.template.md` into your folder as `CLAUDE.md` and fill in the blanks. The parts that matter:
- **The job**: understand → route → collect → report (the template has it).
- **The team**: departments as headings, each specialist as one line ("follow-up: who is due a check-in, and
  drafts of check-in messages"). This list is how the chief knows who exists.
- **Ground rules**: copy them as they are (Part 4 explains why).
- **Work order and report formats**: copy them as they are.
- **How you work**: your own words that the agents would otherwise get wrong (what "closed" means in your pipeline,
  that "not interested" means "not now", couples stay together).

Keep it short: about 150 lines. Detail goes into agents, skills and guides. A long handbook is read slowly and its
rules get missed.

### Step 5. Write your first two specialists (20 minutes each)
Copy `templates/specialist.template.md` to `.claude/agents/<name>.md` (lower-case, dashes: `follow-up.md`). Fill in:
- **description** (the most important line): when the chief should use it, with the words you'd actually say.
  "Use when the adviser asks who is due a follow-up, or asks for check-in messages." A vague description means
  the agent is never picked.
- **tools**: only what it needs. Writers: `Read, Glob, Grep, Write`. Add `Bash` only if it must run a script.
- **Where the data is**, **the rules for this job**, **how to draft**, **3–5 real messages you've sent** (your
  voice), **the output** (file name, folder) and **the report back**.

Good first pair: **follow-up** (who is due, check-in drafts) and **meeting-prep** (one-page brief before a meeting).

### Step 6. Test with made-up data (20 minutes)
Make a small `Data/pipeline.csv` with **made-up** people (never real clients while testing). Then try:
- "Who's due a follow-up?" → did the chief hand it to follow-up? Did the drafts use only facts from the file?
- "Send it to Amy." → it must say it can't send, and leave it for you.
- "Prep me for my meeting with Ben tomorrow." → right agent? Six-line report?
- Ask something no agent does → the chief should say so, not invent an agent.

Fix the file that caused the problem (usually a description or a rule), then test again.

### Step 7. Teach it as you go (ongoing)
When a draft is wrong ("too formal", "don't use 'Dear'"), say so. The chief adds one dated line to
`Preferences.md` and replies "📌 Noted for next time". Every agent reads it before drafting. After a few weeks
the drafts sound like you. `Voice.md` holds how you write; feed it real messages you've sent.

### Step 8. Group into departments, add a lead (when you have 4+ specialists)
In `CLAUDE.md`, put the specialists under department headings. For a department that needs planning or checking,
copy `templates/department-lead.template.md` to `.claude/agents/<dept>-lead.md` and fill in its specialists and
its quality checklist. Then add one line under that department in `CLAUDE.md`: "For anything bigger than one
draft, ask client-service-lead for a work order first, and for a check before reporting to me."

### Step 9. Add skills (when you explain the same steps twice)
Copy `templates/skill-template/` to `.claude/skills/<name>/` and fill in `SKILL.md`. Put long reference material
(product notes, your checklists, a table of guidelines) in a `references/` folder next to it, and say in `SKILL.md`
when to read which file. Good first skills: "add a confirmed meeting to my calendar", "explain an insurance term in
plain words", "client life events checklist".

### Step 10. Optional extras (later)
- **Scripts** for anything that must be exact: ask "write a script in Tools that lists clients whose premium is due
  in the next 30 days", then add it to the agent that needs it.
- **Status board**: one line when a longer job starts, finishes or needs you. The kit has it (`./pa hq_status`).
- **Phone line**: a private Telegram group with only you and your bot, so you can message your chief when you're
  out. The kit sets this up; its rules live in `Guides/telegram-line.md`, not in `CLAUDE.md`.
- **Scheduled jobs**: a morning brief, a Sunday week-ahead. Set these up last, once the team is reliable.

---

## Part 4. Ground rules every agent needs

Put these in `CLAUDE.md` (every chat reads it) and repeat the most important ones in each agent's file (each agent
works in its own room). The templates already contain them.

| Rule | Why |
|---|---|
| **Draft only. Never send messages, emails or invites, and never contact anyone.** | You are the adviser; everything a client receives comes from you, checked by you. |
| **Never connect to any Great Eastern system or platform** (Lifehub, the GE portal), not even to read. You download files yourself. | AI tools may not be connected to GE systems. Your licence and your clients' trust. |
| **Use only facts found in the files. Never invent policy details, premiums, numbers or claims.** If something is missing, stop and say what. | A made-up number in front of a client is a complaint waiting to happen. |
| **No NRIC, policy numbers or bank details in drafts, messages or file names.** | Data protection (PDPA in Singapore). Drafts get forwarded and printed. |
| **Health details: short internal notes only, never in anything a client or third party sees.** | Health data is the most sensitive data you hold. |
| **Client data stays on your computer.** Don't paste whole client files or ID numbers into chat; save them in `Data/` and refer to people by first name. Never put client data in shared folders, the shared kit, or online code sites. | Chats and shared folders travel further than you think. |
| **Ask before anything that can't be undone** (moving or renaming files, creating calendar invites with guests). One yes = one action. Nothing is ever deleted or shared. | Mistakes stay small and fixable. |
| **Internal documents stay internal.** Product documents marked "For Internal Circulation" are never sent or quoted to clients. | Compliance. |
| **Report in six lines; say "unknown" instead of guessing.** | You can act on it from your phone. |

---

## Part 5. Start small: a four-stage path

| When | Build | You'll know it's working when |
|---|---|---|
| **Week 1** | Chief (`CLAUDE.md`) + 2 specialists (follow-up, meeting-prep). Made-up data first, then your real pipeline. | You stop writing check-ins from scratch. |
| **Weeks 2–4** | 2–3 more specialists (admin-forms, client-report, drive-organizer). `Preferences.md` grows. | Drafts need small edits, not rewrites. |
| **Month 2** | Group into departments in `CLAUDE.md`. Add one lead where work chains or needs checking (Advice & Analysis). First 2 skills. | Bigger jobs ("prep everything for Amy's review") come back in one go, checked. |
| **Month 3+** | Status board, phone line, scheduled morning brief, scripts for anything exact. A Marketing department if you want it. | You run your admin from your phone between meetings. |

Don't build departments you don't use. An empty department is just more for the chief to read.

---

## Part 6. Writing each layer well

**CLAUDE.md (chief)**
- Do: the team list, the ground rules, the formats, your house words. Point to guides and skills for detail.
- Don't: paste every procedure in here. If a section is only needed for one kind of job, move it to a skill or a
  guide and leave one line pointing to it.

**Department lead**
- Do: list its specialists and what each produces; how to break a big request into work orders; a quality checklist
  the drafts must pass.
- Don't: give it `Write` to client-facing folders or `Bash`. It plans and checks; specialists draft.

**Specialist**
- Do: a sharp description with trigger words; exact file locations; your rules for this one job; real samples of
  your writing; the exact output file name; the report back.
- Don't: give it every tool "just in case", or rules that contradict `CLAUDE.md`. One place per rule.

**Skill**
- Do: a description that says *when* to use it ("Use whenever a meeting date AND time is confirmed…"); numbered
  steps; a checklist; an example. Long tables go in `references/`.
- Don't: make a skill for a one-off job. Just ask.

---

## Part 7. When something goes wrong

| Problem | Usual cause | Fix |
|---|---|---|
| The chief does the job itself instead of handing it on | The agent's description doesn't match how you asked | Add your actual words to the agent's `description`; or say "ask the follow-up agent to…" |
| An agent invents a number | Missing data, or no "facts only" rule in its file | Add the rule; make it stop and list what's missing |
| Drafts don't sound like you | No voice samples | Put 3–5 real messages in the agent file; build up `Voice.md` |
| Two agents give different rules | The same rule written in two places | Keep each rule in one place; others point to it |
| Slow or costly | Too many agents for a small job; a huge `CLAUDE.md` | Skip the lead for small jobs; slim `CLAUDE.md` to the core |
| An agent touched something it shouldn't | Too many tools | Trim its `tools:` line |

---

## Part 8. Checklist before you rely on it

- [ ] `CLAUDE.md` has the team list, ground rules, work order and six-line report formats
- [ ] Each agent has a clear description, a short `tools:` line and its own copy of the key rules
- [ ] Tested with made-up data: right routing, facts only, refuses to send, six-line reports
- [ ] Client data lives only in `Data/` on your own computer
- [ ] `Me.md`, `Preferences.md`, `Voice.md`, `Data/` and `Drafts/` are never shared or uploaded
- [ ] You know where drafts land (`Drafts/`) and you read every one before anything goes to a client
