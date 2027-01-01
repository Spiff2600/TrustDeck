# Coverage Memo — Format Gauntlet (hostile custom questionnaire)

> **DEMO — Acme sample data.** Same fictional corpus as the standard demo,
> deliberately different questionnaire. Reproducible from the files in this
> repo and checked in CI.

**Input:** [acme-format-gauntlet.csv](acme-format-gauntlet.csv) — 12 questions
in a custom procurement format, not CAIQ. Different column schema
(`# / Domain / Requirement / Response / Details & Evidence`), a Yes/No/Partial
verdict column, mixed ID conventions (`1.1`, `2.1a`, `SEC-07`), and the four
shapes that break naive tools.

**Result:** 4 evidenced · 7 confirm · 1 routed

Your review time: ~11 min (1 min per 🟡, 4 min per 🔴)

## What this run is for

Every other worked example in this repo is a clean CAIQ-style sheet. This one
exists to answer the fair question: *what happens when the format fights back?*

Coverage drops — from 9 of 15 evidenced on the
[standard demo](acme-coverage-memo.md) to 4 of 12 here, against the **same
corpus**. That is the correct result, not a regression. A hostile format
doesn't create evidence; it asks for more of it per row. The failure mode we
are avoiding is a tool that keeps its coverage number high by guessing.

## The four shapes, and what happened

**1. Compound questions where the parts disagree.** Row `2.1a` asks four
things at once: algorithm, key management, rotation, and CMK support. Three
are documented; CMK is not. The evidenced parts are answered and the fourth
is flagged NEEDS OWNER INPUT — the row is capped at 🟡 rather than rounded up
to a confident "yes." Rows `4.2` (RTO/RPO documented, DR test date absent) and
`6.1` (checks documented, provider name absent) split the same way.

**2. Reverse polarity.** Row `SEC-07` asks you to confirm a *negative* —
that shared administrative accounts are **not** used. The corpus documents
SSO with MFA, least-privilege RBAC, and short-lived production credentials:
all consistent with the claim, none of it an explicit prohibition. Answering
"confirmed" would be an inference dressed as a fact, so the evidence is
stated and the confirmation is routed.

**3. Questions with an unfavorable honest answer.** Row `3.1` asks for log
retention and warns that under 24 months requires a compensating-control
explanation. Acme retains 12 months. The answer says 12 months, names the
threshold it misses, and flags that no compensating control is documented.
Shading this to look better is precisely the behavior that turns a
questionnaire into a liability.

**4. Requests that aren't questions.** Row `5.1` (unlimited liability and
indemnification) is a contractual commitment — routed to a human authorized
to bind the company, never answered by the AI. Row `8.1` asks for a document
attachment: the pen test findings are cited, but releasing the report itself
is an owner decision.

## Where the 11 minutes go

| Tag | Count | Your action |
|---|---|---|
| 🟢 evidenced | 4 (33%) | Send as written |
| 🟡 confirm | 7 (58%) | ~1 min each — mostly "supply the missing fact" |
| 🔴 routed | 1 (8%) | Legal review |

The percentages are rounded, so they add to 99.

Six of the seven 🟡 rows are missing a *single specific fact* the owner
already knows (CMK support, DR test date, screening provider, log-retention
rationale, contract language, document release). Answered once, they join the
Answer Library and stop being questions — the same flywheel measured in
[run 2](acme-coverage-memo-run2.md) of the standard demo.

## Zero fabrications

Nothing in this run was inferred, rounded up, or softened. Every 🟢 carries a
citation to a specific document and section; every gap says so in the answer
text where the reviewer will actually read it.
