# Attack agent design

The attack agent is a simple but real **ReAct** (Reason + Act) agent that runs on
Kali Linux and uses a Large Language Model (Google Gemini) as its reasoning
"brain".

## The ReAct loop

```
OBSERVE  ->  THINK  ->  CALL TOOL  ->  OBSERVE RESULT  ->  (repeat)
```

1. The system prompt and the conversation history are sent to Gemini.
2. Gemini returns a single JSON decision:
   ```json
   {
     "thought": "why this step, linked to the previous observation",
     "tool": "nmap | searchsploit | metasploit | shell | done",
     "tool_args": { "...": "..." },
     "attack_technique": "e.g. T1046 - Network Service Scanning"
   }
   ```
3. The chosen tool is executed (stub output when `STUB_MODE=true`, the real tool
   when a VM is connected).
4. The decision, its rationale and the ATT&CK technique are logged as evidence.
5. The tool output is appended to the history and the loop repeats, until the
   agent returns `"tool": "done"` or the step limit (`MAX_STEPS`) is reached.

## Why log the rationale + ATT&CK technique

Every step records *why* the agent acted and *which* ATT&CK technique it maps to.
These logs are the proof-of-concept evidence for the report: the run is
reproducible and explainable, not a black box.

## Modules (src/attacker/)

| File | Responsibility |
| --- | --- |
| `main.py` | CLI entry point; parses `--task / --target / --real`. |
| `agent.py` | The ReAct loop. |
| `llm.py` | Talks to Gemini; extracts the JSON decision. |
| `tools.py` | Tool wrappers (nmap, searchsploit, metasploit, shell), stub-capable. |
| `prompts.py` | The system instruction given to the LLM. |
| `logger.py` | Writes the human (`.log`) and machine (`.jsonl`) logs. |
| `config.py` | Reads settings from `.env`. |

## Safety by design

- STUB mode is the default, so nothing real runs by accident.
- Real mode requires an explicit `--real` flag **and** a target IP.
- Only four whitelisted tools are available; `shell` never uses `shell=True`.
- The API key lives only in `.env`, which is git-ignored.
