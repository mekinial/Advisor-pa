# Visual client reports (1.6.0)

Most clients won't read every word, so client reports are visual and short while keeping the meaning: a one-page
summary up front, and visuals on every later page too, especially for anything that shows a journey or runs over a
few pages.

Applies to every client-facing PDF made with `./pa make_pdf`: client-report, proposal-writer, meeting-prep (client
agendas) and investment-writer. The financial-health-check client PDF has its own visual renderer
(`.claude/skills/financial-health-check/scripts/client_report.py`); keep using it. Internal briefs for the adviser
don't need this.

The building blocks are CSS in Tools/make_pdf.py (`VISUAL`, classes `v-*`). Snippets to copy are at the end.

## Story order: start from their problem, not our products (SPIN)

Ask: would a client want to act on this report? Does it solve a problem they have? The visual rules below say how
a page looks; this says what order the story goes in. It follows SPIN (Neil Rackham, Huthwaite, from a study of
35,000 sales calls): in bigger decisions people act on a need they see for themselves, not on product features.

1. **Situation**: one line on where they stand (age, what matured, what pays them). Facts only, no more.
2. **Problem**: the one or two things that aren't sorted yet, in their words ("Your yearly payout stops at 77"). Tiles.
3. **Implication**: what happens if nothing changes, shown as a picture (a drop to S$0, a gap bar). This is what
   makes it matter. Use only the client's own figures; never scare or overstate.
4. **Need-payoff**: only now the options, each card saying what it does for *them* ("keeps paying after 77"), then
   questions for the client to answer. The client says what matters; the report doesn't decide for them.

**Problem first is the default for every client report and proposal.** Only two exceptions, where the answer goes
first and the problem follows in one line:
- the client asked a direct question ("What should I do with my S$50,000?"), so answer it first;
- a review where the problem was already agreed at an earlier meeting, so lead with the update.
If you don't know how the client raised it, use problem first.

Limits that win over persuasion:
- **No fact-find, no gap and no recommendation.** MAS (FAA-N16) requires a needs analysis before a recommendation.
  Without their expenses, CPF and other income, show the problem and ask the questions; don't claim a shortfall
  or pick a plan. With a fact-find (financial-health-check), state the gap and the fit.
- **Fair dealing**: balanced pros and cons for every option, non-guaranteed labelled, no pressure or urgency
  that isn't real (a real date, like a maturity or a premium ending, is fine).
- Who / what / why / when / where / how is still the checklist that nothing is missing. SPIN is the order; the six
  are the coverage; the journey and timeline visuals carry the "when".

## The rules

1. **Page 1 is the whole story on one page.** Someone who reads only page 1 knows where they stand, what the choices
   are and what to do next. It answers the six questions visually instead of a text "At a glance" table:
   - For: the cover line (Prepared for).
   - What we found and Where you stand today: the lead sentence, the split bar or tiles.
   - Why it matters: the "best for" line on each card, or a status chip per area.
   - When: the timeline.
   - Next steps: the 3 numbered steps.

   If page 1 can't answer one of them, add one short line for it rather than dropping it.
2. **Headings state the point.** Use "Your yearly income could be about S$13,750 to S$15,250", not "Income
   comparison". Someone skimming the headings alone should get the message.
3. **One visual per idea, then at most two short lines under it.** Sentences of 15 words or fewer, with one idea
   each. If a paragraph runs past about 3 lines, turn it into a visual, a list of 3 or fewer, or cut it.
4. **Journeys and anything spread over years get a visual:**
   - a `v-journey` track at the top of the section, with ages under the dates and the client's "you are here" in
     amber;
   - `v-lanes` when several plans run side by side over time (when they pay in, when each one pays them, when the
     money is safe);
   - a `v-tl` list for the dated detail.

   On a multi-page journey, repeat the journey track at the top of each stage page, with that stage marked
   `v-here`, so the reader always knows where they are.
5. **Pick the visual that fits the content** (table below). Plain tables are for the Details section at the back,
   or for a small table that really is clearer as a table, such as the next steps with who and when.
6. **Detail goes to the back.** Use a "Details" section (start it with `<div class="v-page"></div>`) for full tables,
   year-by-year values and product terms. The front pages carry the meaning; the back carries the proof.
7. **Compliance stays visible:**
   - Every bar or figure that isn't guaranteed is amber and says "not guaranteed" in its key or note.
   - Illustrations name their rate (e.g. 4.25% / 3.00%) and source (product information, the benefit illustration).
   - The disclaimer stays; make_pdf adds it.
   - Health details, NRIC, policy numbers and bank details are never shown.
8. **Calm, not flashy.** Use only the palette below and no new fonts. Emoji are fine sparingly in tables, but never
   in headings. Spend boldness in one place per page.
9. **No half-empty pages.** Only force a page break (`v-page`) before a big section that wouldn't fit. Let short
   sections flow on.

## Which visual for which content

| Content | Block | Example |
|---|---|---|
| One sum split into parts | `v-split` | S$14,125 kept close + S$50,000 to grow |
| 2 to 4 headline numbers | `v-tiles` (`v-good` / `v-warn` tints) | S$125 a month from month 43 |
| Options or plans side by side | `v-cards`, each with a `v-bf` "best for" line and 3 facts | the four options |
| Which option meets which need | `table.v-fit` with ●● / ● / – | income, legacy, access, safety |
| Amounts compared (income, cover, value) | `v-bars` + `v-row`; guaranteed `v-g`, not guaranteed `v-n`; one scale per block | yearly income with each option |
| Have vs need (gap) | `v-bar v-gap` with a `v-need` tick at the target | death cover vs a 9x income guide |
| Growth over time | stacked `v-row` bars, one per milestone, with a `v-need` tick at what they put in | value at Year 3/10/20/30/40 |
| Life or plan journey | `v-journey` (ages, `v-here`, `v-key-pt`) | 62 → 63 → 65 → 77 → for life |
| Several plans over the years | `v-lanes` + `v-axis` (pay in / pays you / `v-mark` safe from) | when each option pays |
| Dated detail | `ul.v-tl` (two columns with `v-two`) | the dates that matter |
| What to do next | `ol.v-steps` (3 to 5 steps) | talk, decide, sign |
| Status of each area | `v-chip v-fine-c` / `v-look` / `v-act` | Hospital: fine · CI: look at |

Colours: navy = guaranteed / what they have; amber = not guaranteed / needs a look / you are here; green = fine,
safe; grey = paying in, or not built for it; teal = money paid to them over time.

## Snippets (copy, then change the words and numbers)

Widths are percentages of the largest value in that block, so work them out from the figures:
`width = value / largest x 100`. Write the sums in the "Check before presenting" section so the adviser can see the
scale is honest. Never round a figure differently in the bar label and in the text.

```html
<p class="v-lead">Your plan paid out <b>S$64,125</b>. Keep <b>S$14,125</b> close, and choose how the other <b>S$50,000</b> should work for you.</p>

<div class="v-split"><div class="v-p2" style="width:22%">S$14,125</div><div class="v-p1" style="width:78%">S$50,000 to grow</div></div>
<div class="v-splitlbl"><div style="width:22%">stays in cash</div><div>you decide with your adviser</div></div>

<div class="v-h">Heading that states the point</div>
<div class="v-bars">
<div class="v-row"><div class="v-l">Option 1</div><div class="v-bar"><span class="v-g" style="width:57.4%"></span><span class="v-n" style="width:23%"></span></div><div class="v-amt">S$12,250</div></div>
</div>
<div class="v-key"><i class="v-g"></i>guaranteed<i class="v-n"></i>not guaranteed (illustrated at 4.25%)</div>

<!-- have vs need: scale to the larger of the two; the tick sits at need / scale -->
<div class="v-row"><div class="v-l">Death / TPD cover</div><div class="v-bar v-gap" style="overflow:visible"><span class="v-g" style="width:…%"></span><span class="v-need" style="left:…%"></span></div><div class="v-amt">S$… of S$… guide</div></div>

<div class="v-tiles">
<div class="v-tile v-good"><div class="v-big">End of Year 3</div><div class="v-lb">your S$50,000 is 100% guaranteed</div></div>
</div>

<div class="v-cards">
<div class="v-card"><div class="v-nm"><span class="v-num">1</span>Plan name</div><div class="v-bf">Best for: one short line</div>
<dl><dt>You pay</dt><dd>…</dd><dt>Income starts</dt><dd>…</dd><dt>Capital guaranteed</dt><dd>…</dd></dl>
<div class="v-val">S$1,500<span class="v-note"> a year</span></div><div class="v-bar"><span class="v-g" style="width:13%"></span><span class="v-n" style="width:37%"></span></div><div class="v-note">one line of detail</div></div>
</div>

<table class="v-fit"><tr><th>Your need</th><th>1 …</th><th>2 …</th></tr>
<tr><td>Regular income</td><td>●●</td><td class="v-no">–</td></tr></table>
<div class="v-key">●● strong fit, ● helps, – not what it’s built for</div>

<div class="v-journey">
<div class="v-here"><span class="v-age">Age 62</span><b>Dec 2026</b>Decide on the S$50,000</div>
<div class="v-key-pt"><span class="v-age">Age 65</span><b>May 2029</b>You turn 65</div>
</div>

<!-- lanes: left/width in % of the time axis. Axis 2026-2042: x = (year - 2026) / 16 x 100 -->
<div class="v-lanes">
<div class="v-lane"><div class="v-l">Plan name<small>one-line note</small></div><div class="v-track"><span class="v-pay" style="left:5.9%;width:12.5%"></span><span class="v-get" style="left:28.1%;width:71.9%"></span><span class="v-mark" style="left:24.7%"></span></div></div>
<div class="v-axis"><span style="left:0">2026</span><span style="left:25%">2030</span><span style="left:56.25%">2035</span><span style="left:87.5%">2040</span></div>
</div>
<div class="v-key"><i class="v-pay"></i>you pay in<i class="v-get"></i>it pays you<i class="v-markk"></i>money 100% guaranteed from here</div>

<div class="v-two">
<ul class="v-tl"><li class="v-here"><b>Dec 2026 (62)</b>: …</li><li><b>Oct 2027 (63)</b>: …</li></ul>
<ol class="v-steps"><li>Talk through your needs with your adviser</li><li>…</li></ol>
</div>

<span class="v-chip v-fine-c">Fine</span> <span class="v-chip v-look">Worth a look</span> <span class="v-chip v-act">Act now</span>
<p class="v-fine">Source and assumption line.</p>
<div class="v-page"></div>   <!-- page break before a big section, e.g. Details -->
```

Write these HTML blocks straight into the .md. Markdown isn't read inside them, so use `<b>` and curly ’ yourself.
Leave a blank line before and after each block.

## Check before handing over (every time)

1. Render, then look at **every page as an image**: `./pa pdf_pages "<pdf>"` writes `<pdf>-p1.png`, `-p2.png` …
   (delete the PNGs afterwards). Nothing may run past the footer. Labels must not be cut off. No half-empty pages.
2. **Every number matches the analysis or illustration**, and each bar's width matches its value.
3. Read only page 1 and the headings. Does the story still come through? If not, fix the headings.
