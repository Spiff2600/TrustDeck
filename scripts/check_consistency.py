# -*- coding: utf-8 -*-
"""Cross-artifact consistency checks for the TrustDeck demo & benchmark data.

Every number in a memo, register, or library must reconcile with the artifact
it is derived from. This is the repo's test suite — a product that promises
"never overclaims" ships collateral whose numbers sum.

Run: python scripts/check_consistency.py

How it is built: each section below is one function that reads the files it
needs and reports its checks. A section that cannot run (a missing file, a
missing key) is reported as a failed check and the other sections still run.
The checker has its own tests in tests/test_check_consistency.py.

What it does not do: it does not re-run the pipeline, and it does not judge
whether an answer is true. It checks that the published files agree with each
other.
"""
import csv
import io
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

GREEN = "\U0001F7E2"
YELLOW = "\U0001F7E1"
RED = "\U0001F534"
TAG_COLOR = {GREEN: "green", YELLOW: "yellow", RED: "red"}

# The published numbers. Changing a run means changing these on purpose.
DEMO_QUESTIONS = 15
RUN1_TAGS = (9, 4, 2)
RUN2_TAGS = (13, 2, 0)
OWNER_CONFIRMED = 6
BENCH_QUESTIONS = 124
COLD_STRONG = 55
COLD_GAPS = 69
RELAY_BENCH_TAGS = (116, 5, 3)

# Review-time estimate printed in every memo: 1 min per yellow, 4 min per red.
MINUTES_PER_YELLOW = 1
MINUTES_PER_RED = 4

# The format gauntlet: a custom procurement sheet answered from the Acme
# corpus. Twelve questions do not split into whole percents that sum to 100,
# so its memo is checked for matching counts and percents, not for the sum.
GAUNTLET_QUESTIONS = 12
GAUNTLET_TAGS = (4, 7, 1)
GAUNTLET_LEGAL_ROW = "5.1"
GAUNTLET_OPEN_PHRASES = ("NEEDS OWNER INPUT", "routed to the owner",
                         "owner decision")

LEGAL_QUESTIONS = ("Q14", "Q15")
NEEDS_INPUT = "NEEDS OWNER INPUT"

# The Relay corpus was corrected mid-run from a simulated draft (GCP/Austin)
# to owner-confirmed facts (Azure/Denver). No artifact may regress.
# relay-auditor-verdict.json is exempt: its audit notes legitimately name
# the rejected simulated values ("Kestrel Security, not CyberGuard").
STALE = ("Austin", "London", "GCP", "86 employees", "Google Cloud",
         "CyberGuard", "Checkr (USA)", "Istio")
STALE_CHECKED_FILES = (
    "relay-onboarding-results.md", "relay-corpus.json",
    "relay-corpus-index.json", "relay-evidence.json",
    "relay-drafted-answers.json", "relay-sample-corpus.md",
    "relay-demo-completed.csv", "relay-coverage-memo.md",
    "relay-answer-library.json", "relay-tier2-additions.md",
    "benchmark/caiq-lite-benchmark-relay-completed.csv",
    "benchmark/caiq-lite-benchmark-relay-memo.md",
)

SURFACES = ("README.md", "site/src/routes/index.tsx")

# TrustDeck is a hobby project and is not for sale. These files and phrases
# belonged to the old price ladder and must not come back.
RETIRED_SALES_FILES = ("pricing.json", "marketplace-listing.md")
SALES_PHRASES = ("$29", "$58", "$79", "buy now", "launch pricing",
                 "cto.new/business/marketplace")

RELAY_WATERMARK = "DEMO — Relay sample data"
DEMO_WATERMARKS = ("DEMO — Acme sample data", RELAY_WATERMARK)
BENCHMARK_MEMOS = {
    "benchmark/caiq-lite-benchmark-memo.md": "Acme sample",
    "benchmark/caiq-lite-benchmark-onboarded-memo.md": "Acme sample",
}
LIVE_OUTPUT_ARTIFACTS = (
    "benchmark/caiq-lite-benchmark.csv",
    "benchmark/caiq-lite-benchmark-completed.csv",
    "benchmark/acme-corpus-tier2-additions.md",
)

README_ROW = re.compile(
    r"^\|\s*\[(?P<name>[^\]]+)\]\((?P<memo>[^)]+)\)[^|]*"
    r"\|\s*(?P<questions>\d+)\s*"
    r"\|\s*(?P<green>\d+) \((?P<pct>\d+)%\)\s*"
    r"\|\s*(?P<yellow>\d+)\s*"
    r"\|\s*(?P<red>\d+)\s*"
    r"\|\s*~(?P<minutes>\d+) min\s*\|\s*$")


class Report:
    """Prints one line per check and remembers which passed and which failed."""

    def __init__(self, out=None):
        self.out = out if out is not None else sys.stdout
        self.passed = []
        self.failures = []

    def section(self, title):
        print(f"== {title} ==", file=self.out)

    def check(self, label, cond, detail=""):
        if cond:
            print(f"  ok  {label}", file=self.out)
            self.passed.append(label)
        else:
            print(f"FAIL  {label}  {detail}", file=self.out)
            self.failures.append(label)


class Repo:
    """Reads files under one root folder."""

    def __init__(self, root):
        self.root = Path(root)

    def read(self, relpath):
        return (self.root / relpath).read_text(encoding="utf-8")

    def read_csv(self, relpath):
        with io.StringIO(self.read(relpath).lstrip("\ufeff")) as f:
            return list(csv.DictReader(f))

    def read_json(self, relpath):
        return json.loads(self.read(relpath))


# --- small helpers ------------------------------------------------------------

def memo_tallies(text):
    """Extract (count, pct) pairs from 'N (P%)' occurrences in a memo."""
    return [(int(a), int(b)) for a, b in re.findall(r"(\d+) \((\d+)%\)", text)]


def stated_review_minutes(text):
    """The number on the memo's 'Your review time' line, or None.

    Only that line counts. Some memos repeat review times in a comparison
    lower down, and a number found there must not stand in for the headline.
    """
    m = re.search(r"Your review time:\s*~(\d+) min", text)
    return int(m.group(1)) if m else None


def review_minutes(yellows, reds):
    return yellows * MINUTES_PER_YELLOW + reds * MINUTES_PER_RED


def rounded_pct(count, total):
    """Share of total as a whole percent, halves rounded up."""
    if total <= 0:
        return 0
    return (200 * count + total) // (2 * total)


def tag_counts(rows, column):
    """(green, yellow, red) counts, read from the marker that starts the cell."""
    return tuple(sum(1 for r in rows if r[column].startswith(tag))
                 for tag in (GREEN, YELLOW, RED))


def slashed(numbers):
    return "/".join(str(n) for n in numbers)


def question_ids(text):
    """CAIQ question IDs in order of first mention.

    The memos write two related questions as 'CAIQ-022/119'. Both count.
    """
    ids = []
    for first, rest in re.findall(r"CAIQ-(\d+)((?:/\d+)*)", text):
        for number in [first] + [n for n in rest.split("/") if n]:
            qid = f"CAIQ-{number}"
            if qid not in ids:
                ids.append(qid)
    return ids


def has_closing_citation(answer):
    """True when the answer ends with a source in brackets.

    This checks the shape of the answer only. It does not prove that the
    source exists or that it supports the claim.
    """
    return re.search(r"\([^)]+\)\.?\s*$", answer) is not None


def text_mismatches(rows, verdict):
    """Question IDs whose CSV answer is not the auditor's final text."""
    final = {v["question_id"]: v["final_text"] for v in verdict}
    return [r["Question ID"] for r in rows
            if final.get(r["Question ID"]) != r["Vendor Response"]]


def readme_result_rows(readme):
    """Rows of the table under '## Results' in the README.

    Returns (rows, malformed lines). Returns (None, []) when the README has
    no such section.
    """
    section = re.search(r"^## Results[ \t]*$(.*?)(?=^## |\Z)", readme,
                        re.M | re.S)
    if not section:
        return None, []
    table = [line for line in section.group(1).splitlines()
             if line.startswith("|")]
    rows, malformed = [], []
    for line in table[1:]:                      # table[0] is the header
        if re.fullmatch(r"[|\-: ]+", line):     # the |---|---| separator
            continue
        m = README_ROW.match(line)
        if not m:
            malformed.append(line)
            continue
        row = {"name": m["name"], "memo": m["memo"]}
        for key in ("questions", "green", "pct", "yellow", "red", "minutes"):
            row[key] = int(m[key])
        rows.append(row)
    return rows, malformed


def check_memo(rep, name, memo, tags, total):
    """The checks every coverage memo with a completed CSV must pass."""
    tallies = memo_tallies(memo)[:3]
    counts = tuple(c for c, _ in tallies)
    pcts = [p for _, p in tallies]
    complete = len(tallies) == 3
    rep.check(f"{name} memo tallies match CSV tags", counts == tuple(tags),
              f"memo says {tallies}, CSV {slashed(tags)}")
    rep.check(f"{name} memo counts sum to {total}",
              complete and sum(counts) == total, f"memo says {tallies}")
    rep.check(f"{name} memo percentages sum to 100",
              complete and sum(pcts) == 100, f"memo says {tallies}")
    rep.check(f"{name} memo percentages match its counts",
              complete and pcts == [rounded_pct(c, total) for c in counts],
              f"memo says {tallies}")
    minutes = review_minutes(tags[1], tags[2])
    stated = stated_review_minutes(memo)
    rep.check(f"{name} memo review time = {minutes} min", stated == minutes,
              f"memo says {stated}")


# --- one function per section -------------------------------------------------

def check_demo_run1(repo, rep):
    run1 = repo.read_csv("demo/acme-demo-completed.csv")
    verdict = repo.read_json("demo/acme-auditor-verdict.json")

    rep.check(f"run1 CSV has {DEMO_QUESTIONS} rows",
              len(run1) == DEMO_QUESTIONS, f"got {len(run1)}")
    rep.check(f"verdict has {DEMO_QUESTIONS} entries",
              len(verdict) == DEMO_QUESTIONS, f"got {len(verdict)}")

    mismatched = text_mismatches(run1, verdict)
    rep.check("verdict final_text == run1 Vendor Response for every question",
              not mismatched, f"mismatch: {mismatched}")

    tags = tag_counts(run1, "Reviewer Notes")
    rep.check(f"run1 tags = {slashed(RUN1_TAGS)}", tags == RUN1_TAGS,
              f"got {slashed(tags)}")
    check_memo(rep, "run1", repo.read("demo/acme-coverage-memo.md"), tags,
               DEMO_QUESTIONS)


def check_demo_run2(repo, rep):
    run2 = repo.read_csv("demo/acme-demo-completed-run2.csv")
    tags = tag_counts(run2, "Reviewer Notes")
    rep.check(f"run2 tags = {slashed(RUN2_TAGS)}", tags == RUN2_TAGS,
              f"got {slashed(tags)}")
    check_memo(rep, "run2", repo.read("demo/acme-coverage-memo-run2.md"), tags,
               DEMO_QUESTIONS)


def check_format_gauntlet(repo, rep):
    """A custom, non-CAIQ questionnaire answered from the same Acme corpus."""
    asked = repo.read_csv("demo/acme-format-gauntlet.csv")
    done = repo.read_csv("demo/acme-format-gauntlet-completed.csv")
    memo = repo.read("demo/acme-format-gauntlet-memo.md")

    rep.check(f"gauntlet input has {GAUNTLET_QUESTIONS} questions",
              len(asked) == GAUNTLET_QUESTIONS, f"got {len(asked)}")
    rep.check(f"gauntlet output has {GAUNTLET_QUESTIONS} rows",
              len(done) == GAUNTLET_QUESTIONS, f"got {len(done)}")
    rep.check("gauntlet output preserves the input's IDs and order",
              [r["#"] for r in asked] == [r["#"] for r in done])
    rep.check("gauntlet input ships unanswered",
              all(not r["Details & Evidence"].strip() for r in asked))
    columns = list(asked[0].keys()) if asked else []
    rep.check("gauntlet uses a non-CAIQ column schema",
              "Requirement / Question" in columns
              and "Question ID" not in columns, f"columns: {columns}")

    tags = tag_counts(done, "Reviewer Notes")
    rep.check(f"gauntlet tags = {slashed(GAUNTLET_TAGS)}",
              tags == GAUNTLET_TAGS, f"got {slashed(tags)}")
    uncited = [r["#"] for r in done
               if r["Reviewer Notes"].startswith(GREEN)
               and not re.search(r"\([^)]+\)", r["Details & Evidence"])]
    rep.check("every evidenced gauntlet answer carries a citation",
              not uncited, f"no citation: {uncited}")
    unnamed = [r["#"] for r in done
               if r["Reviewer Notes"].startswith(YELLOW)
               and not any(p in r["Details & Evidence"]
                           for p in GAUNTLET_OPEN_PHRASES)]
    rep.check("every gauntlet confirm names its missing fact in the answer text",
              not unnamed, f"missing: {unnamed}")
    legal = [r for r in done if r["#"] == GAUNTLET_LEGAL_ROW]
    rep.check("the liability/indemnification row is routed, not answered",
              len(legal) == 1
              and legal[0]["Reviewer Notes"].startswith(RED)
              and "Not answered by TrustDeck" in legal[0]["Details & Evidence"])
    claims = [r["#"] for r in done
              if "CMK" in r["Details & Evidence"]
              and NEEDS_INPUT not in r["Details & Evidence"]]
    rep.check("no gauntlet answer claims CMK support", not claims,
              f"claims: {claims}")

    headline = f"{tags[0]} evidenced · {tags[1]} confirm · {tags[2]} routed"
    rep.check("gauntlet memo headline matches CSV tags", headline in memo,
              f"expected {headline!r}")
    tallies = memo_tallies(memo)[:3]
    rep.check("gauntlet memo tallies match CSV tags",
              tuple(c for c, _ in tallies) == tags,
              f"memo says {tallies}, CSV {slashed(tags)}")
    rep.check("gauntlet memo percentages match its counts",
              len(tallies) == 3
              and [p for _, p in tallies]
              == [rounded_pct(c, GAUNTLET_QUESTIONS) for c, _ in tallies],
              f"memo says {tallies}")
    minutes = review_minutes(GAUNTLET_TAGS[1], GAUNTLET_TAGS[2])
    stated = stated_review_minutes(memo)
    rep.check(f"gauntlet memo review time = {minutes} min", stated == minutes,
              f"memo says {stated}")
    rep.check("gauntlet memo states the coverage drop against the standard demo",
              f"{GAUNTLET_TAGS[0]} of {GAUNTLET_QUESTIONS}" in memo
              and f"{RUN1_TAGS[0]} of {DEMO_QUESTIONS}" in memo)
    rep.check("gauntlet memo carries the demo watermark",
              DEMO_WATERMARKS[0] in memo)


def check_answer_library(repo, rep):
    verdict = repo.read_json("demo/acme-auditor-verdict.json")
    library = repo.read_json("demo/acme-answer-library.json")

    rep.check(f"library has {DEMO_QUESTIONS} entries",
              len(library) == DEMO_QUESTIONS, f"got {len(library)}")
    lmap = {e["question_id"]: e for e in library}
    for v in verdict:
        qid = v["question_id"]
        if v["verdict"] == "approved" and NEEDS_INPUT not in v["final_text"]:
            entry = lmap.get(qid, {})
            rep.check(f"library {qid} (corpus) matches approved verdict text",
                      entry.get("answer") == v["final_text"]
                      and entry.get("source") == "corpus")
    owner_entries = [e for e in library if e["source"] != "corpus"]
    rep.check(f"{OWNER_CONFIRMED} owner-confirmed entries (run-1 gaps answered once)",
              len(owner_entries) == OWNER_CONFIRMED, f"got {len(owner_entries)}")
    rep.check("no owner-confirmed entry still says NEEDS OWNER INPUT",
              all(NEEDS_INPUT not in e["answer"] for e in owner_entries))
    rep.check("legal entries are yellow, others green",
              all(e["confidence"] == ("yellow" if e["question_id"] in LEGAL_QUESTIONS
                                      else "green")
                  for e in library))


def check_benchmark_cold(repo, rep):
    bench = repo.read_csv("benchmark/caiq-lite-benchmark.csv")
    completed = repo.read_csv("benchmark/caiq-lite-benchmark-completed.csv")

    rep.check(f"benchmark has {BENCH_QUESTIONS} questions",
              len(bench) == BENCH_QUESTIONS, f"got {len(bench)}")
    rep.check(f"completed benchmark has {BENCH_QUESTIONS} rows",
              len(completed) == BENCH_QUESTIONS, f"got {len(completed)}")
    rep.check("completed benchmark answers the same question IDs as the benchmark",
              [r["QuestionID"] for r in completed] == [r["QuestionID"] for r in bench])

    strong = [r for r in completed if r["Confidence"].startswith(GREEN)]
    gaps = [r for r in completed if r["Confidence"].startswith(RED)]
    rep.check(f"completed = {COLD_STRONG} strong + {COLD_GAPS} gaps",
              (len(strong), len(gaps)) == (COLD_STRONG, COLD_GAPS),
              f"got {len(strong)}/{len(gaps)}")
    uncited = [r["QuestionID"] for r in strong
               if not has_closing_citation(r["Vendor Response"])]
    rep.check("every strong answer carries a citation", not uncited,
              f"no closing citation: {uncited}")
    rep.check("every gap row says NEEDS OWNER INPUT",
              all(r["Vendor Response"].startswith(NEEDS_INPUT) for r in gaps))

    memo_cold = repo.read("benchmark/caiq-lite-benchmark-memo.md")
    tc = memo_tallies(memo_cold)
    rep.check(f"cold memo says {COLD_STRONG} strong / {COLD_GAPS} gaps",
              bool(tc) and tc[0][0] == COLD_STRONG
              and any(c == COLD_GAPS for c, _ in tc),
              f"memo says {tc}")
    check_memo(rep, "cold", memo_cold, tag_counts(completed, "Confidence"),
               BENCH_QUESTIONS)
    domain_counts = [int(m) for m in
                     re.findall(r"^\d+\.\s+.*?\((\d+)\)", memo_cold, re.M)]
    rep.check(f"cold memo domain breakdown sums to {COLD_GAPS}",
              sum(domain_counts) == COLD_GAPS, f"sums to {sum(domain_counts)}")

    register = repo.read("demo/acme-gap-register.md")
    reg_counts = [int(m) for m in re.findall(r"\((\d+)\)\s*\|", register)]
    rep.check(f"gap register domain table sums to {COLD_GAPS}",
              sum(reg_counts) == COLD_GAPS, f"sums to {sum(reg_counts)}")


def check_benchmark_onboarded(repo, rep):
    # This run has no per-question file in the repo, so the memo can only be
    # checked against itself and against the cold run it starts from.
    memo_on = repo.read("benchmark/caiq-lite-benchmark-onboarded-memo.md")
    to = memo_tallies(memo_on)[:3]
    counts = [c for c, _ in to]
    pcts = [p for _, p in to]
    rep.check(f"onboarded memo counts sum to {BENCH_QUESTIONS}",
              sum(counts) == BENCH_QUESTIONS, f"got {to}")
    rep.check("onboarded memo percentages sum to 100",
              sum(pcts) == 100, f"got {to}")
    rep.check("onboarded memo percentages match its counts",
              len(to) == 3
              and pcts == [rounded_pct(c, BENCH_QUESTIONS) for c in counts],
              f"got {to}")
    g_on, y_on, r_on = (counts + [0, 0, 0])[:3]

    # The memo says "closed N of M gaps". N and M must follow from the cold
    # run's CSV and from this memo's own tallies.
    completed = repo.read_csv("benchmark/caiq-lite-benchmark-completed.csv")
    cold_strong, _, cold_gaps = tag_counts(completed, "Confidence")
    said = re.search(r"closed (\d+) of (\d+) gaps", memo_on)
    closed, of = (int(said[1]), int(said[2])) if said else (None, None)
    rep.check(f"onboarded gaps closed + open = {COLD_GAPS} cold gaps",
              said is not None
              and of == cold_gaps == COLD_GAPS
              and closed == g_on - cold_strong
              and closed + y_on + r_on == cold_gaps,
              f"memo says closed {closed} of {of}; tallies give "
              f"{g_on - cold_strong}+{y_on}+{r_on} against {cold_gaps} cold gaps")
    rt_on = review_minutes(y_on, r_on)
    stated = stated_review_minutes(memo_on)
    rep.check(f"onboarded review time = {rt_on} min", stated == rt_on,
              f"memo says {stated}")

    open_ids = question_ids(memo_on)
    rep.check("onboarded memo lists one question ID per open item",
              len(open_ids) == y_on + r_on,
              f"{len(open_ids)} IDs for {y_on}+{r_on} open items")
    additions = repo.read("benchmark/acme-corpus-tier2-additions.md")
    for qid in open_ids:
        rep.check(f"onboarded open item {qid} is documented in tier2 additions",
                  qid in additions)


def check_benchmark_relay(repo, rep):
    bench = repo.read_csv("benchmark/caiq-lite-benchmark.csv")
    completed = repo.read_csv("benchmark/caiq-lite-benchmark-relay-completed.csv")

    rep.check(f"relay benchmark has {BENCH_QUESTIONS} rows",
              len(completed) == BENCH_QUESTIONS, f"got {len(completed)}")
    rep.check("relay benchmark answers the same question IDs as the benchmark",
              [r["QuestionID"] for r in completed] == [r["QuestionID"] for r in bench])
    tags = tag_counts(completed, "Confidence")
    rep.check(f"relay benchmark tags = {slashed(RELAY_BENCH_TAGS)}",
              tags == RELAY_BENCH_TAGS, f"got {slashed(tags)}")

    uncited = [r["QuestionID"] for r in completed
               if r["Confidence"].startswith(GREEN)
               and not has_closing_citation(r["Vendor Response"])]
    rep.check("relay benchmark: every evidenced answer carries a citation",
              not uncited, f"no closing citation: {uncited}")
    rep.check("relay benchmark: every routed row says NEEDS OWNER INPUT",
              all(r["Vendor Response"].startswith(NEEDS_INPUT)
                  for r in completed if r["Confidence"].startswith(RED)))

    memo = repo.read("benchmark/caiq-lite-benchmark-relay-memo.md")
    check_memo(rep, "relay benchmark", memo, tags, BENCH_QUESTIONS)

    open_in_csv = sorted(r["QuestionID"] for r in completed
                         if not r["Confidence"].startswith(GREEN))
    open_ids = question_ids(memo)
    rep.check("relay benchmark memo lists exactly the open questions in the CSV",
              sorted(open_ids) == open_in_csv,
              f"memo {sorted(open_ids)}, CSV {open_in_csv}")
    additions = repo.read("relay-tier2-additions.md")
    for qid in open_ids:
        rep.check(f"relay benchmark open item {qid} is documented in relay tier2 additions",
                  qid in additions)


def check_relay_demo(repo, rep):
    relay = repo.read_csv("relay-demo-completed.csv")
    rverdict = repo.read_json("relay-auditor-verdict.json")
    rep.check(f"relay CSV has {DEMO_QUESTIONS} rows",
              len(relay) == DEMO_QUESTIONS, f"got {len(relay)}")
    rmism = text_mismatches(relay, rverdict)
    rep.check("relay verdict final_text == CSV Vendor Response for every question",
              not rmism, f"mismatch: {rmism}")

    tags = tag_counts(relay, "Reviewer Notes")
    check_memo(rep, "relay", repo.read("relay-coverage-memo.md"), tags,
               DEMO_QUESTIONS)
    evidenced = [r for r in relay
                 if r["Reviewer Notes"].startswith((GREEN, YELLOW))]
    rep.check("every evidenced relay row cites the interview",
              all("Onboarding Interview" in r["Reviewer Notes"] for r in evidenced))

    rlib = repo.read_json("relay-answer-library.json")
    rep.check(f"relay library has {DEMO_QUESTIONS} entries",
              len(rlib) == DEMO_QUESTIONS, f"got {len(rlib)}")
    rlmap = {e["question_id"]: e for e in rlib}
    final = {v["question_id"]: v["final_text"] for v in rverdict}
    rexpected = {r["Question ID"]: TAG_COLOR.get(r["Reviewer Notes"][:1], "?")
                 for r in relay}
    badconf = [q for q, c in rexpected.items()
               if rlmap.get(q, {}).get("confidence") != c]
    rep.check("relay library confidence matches CSV reviewer tag for every question",
              not badconf, f"mismatch: {badconf}")
    badans = [q for q, e in rlmap.items()
              if q not in final
              or not e["answer"].strip().startswith(final[q].rstrip())]
    rep.check("relay library answer starts with auditor verdict final_text",
              not badans, f"mismatch: {badans}")
    legal = [rlmap.get(q, {}) for q in LEGAL_QUESTIONS]
    rep.check("relay library Q14/Q15 answers equal verdict text exactly (no citation)",
              all(e.get("answer") is not None
                  and e.get("answer") == final.get(e.get("question_id"))
                  for e in legal))
    rep.check("relay library Q14/Q15 are red and sourced to legal escalation",
              all(e.get("confidence") == "red" and "legal" in e.get("source", "")
                  for e in legal))
    rep.check("every relay library entry carries the demo watermark",
              all(e.get("watermark") == RELAY_WATERMARK for e in rlib))


def check_relay_stale_facts(repo, rep):
    for f in STALE_CHECKED_FILES:
        s = repo.read(f)
        hits = [w for w in STALE if w in s]
        rep.check(f"{f} carries no stale simulated facts", not hits,
                  f"found {hits}")


def check_not_for_sale_and_brand(repo, rep):
    for f in RETIRED_SALES_FILES:
        rep.check(f"{f} is gone, the project is not for sale",
                  not (repo.root / f).exists())
    rep.check("README.md says the project is not for sale",
              "not for sale" in repo.read("README.md"))
    for f in SURFACES:
        s = repo.read(f)
        found = [p for p in SALES_PHRASES if p in s.lower()]
        rep.check(f"{f} has no price or buy link", not found,
                  f"found {found}")
        rep.check(f"{f} carries no 'TrustDesk' brand misspelling",
                  "TrustDesk" not in s)
    rep.check("site.json businessName is TrustDeck",
              repo.read_json("site/site.json")["businessName"] == "TrustDeck")


def check_demo_watermarks(repo, rep):
    # Demo artifacts must self-identify with a watermark or demo category.
    # Non-demo output artifacts must NOT carry demo watermarks.
    # Documentation files (agents/*.md)
    # are exempt — they describe the rules rather than being output artifacts.

    # 1. Check that answer library JSON entries carry demo watermarks or category.
    alib = repo.read_json("demo/acme-answer-library.json")
    for e in alib:
        cat = e.get("category", "")
        rep.check(f"acme library entry {e['question_id']} has Demo category",
                  "Demo" in cat, f"got category={cat!r}")

    rlib = repo.read_json("relay-answer-library.json")
    for e in rlib:
        wm = e.get("watermark", "")
        rep.check(f"relay library entry {e['question_id']} has demo watermark",
                  wm == RELAY_WATERMARK, f"got watermark={wm!r}")

    # 2. Check that demo benchmark memos properly declare themselves.
    for f, expected in BENCHMARK_MEMOS.items():
        s = repo.read(f)
        rep.check(f"{f} declares sample data source", expected in s)

    # 3. Check no demo watermark in non-demo output artifacts.
    #    These are actual run outputs that should never reference demo data.
    for f in LIVE_OUTPUT_ARTIFACTS:
        s = repo.read(f)
        hits = [w for w in DEMO_WATERMARKS if w in s]
        rep.check(f"{f} — no demo watermark in live output artifact",
                  not hits, f"found {hits}")


def check_readme_results(repo, rep):
    """Each row of the README results table must match the memo it links to."""
    rows, malformed = readme_result_rows(repo.read("README.md"))
    rep.check("README has a results table", bool(rows),
              "no rows found under '## Results'")
    if rows is None:
        return
    rep.check("README results rows are in the expected format", not malformed,
              f"could not read: {malformed}")
    for row in rows:
        label = f'README row "{row["name"]}" matches {row["memo"]}'
        path = (repo.root / row["memo"]).resolve()
        if not path.is_relative_to(repo.root.resolve()) or not path.is_file():
            rep.check(label, False, "the linked memo is not a file in this repo")
            continue
        memo = path.read_text(encoding="utf-8")
        tallies = memo_tallies(memo)[:3]
        counts = [c for c, _ in tallies]
        in_memo = None
        if len(tallies) == 3:
            in_memo = {"questions": sum(counts), "green": counts[0],
                       "pct": tallies[0][1], "yellow": counts[1],
                       "red": counts[2],
                       "minutes": stated_review_minutes(memo)}
        in_readme = {k: v for k, v in row.items() if k not in ("name", "memo")}
        rep.check(label, in_readme == in_memo,
                  f"README says {in_readme}, memo says {in_memo}")


SECTIONS = [
    ("demo run 1", [check_demo_run1]),
    ("demo run 2", [check_demo_run2]),
    ("format gauntlet (custom questionnaire)", [check_format_gauntlet]),
    ("answer library", [check_answer_library]),
    ("benchmark (cold)", [check_benchmark_cold]),
    ("benchmark (onboarded)", [check_benchmark_onboarded]),
    ("benchmark (relay onboarded)", [check_benchmark_relay]),
    ("relay demo (second worked example)",
     [check_relay_demo, check_relay_stale_facts]),
    ("not for sale & brand", [check_not_for_sale_and_brand]),
    ("corpus_mode guard — demo watermark integrity", [check_demo_watermarks]),
    ("README results table", [check_readme_results]),
]


def run(root=ROOT, out=None):
    """Run every section against the tree at `root` and return the Report."""
    repo = Repo(root)
    rep = Report(out)
    for title, checks in SECTIONS:
        rep.section(title)
        for fn in checks:
            try:
                fn(repo, rep)
            except Exception as exc:  # a broken input is a finding, not a crash
                rep.check(f"{title}: every check could run", False,
                          f"{type(exc).__name__}: {exc}")
    return rep


def main(root=ROOT):
    rep = run(root)
    print()
    if rep.failures:
        print(f"{len(rep.failures)} consistency check(s) FAILED")
        return 1
    print("All consistency checks passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
