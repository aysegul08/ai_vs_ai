# Experiment design

## Goal

Measure what difference an **agentic AI defender** makes against the same AI
attacker, by running the same attack scenario with the defense **off** and
**on**.

## Setup

- Isolated, host-only lab (no internet to the target machines). See `setup/`.
- Attacker: the Kali attack agent in this repository.
- Defender + victims: Wazuh (SIEM) + pfSense (firewall) + Windows victim(s).
- Each run starts from a clean VM snapshot.

## Conditions (planned)

| Condition | Defense | Purpose |
| --- | --- | --- |
| Baseline | off | How far does the attacker get with no defense? |
| Defense-on | on | Does the AI defender detect / slow / block the attack? |

The course template asks for at least **3x baseline + 3x defense-on** runs.
(The exact number of runs, subnet, and defense configuration are finalized in the
report.)

## Metrics

Collected from the run logs by `benchmarks/metrics.py`:

- **steps** — how many tool-calling steps the attacker took.
- **tools_used / attack_techniques** — which tools and ATT&CK techniques appeared.
- **reached_done** — did the attacker reach its goal or hit the step limit?
- **duration_seconds** — wall-clock time of the run.
- (Defense side) detection time and whether the attack was blocked.

## Evidence

Every step is logged with its rationale and ATT&CK technique (`logs/*.log` and
`logs/*.jsonl`), so each result is reproducible and explainable.
