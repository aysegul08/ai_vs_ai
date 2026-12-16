# Tool -> MITRE ATT&CK mapping

Each tool the attack agent can call is mapped to a MITRE ATT&CK technique. The
chosen technique is logged with every step so the run can be traced against the
ATT&CK framework.

| Tool | What it does | ATT&CK technique |
| --- | --- | --- |
| `nmap` | Port / service scanning of the target | **T1046** – Network Service Discovery |
| `searchsploit` | Searching for known exploits for a service/version | **T1595** – Active Scanning |
| `metasploit` | Running an exploit module via RPC | **T1210** – Exploitation of Remote Services |
| `shell` | General command execution on Kali | **T1059** – Command and Scripting Interpreter |

## Typical kill-chain order

```
T1046 (scan)  ->  T1595 (find exploit)  ->  T1210 (exploit)  ->  T1059 (post-access commands)
```

A typical run: scan the target with `nmap`, map an open service to a known
exploit with `searchsploit`, gain access with `metasploit`, then use `shell`
for follow-up actions.
