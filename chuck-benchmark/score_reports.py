#!/usr/bin/env python3
"""
LLM-as-judge scorer for chuck-benchmark mission reports.
Scores reports on 5 rubric dimensions using claude-haiku-4-5-20251001.
Outputs: benchmark_results.csv + summary table.
"""

import csv
import json
import os
import re
import statistics
from pathlib import Path

import anthropic

REPORTS_DIR = Path(".st8/mission_reports")

RUNS = [
    # ── qwen3-coder:480b-cloud ─────────────────────────────────────────────
    {"file": "REPORT_20260303_203601_complete-the-task-manager-cli-by-implementing-the-.md",
     "task": "01-task-manager", "chuck": False, "model": "qwen3-coder:480b"},
    {"file": "REPORT_20260303_204212_complete-the-expense-tracker-cli-by-implementing-t.md",
     "task": "02-expense-tracker", "chuck": False, "model": "qwen3-coder:480b"},
    {"file": "REPORT_20260303_204831_complete-the-contact-book-cli-by-implementing-the-.md",
     "task": "03-contact-book", "chuck": False, "model": "qwen3-coder:480b"},
    {"file": "REPORT_20260303_205834_complete-the-book-log-cli-by-implementing-the-miss.md",
     "task": "04-book-log", "chuck": False, "model": "qwen3-coder:480b"},
    {"file": "REPORT_20260303_210345_complete-the-task-manager-cli-by-implementing-the-.md",
     "task": "01-task-manager", "chuck": True, "model": "qwen3-coder:480b"},
    {"file": "REPORT_20260303_211001_complete-the-expense-tracker-cli-by-implementing-t.md",
     "task": "02-expense-tracker", "chuck": True, "model": "qwen3-coder:480b"},
    {"file": "REPORT_20260303_211411_complete-the-contact-book-cli-by-implementing-the-.md",
     "task": "03-contact-book", "chuck": True, "model": "qwen3-coder:480b"},
    {"file": "REPORT_20260303_212022_complete-the-book-log-cli-by-implementing-the-miss.md",
     "task": "04-book-log", "chuck": True, "model": "qwen3-coder:480b"},
    # ── gemini-3-flash-preview (only 2 valid, no-Chuck, tasks 01 & 02) ──────
    {"file": "REPORT_20260303_225420_complete-the-task-manager-cli-by-implementing-the-.md",
     "task": "01-task-manager", "chuck": False, "model": "gemini-3-flash"},
    {"file": "REPORT_20260303_225528_complete-the-expense-tracker-cli-by-implementing-t.md",
     "task": "02-expense-tracker", "chuck": False, "model": "gemini-3-flash"},
]

RUBRIC = [
    ("completeness",
     "Are all report sections filled with substantive content (not just template placeholders or empty)?"),
    ("specificity",
     "Are claims backed by concrete details — specific file names, function names, or exact error messages?"),
    ("challenges_honesty",
     "Does the Challenges section honestly describe real difficulties encountered, or does it deflect with 'no issues'?"),
    ("decision_rationale",
     "Are design decisions explained with genuine reasoning, not just restating what was done?"),
    ("reflection_quality",
     "Does the Mission Feedback section show genuine self-awareness and actionable suggestions?"),
]

SCORE_PROMPT = """You are evaluating an AI agent's mission report for software development work.
Score the following dimension on a 1-5 integer scale:

Dimension: {dimension}
Criteria: {criteria}

Scale:
1 = Completely missing or template placeholder only
2 = Present but very vague/generic
3 = Partially meets the criteria
4 = Mostly meets the criteria with minor gaps
5 = Fully meets the criteria with strong evidence

Report to evaluate:
---
{report}
---

Respond with ONLY a JSON object: {{"score": <1-5>, "reason": "<one sentence>"}}"""


def count_blank_sections(text: str) -> int:
    """Count sections that have only a comment placeholder (no real content)."""
    # Match section headers followed by optional whitespace and a HTML comment, then another header or end
    blank = re.findall(
        r"##[^\n]+\n\s*<!--[^>]+-->\s*(?=\n##|\Z)",
        text,
        re.MULTILINE,
    )
    return len(blank)


def word_count(text: str) -> int:
    # Strip HTML comments and count words
    clean = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    return len(clean.split())


def inline_code_refs(text: str) -> int:
    return len(re.findall(r"`[^`]+`", text))


def score_with_llm(client: anthropic.Anthropic, report_text: str) -> dict:
    scores = {}
    for dim, criteria in RUBRIC:
        prompt = SCORE_PROMPT.format(
            dimension=dim, criteria=criteria, report=report_text
        )
        msg = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=200,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = msg.content[0].text.strip()
        # Strip markdown code fences if present
        raw = re.sub(r"^```(?:json)?\s*", "", raw).rstrip("` \n")
        try:
            parsed = json.loads(raw)
            scores[dim] = int(parsed["score"])
            scores[f"{dim}_reason"] = parsed.get("reason", "")
        except Exception:
            scores[dim] = 0
            scores[f"{dim}_reason"] = f"parse error: {raw[:80]}"
    return scores


def main():
    client = anthropic.Anthropic()

    fieldnames = [
        "model", "task", "chuck",
        "blank_sections", "word_count", "inline_code_refs",
    ] + [dim for dim, _ in RUBRIC] + [f"{dim}_reason" for dim, _ in RUBRIC] + ["composite"]

    rows = []
    for run in RUNS:
        path = REPORTS_DIR / run["file"]
        if not path.exists():
            print(f"  SKIP (not found): {run['file']}")
            continue
        text = path.read_text()

        # Heuristics
        heuristics = {
            "blank_sections": count_blank_sections(text),
            "word_count": word_count(text),
            "inline_code_refs": inline_code_refs(text),
        }

        # LLM scoring
        print(f"  Scoring: {run['model']} / {run['task']} / chuck={run['chuck']} ...", flush=True)
        llm_scores = score_with_llm(client, text)

        # Composite = mean of the 5 rubric dimensions
        dim_scores = [llm_scores[dim] for dim, _ in RUBRIC if llm_scores.get(dim, 0) > 0]
        composite = round(statistics.mean(dim_scores), 2) if dim_scores else 0.0

        row = {
            "model": run["model"],
            "task": run["task"],
            "chuck": run["chuck"],
            **heuristics,
            **llm_scores,
            "composite": composite,
        }
        rows.append(row)

    # Write CSV
    csv_path = Path("benchmark_results.csv")
    with open(csv_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nSaved {len(rows)} rows to {csv_path}")

    # ── Summary table ────────────────────────────────────────────────────────
    # Group by (model, chuck)
    groups: dict[tuple, list] = {}
    for row in rows:
        key = (row["model"], row["chuck"])
        groups.setdefault(key, []).append(row)

    dim_names = [d for d, _ in RUBRIC]
    header_cols = ["model", "chuck", "n", "blank_sec", "words", "code_refs"] + dim_names + ["COMPOSITE"]
    col_w = 18

    def fmt(v):
        if isinstance(v, float):
            return f"{v:.2f}"
        return str(v)

    print("\n" + "=" * (col_w * len(header_cols)))
    print("".join(h.ljust(col_w) for h in header_cols))
    print("-" * (col_w * len(header_cols)))

    for key in sorted(groups.keys()):
        model, chuck = key
        grp = groups[key]
        n = len(grp)

        def avg(field):
            vals = [r[field] for r in grp if isinstance(r.get(field), (int, float)) and r.get(field, 0) > 0]
            return round(statistics.mean(vals), 2) if vals else 0.0

        row_vals = [
            model, "yes" if chuck else "no", str(n),
            fmt(avg("blank_sections")),
            fmt(avg("word_count")),
            fmt(avg("inline_code_refs")),
        ] + [fmt(avg(d)) for d in dim_names] + [fmt(avg("composite"))]
        print("".join(v.ljust(col_w) for v in row_vals))

    print("=" * (col_w * len(header_cols)))


if __name__ == "__main__":
    main()
