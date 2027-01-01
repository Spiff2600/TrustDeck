<p align="center">
  <img src="assets/banner.svg" alt="TrustDeck — security questionnaires, answered from your evidence, never guessed" width="880"/>
</p>

<p align="center">
  <a href="https://github.com/Spiff2600/TrustDeck/actions/workflows/consistency.yml"><img src="https://github.com/Spiff2600/TrustDeck/actions/workflows/consistency.yml/badge.svg" alt="consistency checks"/></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT%20%2B%20proprietary-blue.svg" alt="scoped license: MIT for demo and tooling, proprietary for product content"/></a>
  <img src="https://img.shields.io/badge/CAIQ--Lite-124%20questions-1f3864.svg" alt="CAIQ-Lite: 124 questions"/>
  <a href="CONTRIBUTING.md"><img src="https://img.shields.io/badge/PRs-welcome-3ddc84.svg" alt="PRs welcome"/></a>
</p>

> **Status: hobby project.** I build TrustDeck to learn. It is not for sale,
> and there is nothing to buy or install.

Enterprise deal on the line, and procurement just sent a 212-question
security questionnaire. That's 10–15 hours of your week — $1,000+ of anyone's
time — and it'll happen again next month.

**TrustDeck** is a five-agent team that answers vendor security
questionnaires — CAIQ, SIG, and custom Excel monsters — from **your actual
documentation**, and refuses to answer anything it can't prove. Every answer
carries an inline citation to the policy it came from, and a hostile
Auditor agent red-teams every draft for overclaims before you ever see it.

## Results

<p align="center">
  <img src="assets/results.svg" alt="CAIQ-Lite: 44% auto-answered cold, 95% after onboarding. Demo flywheel: run 1 nine green and 12 minutes review, run 2 thirteen green and 2 minutes review" width="880"/>
</p>

| Run | Questions | 🟢 evidenced | 🟡 confirm | 🔴 routed to you | Your review time |
|---|---|---|---|---|---|
| [Demo, run 1](demo/acme-coverage-memo.md) (cold corpus) | 15 | 9 (60%) | 4 | 2 | ~12 min |
| [Demo, run 2](demo/acme-coverage-memo-run2.md) (6 gaps answered once) | 15 | 13 (87%) | 2 | 0 | ~2 min |
| [Format gauntlet](demo/acme-format-gauntlet-memo.md) (custom procurement format, same corpus) | 12 | 4 (33%) | 7 | 1 | ~11 min |
| [CAIQ-Lite, cold](benchmark/caiq-lite-benchmark-memo.md) (12 documents in 15 sections) | 124 | 55 (44%) | 0 | 69 | ~276 min |
| [CAIQ-Lite, onboarded](benchmark/caiq-lite-benchmark-onboarded-memo.md) (after 45-min interview) | 124 | 118 (95%) | 4 | 2 | ~12 min |
| [CAIQ-Lite, Relay onboarded](benchmark/caiq-lite-benchmark-relay-memo.md) (second corpus) | 124 | 116 (94%) | 5 | 3 | ~17 min |
| [Relay demo](relay-coverage-memo.md) (run live by the deployed product) | 15 | 9 (60%) | 4 | 2 | ~12 min |

Zero fabrications in every run — including honest, documented "no" answers
(no bug bounty, no SBOMs, no CMK). An evidenced "no" is a 🟢, because
auditors trust vendors who know what they don't have.

The Relay run is special: it was produced by the deployed product against
a second fictional company — owner-supplied facts gathered in a live
onboarding interview, then the full pipeline — including two overclaims
the Drafter wrote and the Auditor deleted:

<p align="center">
  <img src="assets/auditor-says-no.svg" alt="Two real Auditor verdicts from the live Relay run: a plausible RBAC claim and a training/NDA claim, both deleted because the cited evidence didn't support them" width="880"/>
</p>

You don't have to take these numbers on faith. The verdicts are artifacts in
the repo ([relay-auditor-verdict.json](relay-auditor-verdict.json)), so you can
re-run them yourself.

All benchmark data is fictional demo data (Acme and Relay). Every document
and answer library is labeled as demo data. The raw data files carry no
label: the questionnaire and completed-answer CSVs and spreadsheets, and the
auditor verdict files. Everything is reproducible from the files in this
repo — and
[checked in CI](.github/workflows/consistency.yml): every memo, register, and
library must reconcile, or the build fails. We audit our own numbers the way
the Auditor audits answers.

## How it works

```mermaid
flowchart LR
    Q[Questionnaire<br/>xlsx / csv / pdf / pasted] --> Lead[🔍 Lead]
    Lead -->|legal & insurance| Owner((You))
    Corpus[(Your Trust Corpus)] --> Librarian[📚 Librarian]
    Lead --> Librarian --> Drafter[✍️ Drafter] --> Auditor[🕵️ Auditor] --> Assembler[📦 Assembler]
    Assembler --> Out[Your original file, filled in<br/>+ 60-second Coverage Memo]
    Assembler --> Lib[(Answer Library)]
    Lib -.->|reuse next run| Librarian
```

| Agent | Mission |
|---|---|
| 🔍 [Lead](agents/lead.md) | Parses any format; routes legal & insurance questions to you, never the AI |
| 📚 [Librarian](agents/librarian.md) | Retrieves evidence from your docs; grades it STRONG / PARTIAL / NONE |
| ✍️ [Drafter](agents/drafter.md) | Writes reviewer-ready answers with inline citations |
| 🕵️ [Auditor](agents/auditor.md) | Red-teams every answer for overclaims — zero fabrications enforced here |
| 📦 [Assembler](agents/assembler.md) | Returns your original file filled in, plus the Coverage Memo and Gap Register |

Every answer is confidence-tagged: **🟢 evidenced** → send it ·
**🟡 partial** → 1-minute confirm · **🔴 no basis** → routed to you, never
guessed.

## Try the demo (10 minutes, no setup)

<p align="center">
  <img src="assets/coverage-memo.svg" alt="The Coverage Memo from the 15-question demo run: 9 evidenced, 4 needing a quick confirm, 2 routed as legal — about 12 minutes of review instead of 60" width="880"/>
</p>

The repo ships a complete worked example against a fictional company:

1. **Read the input:** [demo/acme-demo-questionnaire.csv](demo/acme-demo-questionnaire.csv)
   (or the [.xlsx version](demo/acme-demo-questionnaire.xlsx)) — 15 questions,
   the kind procurement actually sends.
2. **Read the corpus it answers from:** [demo/acme-sample-corpus.md](demo/acme-sample-corpus.md)
   — note the four facts it deliberately *doesn't* contain.
3. **See the output:** [demo/acme-demo-completed.csv](demo/acme-demo-completed.csv)
   / [.xlsx](demo/acme-demo-completed.xlsx) — cited answers, honest 🟡 flags on
   the four missing facts, legal questions routed, nothing invented.
4. **Check the receipts:** [demo/acme-auditor-verdict.json](demo/acme-auditor-verdict.json)
   shows the Auditor's per-question verdicts, including four answers it
   downgraded from 🟢 to 🟡.
5. **Watch the flywheel:** the owner answers the six gaps once
   ([demo/acme-gap-answers.md](demo/acme-gap-answers.md)), and
   [run 2](demo/acme-demo-completed-run2.csv) hits 13/15 🟢 with a ~2-minute
   review.
6. **Watch it handle a hostile format:** the
   [format gauntlet](demo/acme-format-gauntlet-memo.md) runs a custom
   procurement sheet — its own column schema, compound questions, a
   reverse-polarity "confirm you do NOT…", and a question whose honest answer
   is unflattering — against the same corpus. Coverage *drops* to 4 of 12,
   which is the point: a harder format doesn't create evidence, and the
   alternative is a tool that protects its coverage number by guessing.

TrustDeck is not available to buy or install. This repo is here so you can
read the method and check the numbers. On a real corpus, the Librarian would
first run the [20-minute onboarding interview](trustdeck-onboarding-interview.md).
Tier 1 handles short questionnaires; Tier 1+2 (~45 min total) covers all 17
CCM v4 domains — full CAIQ class.

## What's in this repo

| Path | Contents |
|---|---|
| [agents/](agents/) | The five agents' public contracts and the pipeline's shared rules (the full role specs are not published) |
| [demo/](demo/) | The complete worked examples (standard CAIQ-style run, the flywheel re-run, and the hostile-format gauntlet): corpus, questionnaire (csv+xlsx), answers, auditor verdicts, coverage memos, gap register, answer library |
| relay-*.md/.csv/.json | The second worked example — Relay Field Systems, produced live by the deployed product (interview results, corpus, verdicts, completed questionnaire, memo) |
| [benchmark/](benchmark/) | CAIQ-Lite (124 questions), the filled-in cold run, and the cold vs onboarded memos |
| [trustdeck-onboarding-interview.md](trustdeck-onboarding-interview.md) | Tier 1 of the onboarding interview, published in full (Tiers 2–3 and the CCM v4 / SOC 2 / ISO 27001 / NIST CSF coverage map are not published) |
| [scripts/](scripts/) | `check_consistency.py` — the CI-enforced cross-artifact number checks |
| [SECURITY.md](SECURITY.md) | Data handling: what to upload, what never to, and how demo data is isolated |

## Feedback

TrustDeck is a hobby project and is not for sale. Two ways to help:

- **[📊 Share your results](../../issues/new?template=share-results.md)** —
  post your Coverage Memo numbers from a real run (stats only, nothing
  confidential). Real-world results are the one proof this repo's demo can't
  generate.
- **[🚨 Report a fabrication](../../issues/new?template=report-fabrication.md)** —
  if TrustDeck ever claims something your evidence doesn't support, that
  report is a release blocker. Holding us to the zero-fabrication promise is
  the whole point.

## Known limitations

- **Conservative by design — it can understate you.** If the cited evidence
  doesn't support a claim, the claim doesn't ship, even when it's true
  elsewhere in your corpus (watch the Auditor cut a true-but-uncited
  training/NDA claim in [relay-auditor-verdict.json](relay-auditor-verdict.json),
  Q10). The Coverage Memo flags these so you can add the citation.
- **Runs vary — we measured it instead of hiding it.** This is an LLM
  pipeline; borderline questions can grade differently run to run.
  [Three blind re-runs of the cold benchmark](benchmark/variance-study.md)
  scored 58–60/124 against the then-published 56 — the published number is the floor, and the
  disagreements are listed by question ID.
- **Review time counts decisions, not reading.** The ~12-minute figures
  cover 🟡 confirms and 🔴 routing; skimming 🟢 answers before you send
  them — which you should do — adds a few minutes.
- **SIG:** TrustDeck fills in the SIG file your customer sends you; the
  public worked examples are CAIQ-format because SIG content is licensed
  by Shared Assessments. Format flexibility is demonstrated instead by the
  [format gauntlet](demo/acme-format-gauntlet-memo.md) — a custom
  procurement sheet with its own column schema, compound questions, and a
  Yes/No/Partial verdict column.

## Ground rules

- **TrustDeck drafts; you approve.** It will never fabricate a control you
  don't have — that's the point.
- All Acme data is fictional. Its documents are labeled as demo data, most
  with the banner "DEMO — Acme sample data." It is never cited on a real run.
- Legal and insurance questions are always routed to a human.
- TrustDeck is a personal hobby project. It is not a product of, or endorsed by, any employer.
- Contributions: see [CONTRIBUTING.md](CONTRIBUTING.md) and
  [WORKFLOW.md](WORKFLOW.md). License: [scoped](LICENSE) — the demo data,
  benchmarks, and tooling are MIT so you can audit and reproduce everything;
  the product content (agent contracts, interview) is source-visible but all
  rights reserved.

---

<p align="center"><i>Built by a cloud security architect with 20+ years in IT, 15 in enterprise infrastructure, cloud and security. A hobby project, built to learn.</i></p>
