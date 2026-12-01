---
name: product-library
description: Answer product questions from the adviser's own downloaded plan documents (config.json files.product_library) with `./pa library_search`. Use whenever they ask about a plan, rider, policy wording, benefit, exclusion, waiting period, premium term, surrender or claim condition, or "what do I tell the client about…", even if they don't mention the library. Quotes the document and page, picks the client's own plan version, and labels each source client-facing or internal.
---

# Product questions (their own product library, local only)

Moved out of CLAUDE.md in 1.5.3; rules unchanged.

- If they have downloaded plan documents into the folder in config.json files.product_library:
  `./pa library_search index` once (and after adding files), then `./pa library_search search "<words>"
  [--plan "<plan>"]`, read the matching page(s) and quote the document and page. Never answer product facts from
  memory. Keep it local: never upload these files anywhere.
- Typical use: checking product details and policy wording when they're unsure or a client asks for specifics.
- **The client's own version:** when the question is about a specific client's policy, look up its product name and
  issue date in Data/Client Policies.xlsx first, and quote the version of the plan they bought (older and replaced
  versions are usually in the "Withdrawn Plans" section; check document dates/version numbers against the issue date).
  Say which version and document you used. If you can't tell which version applies, say so and give both, labelled.
- **Client-facing or internal:** label every answer's source:
  ✅ client-facing (brochure, product summary, PIP, policy contract/wording, benefit illustration): wording may be shared;
  🔒 internal (training decks, agent guides, anything marked "For Internal Circulation"): for their understanding only,
  explain in their own words, never forward or quote it to clients. If unsure which it is, treat it as internal.
