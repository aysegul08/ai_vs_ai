# AI vs AI — Agentic Attack/Defense Simulation

Term project for the CENG374 Computer Security course: an attack and
defense simulation between isolated virtual machines using **agentic AI**.

## Overview

Two AI agents face off across isolated virtual machines: one attacks, the other
defends. The **attacker** is an AI agent on Kali Linux that uses a large language
model (Google Gemini) to decide its next move and run real security tools (like
nmap and Metasploit), step by step. The **defender** is an AI agent that uses LLM model (Google Gemini) watches the victim network through a Wazuh SIEM and a pfSense firewall, reads the security
alerts and responds to the attack. We run the same scenario with the defense off and on to see what difference an AI defender makes. Everything happens in a closed, offline lab against our own machines, so it stays safe and legal. You can read the project report for the full design, methodology, and results.

## Directory structure

```
.
├── README.md             # this file
├── LICENSE               # MIT
├── CITATION.cff          # chapter + software citation
├── .env.example          # settings template (copy to .env)
├── .gitignore            # .env and logs are not committed
├── requirements.txt
├── docs/                 # agent design, ATT&CK mapping, experiment design
├── setup/                # isolated lab / VM setup instructions
├── tests/                # unit + integration tests
├── benchmarks/           # metric scripts + raw results
├── data/                 # small, cleaned sample logs/pcap
├── logs/                 # run logs (.log + .jsonl)
├── .github/workflows/    # CI: lint + byte-compile
└── src/
    ├── attacker/         # Kali attack agent
    │   ├── main.py       # entry point (CLI)
    │   ├── agent.py      # ReAct loop
    │   ├── llm.py        # Gemini brain
    │   ├── tools.py      # nmap / searchsploit / metasploit / shell (stub-capable)
    │   ├── prompts.py    # system instruction
    │   ├── logger.py     # decision + rationale + ATT&CK logging
    │   └── config.py     # reads .env
    └── defender/         # defense agent
```

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
# Open .env and put your own key on the GEMINI_API_KEY line.
# Key: https://aistudio.google.com/apikey  (free)
```

## How to run

For the defense agent, see [local smoke test and usage](src/defender/README.md)
and [Wazuh deployment](setup/README.md).

**1) Without a VM — test the structure (STUB mode, default):**
No real tool runs; nmap/searchsploit/metasploit return fake sample output.
The agent's decision logic is tested end to end.

```bash
python -m src.attacker.main
```

**2) With a VM connected — real attack (isolated lab only!):**
Set `STUB_MODE=false` and `TARGET_IP` in `.env`, or pass them on the command line:

```bash
python -m src.attacker.main --real --target 192.168.56.20 \
    --task "Find the SMB service on the target and gain access with a suitable exploit"
```

Outputs are written under `logs/` as `kosu_<time>.log` (human-readable) and
`kosu_<time>.jsonl` (for the benchmark scripts).

## Tools and ATT&CK mapping

| Tool | What it does | ATT&CK |
| --- | --- | --- |
| `nmap` | Port/service scanning | T1046 |
| `searchsploit` | Searching for known exploits | T1595 |
| `metasploit` | Running an exploit module via RPC | T1210 |
| `shell` | General command on Kali | T1059 |

## Security note

- This agent is intended to be run **only** on a host-only, isolated lab network
  with no internet access, against **your own** vulnerable victim machine. Using
  it against unauthorized systems is illegal.
- **The API key is never written into the code or git.** It is kept only in
  `.env`, which is excluded via `.gitignore`. If a key is committed by accident
  it remains in the git history — obtain a new key.
- The Kali machine needs internet access for the Gemini API; this access must be
  provided over an interface **separate** from the isolated network that hosts
  the target VMs.

## AI-Use declaration

The "brain" of the attack agent runs on Google Gemini (`gemini-flash-lite-latest`, the
free AI Studio API). The model produces the tool selection and its rationale;
this code executes the tools and the loop.
