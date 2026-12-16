"""
metrics.py — Turns attack-agent run logs into a metrics CSV.

Each run writes a `logs/run_<time>.jsonl` file (one JSON object per step, plus a
final RESULT record). This script reads one or more of those files and produces a
single CSV with one row per run, so the results can be compared (for example
baseline vs. defense-on).

Usage:
    python benchmarks/metrics.py logs/*.jsonl -o results.csv
    python benchmarks/metrics.py logs/ -o results.csv      # a directory also works

Per-run columns:
    run                  log file name
    steps                number of tool-calling steps
    tools_used           distinct tools the agent used
    attack_techniques    distinct MITRE ATT&CK techniques seen
    reached_done         did the agent finish on its own ("done") vs hit the step limit
    duration_seconds     wall-clock time from first to last record
    result               the final RESULT message (if any)

This script has no third-party dependencies (standard library only).
"""

import argparse
import csv
import glob
import json
import os
from datetime import datetime


def _iter_records(jsonl_path):
    with open(jsonl_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                yield json.loads(line)


def _parse_time(value):
    try:
        return datetime.fromisoformat(value)
    except (ValueError, TypeError):
        return None


def summarize_run(jsonl_path):
    """Return a metrics dict for a single run log."""
    steps = 0
    tools = []
    techniques = []
    reached_done = False
    result_message = ""
    times = []

    for rec in _iter_records(jsonl_path):
        t = _parse_time(rec.get("time"))
        if t:
            times.append(t)

        if rec.get("step") == "RESULT":
            result_message = rec.get("message", "")
            # The agent logs a RESULT when it says "done" or hits the step limit.
            reached_done = "Maximum number of steps" not in result_message
            continue

        steps += 1
        if rec.get("tool"):
            tools.append(rec["tool"])
        if rec.get("attack_technique"):
            techniques.append(rec["attack_technique"])

    duration = ""
    if len(times) >= 2:
        duration = round((max(times) - min(times)).total_seconds(), 2)

    return {
        "run": os.path.basename(jsonl_path),
        "steps": steps,
        "tools_used": "; ".join(sorted(set(tools))),
        "attack_techniques": "; ".join(sorted(set(techniques))),
        "reached_done": reached_done,
        "duration_seconds": duration,
        "result": result_message.replace("\n", " ").strip(),
    }


def _collect_paths(inputs):
    paths = []
    for item in inputs:
        if os.path.isdir(item):
            paths.extend(sorted(glob.glob(os.path.join(item, "*.jsonl"))))
        else:
            paths.extend(sorted(glob.glob(item)))
    # de-duplicate while keeping order
    seen = set()
    unique = []
    for p in paths:
        if p not in seen:
            seen.add(p)
            unique.append(p)
    return unique


def main():
    parser = argparse.ArgumentParser(description="Build a metrics CSV from run logs.")
    parser.add_argument("inputs", nargs="+",
                        help="One or more .jsonl files, globs, or a logs/ directory.")
    parser.add_argument("-o", "--output", default="results.csv",
                        help="Output CSV path (default: results.csv).")
    args = parser.parse_args()

    paths = _collect_paths(args.inputs)
    if not paths:
        print("[metrics] No .jsonl files found.")
        return

    rows = [summarize_run(p) for p in paths]
    fieldnames = ["run", "steps", "tools_used", "attack_techniques",
                  "reached_done", "duration_seconds", "result"]

    with open(args.output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"[metrics] {len(rows)} run(s) -> {args.output}")


if __name__ == "__main__":
    main()
