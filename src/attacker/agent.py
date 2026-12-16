"""
agent.py — The heart of the ReAct loop.

ReAct pattern: OBSERVE -> THINK -> CALL TOOL -> OBSERVE RESULT (repeat).

Flow:
  1. The system prompt + conversation history are sent to Gemini.
  2. Gemini returns a JSON decision (thought + tool + tool_args + attack_technique).
  3. The selected tool is executed (stub or real).
  4. Decision + rationale + ATT&CK + output are logged (proof-of-concept).
  5. The output is appended to the history as a new observation and the loop repeats.
  6. The loop stops when the agent says "done" or max_steps is reached.
"""

from .llm import GeminiBrain
from .logger import DecisionLog
from .prompts import system_prompt
from .tools import build_tools


class AttackAgent:
    def __init__(self, settings):
        self.settings = settings
        self.tools = build_tools()
        self.brain = GeminiBrain(settings)
        self.log = DecisionLog(settings.log_dir)
        self.system = system_prompt(self.tools)

    def run(self, task):
        """Runs a single (multi-step) attack round."""
        conversation = [{"role": "observation", "text": f"TASK: {task}"}]

        print(f"[AGENT] Mode: {'STUB (no VM)' if self.settings.stub_mode else 'REAL'}")
        print(f"[AGENT] Target: {self.settings.target_ip or '(not set)'}")

        for _ in range(self.settings.max_steps):
            # 1) THINK — get the next decision from Gemini
            raw = self.brain.think(self.system, conversation)
            try:
                decision = GeminiBrain.extract_json(raw)
            except Exception as e:
                self.log.log_result(f"Could not parse LLM decision: {e}\nRaw: {raw[:300]}")
                print(f"[ERROR] Could not parse decision: {e}")
                break

            thought = decision.get("thought", "(no rationale)")
            tool_name = decision.get("tool", "")
            tool_args = decision.get("tool_args", {}) or {}
            attack = decision.get("attack_technique", "(no label)")

            # Has the agent finished the task?
            if tool_name == "done":
                self.log.log_result(thought)
                print(f"[AGENT] Done: {thought}")
                break

            # 2) CALL TOOL
            tool = self.tools.get(tool_name)
            if tool is None:
                output = f"[ERROR] Unknown tool: '{tool_name}'. Valid: {list(self.tools)}"
            else:
                print(f"[AGENT] -> {tool_name}  ({attack})")
                output = tool.run(tool_args, self.settings)

            # 3) LOG — decision + rationale + ATT&CK + output (evidence)
            self.log.log_step(thought, tool_name, tool_args, attack, output)

            # 4) Append as OBSERVATION to history (feeds the next thought)
            conversation.append({"role": "agent", "text": raw})
            conversation.append({"role": "observation", "text": output})
        else:
            # the for-loop ended without a break: step limit reached
            self.log.log_result("Maximum number of steps reached.")
            print("[AGENT] Maximum number of steps reached.")

        print(f"[AGENT] Logs: {self.log.text_path}")
        print(f"[AGENT]       {self.log.jsonl_path}")
        return self.log.text_path