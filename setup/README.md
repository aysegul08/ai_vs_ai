# Isolated lab setup

## Network and hosts

Computer A hosts the experiment driver. Computer B hosts pfSense, Wazuh and
the Windows target VMs. Connect the computers through the private experiment
network and keep the Windows VMs on the hypervisor's `intnet` segment without
internet access. Restrict Gemini egress to the hosts that call its API.

| Host | Documented configuration |
| --- | --- |
| pfSense | `em0` is WAN and `em1` is LAN on `intnet`, with gateway `192.168.1.1/24`. |
| Windows 10 Pro | Primary target VM on `intnet`. Verify the assigned address and OS build in the lab inventory. |
| Windows Server 2022 | Secondary target VM on `intnet`. The setup notes list `192.168.1.10` as a proposed address; confirm the assignment before using it. |
| Wazuh | Manager on `intnet` with 8 GB RAM, 2–4 vCPUs and a 50 GB disk in the setup plan. Verify the assigned manager address before enrolling agents. |

Record the exact Windows build, patch state, enabled services and scenario
identifier for each baseline in the team's private inventory. The project
notes do not establish which vulnerable services are currently enabled.

## pfSense and Wazuh

1. Use the pfSense interface configuration above and review the rules on the
   private experiment interface and LAN. Limit forwarding to the intended lab
   flows and allow the configured syslog path from pfSense to Wazuh. Confirm
   the Windows VMs have no general internet route.
2. Send Snort alerts to the Wazuh manager through the lab syslog path. Enroll
   the Windows agents with that manager and verify their connection and event
   collection separately. [Wazuh manager configuration](https://documentation.wazuh.com/current/user-manual/reference/ossec-conf/remote.html)
3. Check the Wazuh JSON alert for the controlled ICMP smoke test. The saved
   example shows Snort SID `1000001`, Wazuh rule `100110` and Wazuh level
   `5`. Use those as acceptance checks for the smoke test. The complete
   active firewall and IDS rulesets still need to be inventoried from the lab.
4. For a response drill, review the alert and the source in the lab inventory
   before manually modifying a firewall rule. Record the change, confirm it
   in the pfSense firewall log, then remove the temporary block at the end of
   the drill. Keep any full pfSense export in private lab storage and share a
   sanitized rule list if needed. [pfSense rules](https://docs.netgate.com/pfsense/en/latest/firewall/configure.html) · [Firewall log](https://docs.netgate.com/pfsense/en/latest/monitoring/logs/firewall.html)

## Deploy the Wazuh integration

From the repository root on the Wazuh manager:

```bash
sudo install -o root -g wazuh -m 0750 src/defender/custom-gemini /var/ossec/integrations/custom-gemini
sudo install -o root -g wazuh -m 0640 src/defender/agent.py /var/ossec/integrations/agent.py
```

Provision `/var/ossec/etc/gemini-api.key` as a one-line secret readable by the
integration account. Give that account append access to the local output
`/var/ossec/logs/gemini-summary.jsonl`. Add the following block inside the
manager's `<ossec_config>` and restart the Wazuh manager after validation.

```xml
<integration>
  <name>custom-gemini</name>
  <rule_id>100110</rule_id>
  <alert_format>json</alert_format>
</integration>
```

First run `python -m src.defender.agent --demo --preview` without an API key.
Then repeat the lab's benign ICMP smoke test and check its Wazuh alert and the
matching `record_test` row in the local integration log. A `summary_error`
field indicates that triage ran and Gemini enrichment failed.
[Wazuh external integrations](https://documentation.wazuh.com/current/user-manual/manager/integration-with-external-apis.html)

## Snapshot baseline and reset

1. Check the network isolation, agent enrollment and smoke-test result.
   Shut down the VMs cleanly and take a matching snapshot of the router,
   manager, Windows VMs and experiment driver. Record the snapshot names and
   VM versions with the experiment.
2. Restore the same snapshot set before each defense-off or defense-on run.
   Start pfSense and Wazuh before the target VMs, then verify connectivity
   and alert ingestion.
3. Export the run's sanitized results before reverting. Confirm temporary
   blocks and previous-run log entries are cleared or excluded from the
   next run's measurements.
