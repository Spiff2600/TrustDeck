# -*- coding: utf-8 -*-
"""Builds a small repo tree that satisfies every consistency rule.

Everything written here is made-up test data. "Contoso Example Co" and the
"Example Policy" documents do not exist. The tree copies only the shape the
checker reads: the same file names, the same columns and the same published
counts. Tests then break one thing at a time and watch the checker report it.
"""
import csv
import json

GREEN = "\U0001F7E2"
YELLOW = "\U0001F7E1"
RED = "\U0001F534"

# The two watermark strings are product text. They are spelled with escapes so
# this file stays plain ASCII.
ACME_WATERMARK = "DEMO \u2014 Acme sample data"
RELAY_WATERMARK = "DEMO \u2014 Relay sample data"

DEMO_IDS = [f"Q{n}" for n in range(1, 16)]
RUN1_YELLOW = {"Q3", "Q7", "Q9", "Q10"}
RELAY_YELLOW = {"Q3", "Q7", "Q9", "Q13"}
LEGAL = {"Q14", "Q15"}

BENCH_IDS = [f"CAIQ-{n:03d}" for n in range(1, 125)]
RELAY_BENCH_YELLOW = {"CAIQ-022", "CAIQ-084", "CAIQ-103", "CAIQ-115", "CAIQ-119"}
RELAY_BENCH_RED = {"CAIQ-056", "CAIQ-075", "CAIQ-089"}

DEMO_COLUMNS = ["Question ID", "Category", "Question", "Vendor Response",
                "Reviewer Notes"]
BENCH_COLUMNS = ["QuestionID", "Category", "Domain", "Question"]
COMPLETED_COLUMNS = BENCH_COLUMNS + ["Vendor Response", "Confidence"]

NEEDS_INPUT = "NEEDS OWNER INPUT"

GAUNTLET_IDS = ["1.1", "1.2", "2.1a", "2.2", "SEC-07", "3.1", "4.1", "4.2",
                "5.1", "6.1", "7.1", "8.1"]
GAUNTLET_GREEN = {"1.1", "1.2", "2.2", "7.1"}
GAUNTLET_RED = {"5.1"}
GAUNTLET_COLUMNS = ["#", "Domain", "Requirement / Question",
                    "Response (Yes/No/Partial/N/A)", "Details & Evidence"]


def write_text(root, relpath, text):
    path = root / relpath
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_json(root, relpath, data):
    write_text(root, relpath, json.dumps(data, ensure_ascii=False, indent=1))


def write_csv(root, relpath, columns, rows):
    path = root / relpath
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns, quoting=csv.QUOTE_ALL)
        writer.writeheader()
        writer.writerows(rows)


def memo(watermark, tallies, minutes, extra=""):
    """A coverage memo with the three tally lines and the review time line."""
    (g, gp), (y, yp), (r, rp) = tallies
    return (
        "TEST COVERAGE MEMO (made-up fixture)\n"
        f"> **{watermark}.** Made-up test data.\n\n"
        f"{GREEN} Auto-answered, fully evidenced ........ {g} ({gp}%)\n"
        f"{YELLOW} Drafted, needs your confirmation ....... {y} ({yp}%)\n"
        f"{RED} Needs your input ....................... {r} ({rp}%)\n\n"
        f"Your review time: ~{minutes} min   (manual baseline: ~60 min)\n"
        f"{extra}"
    )


def demo_row(qid, response, notes):
    return {"Question ID": qid, "Category": "Example",
            "Question": f"Made-up question {qid}?",
            "Vendor Response": response, "Reviewer Notes": notes}


def build_format_gauntlet(root):
    asked, done = [], []
    for n, qid in enumerate(GAUNTLET_IDS, start=1):
        base = {"#": qid, "Domain": "Example",
                "Requirement / Question": f"Made-up requirement {qid}?"}
        asked.append(dict(base, **{"Response (Yes/No/Partial/N/A)": "",
                                   "Details & Evidence": ""}))
        if qid in GAUNTLET_GREEN:
            verdict, notes = "Yes", f"{GREEN} evidenced"
            details = f"Made-up answer {n}. (Example Policy v1, section {n})"
        elif qid in GAUNTLET_RED:
            verdict, notes = "Routed", f"{RED} routed (contract term)"
            details = "Not answered by TrustDeck: a made-up contract term."
        else:
            verdict, notes = "Partial", f"{YELLOW} partial, confirm"
            details = (f"Made-up partial answer {n}. (Example Policy v1) "
                       f"{NEEDS_INPUT}: confirm the missing detail.")
        done.append(dict(base, **{"Response (Yes/No/Partial/N/A)": verdict,
                                  "Details & Evidence": details,
                                  "Reviewer Notes": notes}))
    write_csv(root, "demo/acme-format-gauntlet.csv", GAUNTLET_COLUMNS, asked)
    write_csv(root, "demo/acme-format-gauntlet-completed.csv",
              GAUNTLET_COLUMNS + ["Reviewer Notes"], done)
    write_text(root, "demo/acme-format-gauntlet-memo.md", (
        "# Made-up gauntlet memo (fixture)\n"
        f"> **{ACME_WATERMARK}.** Made-up test data.\n\n"
        "**Result:** 4 evidenced \u00b7 7 confirm \u00b7 1 routed\n\n"
        "Your review time: ~11 min\n\n"
        "Coverage drops from 9 of 15 to 4 of 12.\n\n"
        "| Tag | Count |\n|---|---|\n"
        "| evidenced | 4 (33%) |\n| confirm | 7 (58%) |\n| routed | 1 (8%) |\n"))


def build_acme_demo(root):
    run1, run2, verdict, library = [], [], [], []
    for n, qid in enumerate(DEMO_IDS, start=1):
        evidenced = f"Made-up answer {n}. (Example Policy v1, section {n})"
        owner = f"Made-up owner answer {n}. (Owner Gap Answers, 2026-01-01)"
        if qid in LEGAL:
            text1 = f"{NEEDS_INPUT}: legal question, routed to the owner."
            run1.append(demo_row(qid, text1, f"{RED} routed to owner (legal)"))
            run2.append(demo_row(qid, owner, f"{YELLOW} legal, confirm before send"))
            verdict.append({"question_id": qid, "verdict": "approved",
                            "final_text": text1, "one_line_note": "Routed."})
            library.append({"question_id": qid, "answer": owner,
                            "category": "Demo (made-up fixture)",
                            "confidence": "yellow",
                            "source": "owner-confirmed (Owner Gap Answers)"})
        elif qid in RUN1_YELLOW:
            text1 = f"{evidenced} {NEEDS_INPUT}: confirm the missing detail."
            run1.append(demo_row(qid, text1, f"{YELLOW} partial, confirm"))
            run2.append(demo_row(qid, owner, f"{GREEN} evidenced (gap answered)"))
            verdict.append({"question_id": qid, "verdict": "revised",
                            "final_text": text1, "one_line_note": "Downgraded."})
            library.append({"question_id": qid, "answer": owner,
                            "category": "Demo (made-up fixture)",
                            "confidence": "green",
                            "source": "owner-confirmed (Owner Gap Answers)"})
        else:
            run1.append(demo_row(qid, evidenced, f"{GREEN} evidenced"))
            run2.append(demo_row(qid, evidenced, f"{GREEN} evidenced"))
            verdict.append({"question_id": qid, "verdict": "approved",
                            "final_text": evidenced, "one_line_note": "Matches."})
            library.append({"question_id": qid, "answer": evidenced,
                            "category": "Demo (made-up fixture)",
                            "confidence": "green", "source": "corpus"})
    write_csv(root, "demo/acme-demo-completed.csv", DEMO_COLUMNS, run1)
    write_csv(root, "demo/acme-demo-completed-run2.csv", DEMO_COLUMNS, run2)
    write_json(root, "demo/acme-auditor-verdict.json", verdict)
    write_json(root, "demo/acme-answer-library.json", library)
    write_text(root, "demo/acme-coverage-memo.md",
               memo(ACME_WATERMARK, [(9, 60), (4, 27), (2, 13)], 12))
    # The second mention of "~2 min" below is deliberate. A check that looks
    # for the number anywhere in the memo would miss a wrong headline line.
    write_text(root, "demo/acme-coverage-memo-run2.md",
               memo(ACME_WATERMARK, [(13, 87), (2, 13), (0, 0)], 2,
                    extra="\nRun 1 (cold corpus) ...... ~12 min review\n"
                          "Run 2 (gaps answered) .... ~2 min review\n"))
    write_text(root, "demo/acme-gap-register.md",
               "# Gap register (made-up fixture)\n\n"
               "| Domain | Questions | Reason |\n|---|---|---|\n"
               "| Example Domain A | CAIQ-056 to CAIQ-085 (30) | Made up |\n"
               "| Example Domain B | CAIQ-086 to CAIQ-124 (39) | Made up |\n")


def bench_row(qid):
    return {"QuestionID": qid, "Category": "Example", "Domain": "EX",
            "Question": f"Made-up benchmark question {qid}?"}


def build_acme_benchmark(root):
    write_csv(root, "benchmark/caiq-lite-benchmark.csv", BENCH_COLUMNS,
              [bench_row(q) for q in BENCH_IDS])
    completed = []
    for n, qid in enumerate(BENCH_IDS, start=1):
        row = bench_row(qid)
        if n <= 55:
            row["Vendor Response"] = f"Made-up answer {n}. (Example Policy v1)"
            row["Confidence"] = f"{GREEN} evidenced"
        else:
            row["Vendor Response"] = f"{NEEDS_INPUT}: no evidence in the corpus."
            row["Confidence"] = f"{RED} needs owner input"
        completed.append(row)
    write_csv(root, "benchmark/caiq-lite-benchmark-completed.csv",
              COMPLETED_COLUMNS, completed)
    write_text(root, "benchmark/caiq-lite-benchmark-memo.md",
               memo(ACME_WATERMARK, [(55, 44), (0, 0), (69, 56)], 276,
                    extra="\n69 gaps across 2 domains:\n"
                          "1. Example Domain A (30) made-up reasons\n"
                          "2. Example Domain B (39) made-up reasons\n"))
    write_text(root, "benchmark/caiq-lite-benchmark-onboarded-memo.md",
               memo(ACME_WATERMARK, [(118, 95), (4, 3), (2, 2)], 12,
                    extra="\nStill open:\n"
                          "  yellow: CAIQ-022/119 made-up reason\n"
                          "  yellow: CAIQ-084 made-up reason\n"
                          "  yellow: CAIQ-115 made-up reason\n"
                          "  red: CAIQ-056 made-up reason\n"
                          "  red: CAIQ-075 made-up reason\n\n"
                          "  Cold corpus ......... ~276 min review\n"
                          "  After interview ..... ~12 min review\n\n"
                          "The interview closed 63 of 69 gaps.\n"))
    write_text(root, "benchmark/acme-corpus-tier2-additions.md",
               "# Tier 2 additions (made-up fixture)\n\n"
               "Still open: CAIQ-022 / CAIQ-119, CAIQ-084, CAIQ-115, "
               "CAIQ-056, CAIQ-075.\n")


def build_relay_benchmark(root):
    completed = []
    for n, qid in enumerate(BENCH_IDS, start=1):
        row = bench_row(qid)
        if qid in RELAY_BENCH_RED:
            row["Vendor Response"] = f"{NEEDS_INPUT}: the owner deferred this."
            row["Confidence"] = f"{RED} needs owner input"
        elif qid in RELAY_BENCH_YELLOW:
            row["Vendor Response"] = (f"Made-up partial answer {n}. "
                                      f"{NEEDS_INPUT}: confirm the policy.")
            row["Confidence"] = f"{YELLOW} drafted, needs owner confirmation"
        else:
            row["Vendor Response"] = f"Made-up answer {n}. (Example Interview, Q1)"
            row["Confidence"] = f"{GREEN} evidenced"
        completed.append(row)
    write_csv(root, "benchmark/caiq-lite-benchmark-relay-completed.csv",
              COMPLETED_COLUMNS, completed)
    write_text(root, "benchmark/caiq-lite-benchmark-relay-memo.md",
               memo(RELAY_WATERMARK, [(116, 94), (5, 4), (3, 2)], 17,
                    extra="\nStill open:\n"
                          "  yellow: CAIQ-022/119 made-up reason\n"
                          "  yellow: CAIQ-084 made-up reason\n"
                          "  yellow: CAIQ-103 made-up reason\n"
                          "  yellow: CAIQ-115 made-up reason\n"
                          "  red: CAIQ-056 made-up reason\n"
                          "  red: CAIQ-075 made-up reason\n"
                          "  red: CAIQ-089 made-up reason\n"))
    write_text(root, "relay-tier2-additions.md",
               "# Relay tier 2 additions (made-up fixture)\n\n"
               "Still open: CAIQ-022 / CAIQ-119, CAIQ-084, CAIQ-103, "
               "CAIQ-115, CAIQ-056, CAIQ-075, CAIQ-089.\n")


def build_relay_demo(root):
    rows, verdict, library = [], [], []
    for n, qid in enumerate(DEMO_IDS, start=1):
        cite = f"(Onboarding Interview, Q{n})"
        if qid in LEGAL:
            text = f"{NEEDS_INPUT}: legal question, routed to the owner."
            notes, colour = f"{RED} routed to owner (legal)", "red"
            answer, source = text, "escalated, human-only (legal)"
        elif qid in RELAY_YELLOW:
            text = f"Made-up partial relay answer {n}."
            notes, colour = f"{YELLOW} confirm {cite}", "yellow"
            answer, source = f"{text} {cite}", "corpus"
        else:
            text = f"Made-up relay answer {n}."
            notes, colour = f"{GREEN} evidenced {cite}", "green"
            answer, source = f"{text} {cite}", "corpus"
        rows.append(demo_row(qid, text, notes))
        verdict.append({"question_id": qid, "verdict": "approved",
                        "final_text": text, "one_line_note": "Matches."})
        library.append({"question_id": qid, "answer": answer,
                        "category": "Demo (made-up fixture)",
                        "confidence": colour, "source": source,
                        "watermark": RELAY_WATERMARK})
    write_csv(root, "relay-demo-completed.csv", DEMO_COLUMNS, rows)
    write_json(root, "relay-auditor-verdict.json", verdict)
    write_json(root, "relay-answer-library.json", library)
    write_text(root, "relay-coverage-memo.md",
               memo(RELAY_WATERMARK, [(9, 60), (4, 27), (2, 13)], 12))
    for name in ("relay-onboarding-results.md", "relay-sample-corpus.md"):
        write_text(root, name, "Made-up fixture. Contoso Example Co, Denver.\n")
    for name in ("relay-corpus.json", "relay-corpus-index.json",
                 "relay-evidence.json", "relay-drafted-answers.json"):
        write_json(root, name, {"note": "Made-up fixture.", "cloud": "Azure"})


README = """# TrustDeck (made-up fixture README)

## Results

| Run | Questions | evidenced | confirm | routed to you | Your review time |
|---|---|---|---|---|---|
| [Demo, run 1](demo/acme-coverage-memo.md) (cold corpus) | 15 | 9 (60%) | 4 | 2 | ~12 min |
| [Demo, run 2](demo/acme-coverage-memo-run2.md) (gaps answered) | 15 | 13 (87%) | 2 | 0 | ~2 min |
| [Format gauntlet](demo/acme-format-gauntlet-memo.md) (custom format) | 12 | 4 (33%) | 7 | 1 | ~11 min |
| [CAIQ-Lite, cold](benchmark/caiq-lite-benchmark-memo.md) (cold) | 124 | 55 (44%) | 0 | 69 | ~276 min |
| [CAIQ-Lite, onboarded](benchmark/caiq-lite-benchmark-onboarded-memo.md) (interview) | 124 | 118 (95%) | 4 | 2 | ~12 min |
| [CAIQ-Lite, Relay onboarded](benchmark/caiq-lite-benchmark-relay-memo.md) (second corpus) | 124 | 116 (94%) | 5 | 3 | ~17 min |
| [Relay demo](relay-coverage-memo.md) (second example) | 15 | 9 (60%) | 4 | 2 | ~12 min |

## Status

A hobby project. It is not for sale.

## Other tables are ignored

| Path | Contents |
|---|---|
| [demo/](demo/) | Made-up fixture |
"""


def build_not_for_sale_and_brand(root):
    write_text(root, "README.md", README)
    write_text(root, "site/src/routes/index.tsx",
               "// Made-up fixture page. Not for sale.\n")
    write_json(root, "site/site.json", {"businessName": "TrustDeck"})


def build(root):
    """Write the whole made-up tree under `root` and return `root`."""
    build_acme_demo(root)
    build_format_gauntlet(root)
    build_acme_benchmark(root)
    build_relay_benchmark(root)
    build_relay_demo(root)
    build_not_for_sale_and_brand(root)
    return root
