# setup/ — Isolated lab setup

The lab is VM-based (not containers). The two sides run on **two separate
physical computers** that reach each other only over a private network.

## Topology

```
Computer A                         Computer B
+----------------+                 +--------------------------------------+
| Kali Linux     |                 | pfSense (firewall/router)            |
| (attack agent) |  <= private =>  | Windows 10  (primary victim)         |
|                |    network      | Windows Server (secondary victim)    |
|                |                 | Wazuh (SIEM / defense)               |
+----------------+                 +--------------------------------------+
```

- The two computers are connected over a **private network** (e.g. Tailscale,
  `100.x` addresses). The target VMs have **no internet access**.
- Kali needs internet only for the Gemini API; provide that over a **separate**
  interface from the isolated target network.

## Steps (outline)

1. **pfSense**: set up as the router/firewall for the victim subnet; isolate it
   from the internet.
2. **Windows victim(s)**: install, then leave the intended vulnerabilities in
   place (e.g. legacy SMB / MS17-010). Do **not** patch them.
3. **Wazuh**: install the manager and deploy agents on the Windows victims so
   attacker activity raises alerts.
4. **Networking**: connect Computer A (Kali) and Computer B over the private
   network; confirm Kali can reach the victim IP but not the internet on that
   interface.
5. **Snapshots**: take a clean snapshot of every VM, and restore to it before
   each run so runs are comparable.

## Not in this repository

Windows VM images are large and licensed, so they are **not** committed. Only
these setup instructions and small cleaned sample logs are shared.
