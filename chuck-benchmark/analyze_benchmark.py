#!/usr/bin/env python3
"""analyze_benchmark.py — Unified Chuck benchmark analysis + tagline generator.

Reads all agent benchmark CSVs and computes per-agent Chuck impact metrics:
  - Pass rate improvement (accuracy)
  - Speed improvement (duration)
  - Cost reduction

Generates taglines like:
  "Chuck makes Aider 50% more reliable, Claude 30% cheaper"

Usage:
    python analyze_benchmark.py [--csv FILE ...] [--json OUTPUT]
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import NamedTuple

BENCH = Path(__file__).parent.resolve()

# CSV files to look for (agent_label → file path)
DEFAULT_CSVS = {
    "Goose":       BENCH / "goose_benchmark_results.csv",
    "Aider":       BENCH / "aider_benchmark_results.csv",
    "Claude CLI":  BENCH / "claude_cli_benchmark_results.csv",
    "Claude API":  BENCH / "claude_api_benchmark_results.csv",
}


class AgentStats(NamedTuple):
    agent: str
    pass_without: int
    pass_with: int
    total_without: int
    total_with: int
    dur_without: float   # average seconds
    dur_with: float
    cost_without: float  # total USD
    cost_with: float

    @property
    def pass_rate_without(self) -> float:
        return self.pass_without / self.total_without if self.total_without else 0.0

    @property
    def pass_rate_with(self) -> float:
        return self.pass_with / self.total_with if self.total_with else 0.0

    @property
    def pass_rate_delta_pct(self) -> float:
        """Relative improvement: (with - without) / without * 100"""
        if self.pass_rate_without == 0:
            return float("inf") if self.pass_rate_with > 0 else 0.0
        return (self.pass_rate_with - self.pass_rate_without) / self.pass_rate_without * 100

    @property
    def speed_delta_pct(self) -> float:
        """% faster (positive = faster with Chuck)"""
        if self.dur_without == 0:
            return 0.0
        return (self.dur_without - self.dur_with) / self.dur_without * 100

    @property
    def cost_delta_pct(self) -> float:
        """% cheaper (positive = cheaper with Chuck)"""
        if self.cost_without == 0:
            return 0.0
        return (self.cost_without - self.cost_with) / self.cost_without * 100


def load_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def compute_stats(agent_label: str, rows: list[dict]) -> AgentStats | None:
    if not rows:
        return None

    without = [r for r in rows if r.get("chuck", "").strip() == "no"]
    with_chuck = [r for r in rows if r.get("chuck", "").strip() == "yes"]

    if not without or not with_chuck:
        return None

    def safe_float(val: str, default: float = 0.0) -> float:
        try:
            return float(val)
        except (ValueError, TypeError):
            return default

    def avg_duration(rows_list: list[dict]) -> float:
        durs = [safe_float(r.get("duration_secs", "0")) for r in rows_list]
        return sum(durs) / len(durs) if durs else 0.0

    def total_cost(rows_list: list[dict]) -> float:
        return sum(safe_float(r.get("cost_usd", "0")) for r in rows_list)

    pass_without = sum(1 for r in without if str(r.get("verify_pass", "0")).strip() == "1")
    pass_with    = sum(1 for r in with_chuck if str(r.get("verify_pass", "0")).strip() == "1")

    return AgentStats(
        agent=agent_label,
        pass_without=pass_without,
        pass_with=pass_with,
        total_without=len(without),
        total_with=len(with_chuck),
        dur_without=avg_duration(without),
        dur_with=avg_duration(with_chuck),
        cost_without=total_cost(without),
        cost_with=total_cost(with_chuck),
    )


def generate_tagline(stats: AgentStats) -> str | None:
    """Return the most impactful single-sentence Chuck claim for this agent."""
    candidates = []

    # Accuracy
    delta = stats.pass_rate_delta_pct
    if delta > 0 and stats.total_without >= 2:
        candidates.append((abs(delta), f"Chuck makes {stats.agent} {delta:.0f}% more reliable"))
    elif delta < 0 and stats.total_without >= 2:
        candidates.append((abs(delta), f"Chuck reduces {stats.agent} accuracy by {abs(delta):.0f}% (investigate)"))

    # Speed (only if meaningful: >5% and we have cost data or both have duration)
    spd = stats.speed_delta_pct
    if spd > 5 and stats.dur_without > 0:
        candidates.append((abs(spd) * 0.7, f"Chuck makes {stats.agent} {spd:.0f}% faster"))
    elif spd < -5 and stats.dur_without > 0:
        candidates.append((abs(spd) * 0.7, f"Chuck adds {abs(spd):.0f}% overhead to {stats.agent} runtime"))

    # Cost
    cost = stats.cost_delta_pct
    if cost > 5 and stats.cost_without > 0:
        candidates.append((abs(cost) * 0.5, f"Chuck makes {stats.agent} {cost:.0f}% cheaper"))
    elif cost < -5 and stats.cost_without > 0:
        candidates.append((abs(cost) * 0.5, f"Chuck increases {stats.agent} cost by {abs(cost):.0f}%"))

    if not candidates:
        return None
    candidates.sort(key=lambda x: -x[0])
    return candidates[0][1]


def print_table(all_stats: list[AgentStats]) -> None:
    print("\n╔══════════════════════════════════════════════════════════════════════════════════╗")
    print("║                        CHUCK BENCHMARK — UNIFIED SUMMARY                       ║")
    print("╠══════════════╦═══════════════╦═══════════════╦══════════════╦══════════════════╣")
    print("║  Agent       ║  Pass rate    ║  Avg dur (s)  ║  Total cost  ║  Chuck impact    ║")
    print("║              ║  w/o  →  w/   ║  w/o  →  w/   ║  w/o  →  w/  ║                  ║")
    print("╠══════════════╬═══════════════╬═══════════════╬══════════════╬══════════════════╣")

    for s in all_stats:
        pr_wo = f"{s.pass_without}/{s.total_without}"
        pr_wi = f"{s.pass_with}/{s.total_with}"
        dur_wo = f"{s.dur_without:.0f}s" if s.dur_without else "—"
        dur_wi = f"{s.dur_with:.0f}s"   if s.dur_with   else "—"
        cost_wo = f"${s.cost_without:.3f}" if s.cost_without else "—"
        cost_wi = f"${s.cost_with:.3f}"    if s.cost_with    else "—"

        delta_parts = []
        if s.pass_rate_delta_pct and s.total_without >= 2:
            sign = "+" if s.pass_rate_delta_pct >= 0 else ""
            delta_parts.append(f"acc {sign}{s.pass_rate_delta_pct:.0f}%")
        if abs(s.speed_delta_pct) > 2:
            sign = "+" if s.speed_delta_pct >= 0 else ""
            delta_parts.append(f"spd {sign}{s.speed_delta_pct:.0f}%")
        if abs(s.cost_delta_pct) > 2 and s.cost_without > 0:
            sign = "+" if s.cost_delta_pct >= 0 else ""
            delta_parts.append(f"cost {sign}{s.cost_delta_pct:.0f}%")
        impact = ", ".join(delta_parts) if delta_parts else "—"

        print(f"║  {s.agent:<12}║  {pr_wo:>3} → {pr_wi:<3}  ║  {dur_wo:>5} → {dur_wi:<4} "
              f"║  {cost_wo:>5} → {cost_wi:<4}║  {impact:<16}║")

    print("╚══════════════╩═══════════════╩═══════════════╩══════════════╩══════════════════╝")


def print_taglines(all_stats: list[AgentStats]) -> None:
    print("\n── Chuck Taglines ───────────────────────────────────────────────────────────────")
    taglines = []
    for s in all_stats:
        t = generate_tagline(s)
        if t:
            taglines.append(t)
            print(f"  ✦ {t}")
    if not taglines:
        print("  (not enough data yet — run the benchmarks first)")

    if len(taglines) >= 2:
        combined = " · ".join(taglines)
        print(f"\n── Combined tagline ─────────────────────────────────────────────────────────────")
        print(f"  \"{combined}\"")


def main() -> None:
    parser = argparse.ArgumentParser(description="Unified Chuck benchmark analysis")
    parser.add_argument("--csv", nargs="*", metavar="FILE",
                        help="Extra CSV files to include (agent name inferred from filename)")
    parser.add_argument("--json", metavar="OUTPUT",
                        help="Write summary JSON to this file")
    args = parser.parse_args()

    # Load all known CSVs
    all_stats: list[AgentStats] = []
    for label, path in DEFAULT_CSVS.items():
        rows = load_csv(path)
        if rows:
            stats = compute_stats(label, rows)
            if stats:
                all_stats.append(stats)
        else:
            print(f"  (no data for {label} — {path.name} not found or empty)", file=sys.stderr)

    # Load any extra CSVs
    if args.csv:
        for extra in args.csv:
            p = Path(extra)
            rows = load_csv(p)
            label = p.stem.replace("_benchmark_results", "").replace("_", " ").title()
            if rows:
                stats = compute_stats(label, rows)
                if stats:
                    all_stats.append(stats)

    if not all_stats:
        print("No benchmark data found. Run the benchmarks first.", file=sys.stderr)
        sys.exit(0)

    print_table(all_stats)
    print_taglines(all_stats)

    # Write JSON summary
    summary_path = args.json or str(BENCH / "benchmark_summary.json")
    summary = {
        "agents": [
            {
                "agent": s.agent,
                "pass_without": s.pass_without,
                "pass_with": s.pass_with,
                "total_tasks": s.total_without,
                "pass_rate_without": round(s.pass_rate_without, 3),
                "pass_rate_with": round(s.pass_rate_with, 3),
                "pass_rate_delta_pct": round(s.pass_rate_delta_pct, 1),
                "avg_dur_without_s": round(s.dur_without, 1),
                "avg_dur_with_s": round(s.dur_with, 1),
                "speed_delta_pct": round(s.speed_delta_pct, 1),
                "total_cost_without_usd": round(s.cost_without, 4),
                "total_cost_with_usd": round(s.cost_with, 4),
                "cost_delta_pct": round(s.cost_delta_pct, 1),
                "tagline": generate_tagline(s),
            }
            for s in all_stats
        ]
    }
    with open(summary_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"\nJSON summary : {summary_path}")


if __name__ == "__main__":
    main()
