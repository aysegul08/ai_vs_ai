"""
logger.py — Records every agent step together with its RATIONALE.

  Each record contains:
  - timestamp
  - the agent's thought (why this step)
  - the selected tool + arguments
  - the relevant MITRE ATT&CK technique (e.g. T1046)
  - the tool's output

Writes in two formats:
  - a human-readable .log file
  - a machine-readable .jsonl file
"""

import json
import os
from datetime import datetime, timezone


class DecisionLog:
    def __init__(self, log_dir="logs"):
        os.makedirs(log_dir, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.text_path = os.path.join(log_dir, f"run_{stamp}.log")
        self.jsonl_path = os.path.join(log_dir, f"run_{stamp}.jsonl")
        self.step_no = 0
        self._write_text(f"=== Attack agent run started: {stamp} ===\n")

    def _timestamp(self):
        return datetime.now(timezone.utc).isoformat()

    def _write_text(self, line):
        with open(self.text_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")

    def _write_jsonl(self, record):
        with open(self.jsonl_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")

    def log_step(self, thought, tool, tool_args, attack_technique, output):
        """Records a single ReAct step in full."""
        self.step_no += 1
        record = {
            "step": self.step_no,
            "time": self._timestamp(),
            "thought": thought,                 # WHY the agent chose this step
            "tool": tool,                        # which tool
            "tool_args": tool_args,              # with which arguments
            "attack_technique": attack_technique,  # e.g. "T1046 - Network Scanning"
            "output_summary": (output or "")[:2000],  # trimmed so the log doesn't bloat
        }
        self._write_jsonl(record)

        # Human-readable block
        self._write_text(f"\n----- STEP {self.step_no} [{record['time']}] -----")
        self._write_text(f"[THOUGHT]  {thought}")
        self._write_text(f"[ATT&CK]   {attack_technique}")
        self._write_text(f"[TOOL]     {tool}  args={tool_args}")
        self._write_text(f"[OUTPUT]\n{output}")

    def log_result(self, message):
        self._write_text(f"\n=== RESULT ===\n{message}")
        self._write_jsonl({"step": "RESULT", "time": self._timestamp(), "message": message})