# benchmarks/

Metric scripts and raw results (CSV).

metrics.py turns the agent's run logs (logs/run_*.jsonl) into a single CSV, one row per run, so runs can be compared (e.g. baseline vs. defense-on).
Usage:

python benchmarks/metrics.py logs/ -o results.csv
Planned runs (per the course template): 3x baseline (defense off) + 3x defense on.
