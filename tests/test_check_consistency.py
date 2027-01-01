# -*- coding: utf-8 -*-
"""Tests for scripts/check_consistency.py.

The checker is the gate on every published number, so it gets its own proof.
For each rule there are two tests: the rule passes on a small made-up tree,
and the rule is reported when one thing in that tree is broken. A last group
runs the checker on the real repo.
"""
import csv
import io
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

import fixture_repo as fx

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "check_consistency.py"

RUN1 = "demo/acme-demo-completed.csv"
RUN2 = "demo/acme-demo-completed-run2.csv"
VERDICT = "demo/acme-auditor-verdict.json"
LIBRARY = "demo/acme-answer-library.json"
MEMO1 = "demo/acme-coverage-memo.md"
MEMO2 = "demo/acme-coverage-memo-run2.md"
REGISTER = "demo/acme-gap-register.md"
GAUNTLET_IN = "demo/acme-format-gauntlet.csv"
GAUNTLET_OUT = "demo/acme-format-gauntlet-completed.csv"
GAUNTLET_MEMO = "demo/acme-format-gauntlet-memo.md"
BENCH = "benchmark/caiq-lite-benchmark.csv"
COLD = "benchmark/caiq-lite-benchmark-completed.csv"
COLD_MEMO = "benchmark/caiq-lite-benchmark-memo.md"
ONBOARDED_MEMO = "benchmark/caiq-lite-benchmark-onboarded-memo.md"
ADDITIONS = "benchmark/acme-corpus-tier2-additions.md"
RELAY_BENCH = "benchmark/caiq-lite-benchmark-relay-completed.csv"
RELAY_BENCH_MEMO = "benchmark/caiq-lite-benchmark-relay-memo.md"
RELAY_ADDITIONS = "relay-tier2-additions.md"
RELAY = "relay-demo-completed.csv"
RELAY_VERDICT = "relay-auditor-verdict.json"
RELAY_LIBRARY = "relay-answer-library.json"
RELAY_MEMO = "relay-coverage-memo.md"

STALE_CHECKED = (
    "relay-onboarding-results.md", "relay-corpus.json",
    "relay-corpus-index.json", "relay-evidence.json",
    "relay-drafted-answers.json", "relay-sample-corpus.md",
    "relay-demo-completed.csv", "relay-coverage-memo.md",
    "relay-answer-library.json", "relay-tier2-additions.md",
    RELAY_BENCH, RELAY_BENCH_MEMO,
)
SURFACES = ("README.md", "site/src/routes/index.tsx")
RETIRED_SALES_FILES = ("pricing.json", "marketplace-listing.md")
NO_WATERMARK = (BENCH, COLD, ADDITIONS)
README_ROWS = (
    ("Demo, run 1", MEMO1),
    ("Demo, run 2", MEMO2),
    ("Format gauntlet", GAUNTLET_MEMO),
    ("CAIQ-Lite, cold", COLD_MEMO),
    ("CAIQ-Lite, onboarded", ONBOARDED_MEMO),
    ("CAIQ-Lite, Relay onboarded", RELAY_BENCH_MEMO),
    ("Relay demo", RELAY_MEMO),
)


# --- ways to break the made-up tree ----------------------------------------

def sub(relpath, old, new):
    """Replace the first `old` with `new` in a text file."""
    def mutate(root):
        path = root / relpath
        text = path.read_text(encoding="utf-8")
        assert old in text, f"fixture no longer contains {old!r}"
        path.write_text(text.replace(old, new, 1), encoding="utf-8")
    return mutate


def sub_in_line(relpath, marker, old, new):
    """Replace `old` with `new` on the one line that contains `marker`."""
    def mutate(root):
        path = root / relpath
        lines = path.read_text(encoding="utf-8").split("\n")
        hits = [i for i, line in enumerate(lines) if marker in line]
        assert len(hits) == 1 and old in lines[hits[0]]
        lines[hits[0]] = lines[hits[0]].replace(old, new, 1)
        path.write_text("\n".join(lines), encoding="utf-8")
    return mutate


def append(relpath, text):
    def mutate(root):
        path = root / relpath
        path.write_text(path.read_text(encoding="utf-8") + text,
                        encoding="utf-8")
    return mutate


def edit_json(relpath, change):
    """Load a JSON file, let `change(data)` edit it in place, write it back."""
    def mutate(root):
        data = json.loads((root / relpath).read_text(encoding="utf-8"))
        change(data)
        fx.write_json(root, relpath, data)
    return mutate


def edit_csv(relpath, change):
    """Load a CSV file, let `change(rows)` edit the rows, write it back."""
    def mutate(root):
        text = (root / relpath).read_text(encoding="utf-8")
        reader = csv.DictReader(io.StringIO(text))
        rows = list(reader)
        change(rows)
        fx.write_csv(root, relpath, reader.fieldnames, rows)
    return mutate


def set_entry(relpath, qid, key, value):
    def change(data):
        entry = next(e for e in data if e["question_id"] == qid)
        entry[key] = value
    return edit_json(relpath, change)


def set_cell(relpath, id_column, qid, column, value):
    def change(rows):
        row = next(r for r in rows if r[id_column] == qid)
        row[column] = value
    return edit_csv(relpath, change)


def drop_last_row(relpath):
    return edit_csv(relpath, lambda rows: rows.pop())


def drop_last_entry(relpath):
    return edit_json(relpath, lambda data: data.pop())


def both(*mutations):
    def mutate(root):
        for m in mutations:
            m(root)
    return mutate


def create(relpath, text):
    def mutate(root):
        fx.write_text(root, relpath, text)
    return mutate


# --- one way to break each rule ---------------------------------------------
# Each entry is (the label the checker prints, a change that must trip it).

BREAKS = [
    # demo run 1
    ("run1 CSV has 15 rows", drop_last_row(RUN1)),
    ("verdict has 15 entries", drop_last_entry(VERDICT)),
    ("verdict final_text == run1 Vendor Response for every question",
     set_entry(VERDICT, "Q1", "final_text", "A different made-up answer.")),
    ("run1 tags = 9/4/2",
     set_cell(RUN1, "Question ID", "Q1", "Reviewer Notes", f"{fx.YELLOW} partial")),
    ("run1 memo tallies match CSV tags", sub(MEMO1, "9 (60%)", "8 (60%)")),
    ("run1 memo counts sum to 15", sub(MEMO1, "9 (60%)", "8 (60%)")),
    ("run1 memo percentages sum to 100", sub(MEMO1, "4 (27%)", "4 (28%)")),
    ("run1 memo percentages match its counts",
     both(sub(MEMO1, "9 (60%)", "9 (50%)"), sub(MEMO1, "4 (27%)", "4 (37%)"))),
    ("run1 memo review time = 12 min", sub(MEMO1, "~12 min", "~10 min")),
    # demo run 2
    ("run2 tags = 13/2/0",
     set_cell(RUN2, "Question ID", "Q1", "Reviewer Notes", f"{fx.YELLOW} partial")),
    ("run2 memo tallies match CSV tags", sub(MEMO2, "13 (87%)", "12 (87%)")),
    ("run2 memo counts sum to 15", sub(MEMO2, "13 (87%)", "12 (87%)")),
    ("run2 memo percentages sum to 100", sub(MEMO2, "2 (13%)", "2 (14%)")),
    ("run2 memo percentages match its counts",
     both(sub(MEMO2, "13 (87%)", "13 (80%)"), sub(MEMO2, "2 (13%)", "2 (20%)"))),
    ("run2 memo review time = 2 min",
     sub(MEMO2, "Your review time: ~2 min", "Your review time: ~9 min")),
    # format gauntlet
    ("gauntlet input has 12 questions", drop_last_row(GAUNTLET_IN)),
    ("gauntlet output has 12 rows", drop_last_row(GAUNTLET_OUT)),
    ("gauntlet output preserves the input's IDs and order",
     set_cell(GAUNTLET_OUT, "#", "1.1", "#", "9.9")),
    ("gauntlet input ships unanswered",
     set_cell(GAUNTLET_IN, "#", "1.1", "Details & Evidence", "Made-up early answer.")),
    ("gauntlet uses a non-CAIQ column schema",
     sub(GAUNTLET_IN, "Requirement / Question", "Question")),
    ("gauntlet tags = 4/7/1",
     set_cell(GAUNTLET_OUT, "#", "1.1", "Reviewer Notes", f"{fx.YELLOW} partial")),
    ("every evidenced gauntlet answer carries a citation",
     set_cell(GAUNTLET_OUT, "#", "1.1", "Details & Evidence", "Made-up answer with no source.")),
    ("every gauntlet confirm names its missing fact in the answer text",
     set_cell(GAUNTLET_OUT, "#", "2.1a", "Details & Evidence", "Probably yes. (Example Policy v1)")),
    ("the liability/indemnification row is routed, not answered",
     set_cell(GAUNTLET_OUT, "#", "5.1", "Details & Evidence", "Yes, unlimited.")),
    ("no gauntlet answer claims CMK support",
     set_cell(GAUNTLET_OUT, "#", "1.1", "Details & Evidence", "CMK is supported. (Example Policy v1)")),
    ("gauntlet memo headline matches CSV tags",
     sub(GAUNTLET_MEMO, "4 evidenced", "5 evidenced")),
    ("gauntlet memo tallies match CSV tags", sub(GAUNTLET_MEMO, "4 (33%)", "5 (33%)")),
    ("gauntlet memo percentages match its counts",
     sub(GAUNTLET_MEMO, "7 (58%)", "7 (59%)")),
    ("gauntlet memo review time = 11 min", sub(GAUNTLET_MEMO, "~11 min", "~10 min")),
    ("gauntlet memo states the coverage drop against the standard demo",
     sub(GAUNTLET_MEMO, "4 of 12", "5 of 12")),
    ("gauntlet memo carries the demo watermark",
     sub(GAUNTLET_MEMO, fx.ACME_WATERMARK, "Sample data")),
    # answer library
    ("library has 15 entries", drop_last_entry(LIBRARY)),
    *[(f"library {qid} (corpus) matches approved verdict text",
       set_entry(LIBRARY, qid, "answer", "A different made-up answer."))
      for qid in ("Q1", "Q2", "Q4", "Q5", "Q6", "Q8", "Q11", "Q12", "Q13")],
    ("6 owner-confirmed entries (run-1 gaps answered once)",
     set_entry(LIBRARY, "Q3", "source", "corpus")),
    ("no owner-confirmed entry still says NEEDS OWNER INPUT",
     set_entry(LIBRARY, "Q3", "answer", "NEEDS OWNER INPUT: still open.")),
    ("legal entries are yellow, others green",
     set_entry(LIBRARY, "Q14", "confidence", "green")),
    # benchmark, cold run
    ("benchmark has 124 questions", drop_last_row(BENCH)),
    ("completed benchmark has 124 rows", drop_last_row(COLD)),
    ("completed benchmark answers the same question IDs as the benchmark",
     set_cell(COLD, "QuestionID", "CAIQ-002", "QuestionID", "CAIQ-001")),
    ("completed = 55 strong + 69 gaps",
     set_cell(COLD, "QuestionID", "CAIQ-001", "Confidence", f"{fx.RED} needs owner input")),
    ("every strong answer carries a citation",
     set_cell(COLD, "QuestionID", "CAIQ-001", "Vendor Response", "Made-up answer with no source.")),
    ("every gap row says NEEDS OWNER INPUT",
     set_cell(COLD, "QuestionID", "CAIQ-124", "Vendor Response", "Probably yes.")),
    ("cold memo says 55 strong / 69 gaps", sub(COLD_MEMO, "55 (44%)", "56 (44%)")),
    ("cold memo tallies match CSV tags", sub(COLD_MEMO, "69 (56%)", "68 (56%)")),
    ("cold memo counts sum to 124", sub(COLD_MEMO, "69 (56%)", "68 (56%)")),
    ("cold memo percentages sum to 100", sub(COLD_MEMO, "55 (44%)", "55 (45%)")),
    ("cold memo percentages match its counts",
     both(sub(COLD_MEMO, "55 (44%)", "55 (50%)"), sub(COLD_MEMO, "69 (56%)", "69 (50%)"))),
    ("cold memo review time = 276 min", sub(COLD_MEMO, "~276 min", "~200 min")),
    ("cold memo domain breakdown sums to 69", sub(COLD_MEMO, "(39)", "(38)")),
    ("gap register domain table sums to 69", sub(REGISTER, "(39) |", "(38) |")),
    # benchmark, onboarded run
    ("onboarded memo counts sum to 124", sub(ONBOARDED_MEMO, "118 (95%)", "117 (95%)")),
    ("onboarded memo percentages sum to 100", sub(ONBOARDED_MEMO, "4 (3%)", "4 (4%)")),
    ("onboarded memo percentages match its counts",
     both(sub(ONBOARDED_MEMO, "118 (95%)", "118 (94%)"), sub(ONBOARDED_MEMO, "4 (3%)", "4 (4%)"))),
    ("onboarded gaps closed + open = 69 cold gaps",
     sub(ONBOARDED_MEMO, "closed 63 of 69", "closed 60 of 69")),
    ("onboarded review time = 12 min",
     sub(ONBOARDED_MEMO, "Your review time: ~12 min", "Your review time: ~15 min")),
    ("onboarded memo lists one question ID per open item",
     sub(ONBOARDED_MEMO, "  red: CAIQ-075 made-up reason\n", "")),
    *[(f"onboarded open item {qid} is documented in tier2 additions",
       sub(ADDITIONS, qid, "CAIQ-xxx"))
      for qid in ("CAIQ-022", "CAIQ-119", "CAIQ-084", "CAIQ-115", "CAIQ-056", "CAIQ-075")],
    # benchmark, relay onboarded run
    ("relay benchmark has 124 rows", drop_last_row(RELAY_BENCH)),
    ("relay benchmark answers the same question IDs as the benchmark",
     set_cell(RELAY_BENCH, "QuestionID", "CAIQ-002", "QuestionID", "CAIQ-001")),
    ("relay benchmark tags = 116/5/3",
     set_cell(RELAY_BENCH, "QuestionID", "CAIQ-001", "Confidence", f"{fx.YELLOW} drafted")),
    ("relay benchmark: every evidenced answer carries a citation",
     set_cell(RELAY_BENCH, "QuestionID", "CAIQ-001", "Vendor Response", "Made-up answer with no source.")),
    ("relay benchmark: every routed row says NEEDS OWNER INPUT",
     set_cell(RELAY_BENCH, "QuestionID", "CAIQ-056", "Vendor Response", "Probably yes.")),
    ("relay benchmark memo tallies match CSV tags", sub(RELAY_BENCH_MEMO, "116 (94%)", "115 (94%)")),
    ("relay benchmark memo counts sum to 124", sub(RELAY_BENCH_MEMO, "116 (94%)", "115 (94%)")),
    ("relay benchmark memo percentages sum to 100", sub(RELAY_BENCH_MEMO, "5 (4%)", "5 (5%)")),
    ("relay benchmark memo percentages match its counts",
     both(sub(RELAY_BENCH_MEMO, "116 (94%)", "116 (93%)"), sub(RELAY_BENCH_MEMO, "5 (4%)", "5 (5%)"))),
    ("relay benchmark memo review time = 17 min", sub(RELAY_BENCH_MEMO, "~17 min", "~12 min")),
    ("relay benchmark memo lists exactly the open questions in the CSV",
     sub(RELAY_BENCH_MEMO, "CAIQ-089", "CAIQ-090")),
    *[(f"relay benchmark open item {qid} is documented in relay tier2 additions",
       sub(RELAY_ADDITIONS, qid, "CAIQ-xxx"))
      for qid in ("CAIQ-022", "CAIQ-119", "CAIQ-084", "CAIQ-103", "CAIQ-115",
                  "CAIQ-056", "CAIQ-075", "CAIQ-089")],
    # relay demo
    ("relay CSV has 15 rows", drop_last_row(RELAY)),
    ("relay verdict final_text == CSV Vendor Response for every question",
     set_entry(RELAY_VERDICT, "Q1", "final_text", "A different made-up answer.")),
    ("relay memo tallies match CSV tags", sub(RELAY_MEMO, "9 (60%)", "8 (60%)")),
    ("relay memo counts sum to 15", sub(RELAY_MEMO, "9 (60%)", "8 (60%)")),
    ("relay memo percentages sum to 100", sub(RELAY_MEMO, "4 (27%)", "4 (28%)")),
    ("relay memo percentages match its counts",
     both(sub(RELAY_MEMO, "9 (60%)", "9 (50%)"), sub(RELAY_MEMO, "4 (27%)", "4 (37%)"))),
    ("relay memo review time = 12 min", sub(RELAY_MEMO, "~12 min", "~10 min")),
    ("every evidenced relay row cites the interview",
     set_cell(RELAY, "Question ID", "Q1", "Reviewer Notes", f"{fx.GREEN} evidenced")),
    ("relay library has 15 entries", drop_last_entry(RELAY_LIBRARY)),
    ("relay library confidence matches CSV reviewer tag for every question",
     set_entry(RELAY_LIBRARY, "Q3", "confidence", "green")),
    ("relay library answer starts with auditor verdict final_text",
     set_entry(RELAY_LIBRARY, "Q1", "answer", "A different made-up answer.")),
    ("relay library Q14/Q15 answers equal verdict text exactly (no citation)",
     set_entry(RELAY_LIBRARY, "Q14", "answer",
               "NEEDS OWNER INPUT: legal question, routed to the owner. (Made-up source)")),
    ("relay library Q14/Q15 are red and sourced to legal escalation",
     set_entry(RELAY_LIBRARY, "Q14", "source", "corpus")),
    ("every relay library entry carries the demo watermark",
     set_entry(RELAY_LIBRARY, "Q2", "watermark", "")),
    *[(f"{f} carries no stale simulated facts", append(f, "\nHosted on GCP.\n"))
      for f in STALE_CHECKED],
    # not for sale, and brand
    *[(f"{f} is gone, the project is not for sale", create(f, "Made-up file.\n"))
      for f in RETIRED_SALES_FILES],
    ("README.md says the project is not for sale",
     sub("README.md", "not for sale", "a made-up status")),
    *[(f"{f} has no price or buy link", append(f, "\nBuy now for $29.\n"))
      for f in SURFACES],
    *[(f"{f} carries no 'TrustDesk' brand misspelling", append(f, "\nTrustDesk\n"))
      for f in SURFACES],
    ("site.json businessName is TrustDeck",
     edit_json("site/site.json", lambda d: d.update(businessName="TrustDesk"))),
    # demo watermark integrity
    *[(f"acme library entry {qid} has Demo category",
       set_entry(LIBRARY, qid, "category", "Sample"))
      for qid in fx.DEMO_IDS],
    *[(f"relay library entry {qid} has demo watermark",
       set_entry(RELAY_LIBRARY, qid, "watermark", "sample"))
      for qid in fx.DEMO_IDS],
    *[(f"{f} declares sample data source", sub(f, "Acme sample", "Example"))
      for f in (COLD_MEMO, ONBOARDED_MEMO)],
    *[(f"{f} \u2014 no demo watermark in live output artifact",
       append(f, f"\n{fx.ACME_WATERMARK}\n"))
      for f in NO_WATERMARK],
    # README results table
    ("README has a results table", sub("README.md", "## Results", "## Numbers")),
    ("README results rows are in the expected format",
     sub("README.md", "| 15 | 9 (60%) | 4 | 2 | ~12 min |", "| 15 | nine | 4 | 2 | ~12 min |")),
    *[(f'README row "{name}" matches {memo}',
       sub_in_line("README.md", f"[{name}](", " min |", "9 min |"))
      for name, memo in README_ROWS],
]

BREAK_IDS = [label for label, _ in BREAKS]


def rule_family(label):
    """Fold per-question labels into one family, e.g. Q7 and Q9 become Q#."""
    label = re.sub(r"\bQ\d+\b", "Q#", label)
    return re.sub(r"CAIQ-\d+", "CAIQ-#", label)


# --- the made-up tree: every rule passes, then every rule can fail ----------

def test_made_up_tree_passes_every_rule(baseline):
    assert baseline.failures == []
    assert len(baseline.passed) > 100


@pytest.mark.parametrize("label", BREAK_IDS, ids=BREAK_IDS)
def test_rule_passes_on_consistent_tree(baseline, label):
    assert label in baseline.passed


@pytest.mark.parametrize("label, mutate", BREAKS, ids=BREAK_IDS)
def test_rule_reports_the_break(repo, run, label, mutate):
    mutate(repo)
    assert label in run(repo).failures


def test_every_rule_has_a_break_test(baseline):
    """No rule may be added to the checker without a test that trips it."""
    covered = {rule_family(label) for label in BREAK_IDS}
    reported = {rule_family(label) for label in baseline.passed}
    assert reported - covered == set()


# --- behaviour worth pinning one case at a time -----------------------------

def test_wrong_percentages_that_still_sum_to_100_are_caught(repo, run):
    both(sub(MEMO1, "9 (60%)", "9 (50%)"), sub(MEMO1, "4 (27%)", "4 (37%)"))(repo)
    failures = run(repo).failures
    assert "run1 memo percentages sum to 100" not in failures
    assert "run1 memo percentages match its counts" in failures


def test_review_time_is_read_from_the_headline_line(repo, run, checker):
    """The right number elsewhere in the memo must not hide a wrong headline."""
    sub(MEMO2, "Your review time: ~2 min", "Your review time: ~9 min")(repo)
    memo = (repo / MEMO2).read_text(encoding="utf-8")
    assert "~2 min" in memo
    assert checker.stated_review_minutes(memo) == 9
    assert "run2 memo review time = 2 min" in run(repo).failures


def test_brackets_alone_are_not_a_citation(repo, run):
    set_cell(COLD, "QuestionID", "CAIQ-001", "Vendor Response",
             "EDR (endpoint detection) is deployed on every laptop.")(repo)
    assert "every strong answer carries a citation" in run(repo).failures


def test_library_entry_with_wrong_source_is_reported(repo, run):
    set_entry(LIBRARY, "Q1", "source", "owner-confirmed")(repo)
    assert "library Q1 (corpus) matches approved verdict text" in run(repo).failures


def test_question_missing_from_verdict_is_a_reported_failure(repo, run):
    """A missing question is a finding, not a crash."""
    edit_json(VERDICT, lambda data: data.pop(0))(repo)
    failures = run(repo).failures
    assert "verdict has 15 entries" in failures
    assert "verdict final_text == run1 Vendor Response for every question" in failures


def test_missing_file_fails_its_section_and_the_rest_still_run(repo, run):
    (repo / MEMO1).unlink()
    report = run(repo)
    assert "demo run 1: every check could run" in report.failures
    assert "run1 tags = 9/4/2" in report.passed
    assert "run2 tags = 13/2/0" in report.passed
    assert "site.json businessName is TrustDeck" in report.passed


def test_memo_without_tallies_fails_cleanly(repo, run):
    (repo / COLD_MEMO).write_text("Acme sample. No numbers here.\n", encoding="utf-8")
    failures = run(repo).failures
    assert "cold memo says 55 strong / 69 gaps" in failures
    assert "benchmark (cold): every check could run" not in failures


def test_readme_row_linking_to_a_missing_memo_is_reported(repo, run):
    sub("README.md", "(relay-coverage-memo.md)", "(no-such-memo.md)")(repo)
    assert 'README row "Relay demo" matches no-such-memo.md' in run(repo).failures


# --- the small helpers --------------------------------------------------------

def test_memo_tallies_reads_count_and_percent_pairs(checker):
    text = "evidenced .... 9 (60%)\nconfirm .... 4 (27%)\nnote (3) and 12%\n"
    assert checker.memo_tallies(text) == [(9, 60), (4, 27)]


def test_stated_review_minutes(checker):
    assert checker.stated_review_minutes("Your review time: ~276 min   (x)") == 276
    assert checker.stated_review_minutes("Run 2 .... ~2 min review") is None


def test_review_minutes_is_one_per_yellow_and_four_per_red(checker):
    assert checker.review_minutes(4, 2) == 12
    assert checker.review_minutes(0, 69) == 276


@pytest.mark.parametrize("count, total, expected", [
    (9, 15, 60), (4, 15, 27), (2, 15, 13), (55, 124, 44), (69, 124, 56),
    (116, 124, 94), (1, 8, 13), (0, 15, 0), (5, 0, 0),
])
def test_rounded_pct_rounds_half_up(checker, count, total, expected):
    assert checker.rounded_pct(count, total) == expected


def test_tag_counts_reads_the_leading_marker(checker):
    rows = [{"Tag": f"{fx.GREEN} evidenced"}, {"Tag": f"{fx.GREEN} evidenced"},
            {"Tag": f"{fx.YELLOW} partial"}, {"Tag": f"{fx.RED} routed"},
            {"Tag": "untagged"}]
    assert checker.tag_counts(rows, "Tag") == (2, 1, 1)


def test_question_ids_expands_the_slash_shorthand(checker):
    text = "CAIQ-022/119 SLAs, CAIQ-084 rotation, CAIQ-Lite, CAIQ-084 again"
    assert checker.question_ids(text) == ["CAIQ-022", "CAIQ-119", "CAIQ-084"]


@pytest.mark.parametrize("answer, expected", [
    ("Yes. (Example Policy v1, section 2)", True),
    ("Yes, per policy (Example Policy v1).", True),
    ("EDR (endpoint detection) is deployed.", False),
    ("Yes.", False),
])
def test_has_closing_citation(checker, answer, expected):
    assert checker.has_closing_citation(answer) is expected


def test_readme_result_rows_parses_only_the_results_section(checker):
    rows, malformed = checker.readme_result_rows(fx.README)
    assert malformed == []
    assert len(rows) == len(README_ROWS)
    assert rows[0] == {"name": "Demo, run 1", "memo": MEMO1, "questions": 15,
                       "green": 9, "pct": 60, "yellow": 4, "red": 2, "minutes": 12}


def test_readme_result_rows_without_a_results_section(checker):
    assert checker.readme_result_rows("# Title\n\nNo table.\n") == (None, [])


# --- the command line ---------------------------------------------------------

def test_main_returns_1_and_prints_the_failure(repo, checker, capsys):
    sub(MEMO1, "9 (60%)", "8 (60%)")(repo)
    assert checker.main(root=repo) == 1
    out = capsys.readouterr().out
    assert "FAIL  run1 memo tallies match CSV tags" in out
    assert "consistency check(s) FAILED" in out


def test_main_returns_0_on_the_consistent_tree(repo, checker, capsys):
    assert checker.main(root=repo) == 0
    assert capsys.readouterr().out.rstrip().endswith("All consistency checks passed.")


# --- the real repo -----------------------------------------------------------

def test_real_repo_passes_every_rule(run):
    assert run(REPO_ROOT).failures == []


def test_every_rule_that_runs_on_the_real_repo_has_a_break_test(run):
    covered = {rule_family(label) for label in BREAK_IDS}
    reported = {rule_family(label) for label in run(REPO_ROOT).passed}
    assert reported - covered == set()


def test_command_line_passes_on_the_real_repo():
    result = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT)],
                            capture_output=True, text=True, encoding="utf-8")
    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.rstrip().endswith("All consistency checks passed.")
