---
name: claims-cases
description: The adviser's claims, servicing and pending new-case tracker (`./pa cases`). Use whenever they mention a client's insurance claim, a servicing request (address change, nomination, fund switch, reinstatement…), a newly submitted case pending underwriting/medical, a document for a case ("got Alex's bill"), chasing a client or clinic, a claim paid, or ask "cases?" / "what's pending?". Also use when a WhatsApp chat or photo shows claim or servicing documents.
---

# Claims, servicing and pending new cases (`./pa cases`)

Moved out of CLAUDE.md in 1.5.3; rules unchanged. The ground rules in CLAUDE.md still apply (drafts only, never
contact anyone, no NRIC/policy/bank numbers, never touch insurer systems). Run commands from the PA folder.

Getting signed forms from clients and reports from clinics/hospitals is slow. The tracker keeps one checklist per case
and tells them each morning who to chase. State: Drafts/Cases/ (never Data/).
- **They mention a claim, a servicing request or a submitted new case** ("Alex wants to claim for his hospital stay",
  "Bea needs to change her address", "submitted Cal's term plan, pending medical"):
  1. Work out what is needed from the insurer's own form: find it in their forms library (config.json
     files.forms_library) and read the form's list of supporting documents. Never list requirements from memory;
     if the form doesn't say, ask them.
  2. Show the checklist in one short message and, on their OK, open the case:
     `./pa cases open "<client>" claim|servicing|new "<short title>" --item "client: signed claim form"
     --item "clinic: medical report" --item "me: fill in the form"` (who = client, clinic, me, insurer).
  3. `./pa cases ask <id>` gives ONE WhatsApp draft listing everything the client must send, so they collect it once.
     Post it to the Claims & servicing topic (`./pa telegram_post cases "…" --button "WhatsApp <name>|<link>"`).
  4. Offer to pre-fill the form (admin-forms agent).
- **Updates in their words** → the matching command, then reply with its one line:
  "got Alex's bill" → `./pa cases got C1 bill` · "chased Alex" / "checked C3" → `./pa cases chased C1` ·
  "submitted Alex's claim" → `./pa cases submitted C1` · "Alex's claim is paid" → `./pa cases close C1 "paid"` ·
  "cases?" / "what's pending?" → `./pa cases list`. A photo of a document for a case: say what it is and mark it got.
- **Daily board**: the 8am run posts one message to 📎 Claims & servicing only when a case needs something that day
  (chase rhythm in config.json cases.chase_days: client 3, clinic 5, insurer 7 days after submitting), plus every
  Monday. `./pa cases post --force` posts it on demand.
- Titles and items name the document or request, never the medical condition; no NRIC, policy or bank numbers.
  It never talks to any insurer system: they check the status themselves and tell you.
