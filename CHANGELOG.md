# TrustDeck Changelog

## 2026-12-31: format gauntlet

- Added a 12-question custom procurement questionnaire run against the Acme
  corpus: 4 evidenced, 7 to confirm, 1 routed. The consistency check covers it.
- Removed the old price and marketplace wording from the first entry below.

## 2026-12-30: not for sale

- TrustDeck is now a hobby project. It is not for sale.
- Removed the price ladder, the marketplace listing copy, and every buy link.
- The consistency check now fails if a price or a buy link comes back.
- The entries below are history. They describe the project as it was then.

## v1.0.0 (2026-07-05) — Initial Release

**What's new:**
- First public release of TrustDeck
- 5-agent team: Lead, Librarian, Drafter, Auditor, Assembler
- Demo mode with Acme sample corpus
- Full pipeline runs in ~8 min (15 questions) to ~12 min (CAIQ-Lite, 124 questions)
- Zero fabrications — every answer is confidence-tagged 🟢/🟡/🔴

**Benchmark (CAIQ-Lite, 124 questions, Acme sample corpus):**
- 44% auto-answered with citations (55/124)
- 56% surfaced as gaps (69/124) — answer once, reuse forever
- 0% inferred — no silent guesses

**Knowledge assets included:**
- Onboarding interview v2 — 44 questions covering all 17 CCM v4 domains + AI add-on
- Acme sample corpus for demo mode
- Zero Trust reference index (Microsoft ZTA, Maester, ADPulse, AWS ZTA)

**Roadmap (next up):**
- SIG Lite question mapping
- ISO 27001 Annex A cross-references
- Quarterly corpus freshness check (proactive re-engagement trigger)