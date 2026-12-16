# Defender agent design

## Event flow

```text
pfSense / Snort → Wazuh alert 100110 → custom-gemini → local triage
                                                     ├─ JSONL audit log
                                                     └─ Gemini summary
```

Wazuh invokes the integration with a temporary JSON file. The agent also
accepts one saved alert from the CLI. It validates the rule ID and level before
triage and accepts both a raw alert and an indexed alert wrapped in `_source`.

| Decision | Condition | Response |
| --- | --- | --- |
| `record_test` | Snort SID `1000001` and the known ICMP smoke-test marker | Record the detection and correlate it with the Wazuh alert ID. |
| `review_alert` | Other alerts from Wazuh rule `100110` | Request operator review. Include a valid structured source IP locally when available. |

## Review and intervention

Use the original alert and lab inventory to confirm a source before blocking.
The operator can apply a temporary pfSense block and check the firewall log
for a matching event. Record the firewall rule, activation time, observed
result and rollback time with the run. Automatic firewall enforcement is
pending a lab-specific response mechanism and an end-to-end validation.

## Data and failure handling

Gemini receives only the sensor type, rule ID, Wazuh level and event category.
The alert ID, timestamp and any IP used for review stay on the manager.
The model's text is advisory. The rule-based decision is stored even if the
summary call fails, and the local record includes the error class or HTTP
status. Invalid alert payloads fail before any API call.

## Verification

Replay the built-in ICMP sample and confirm `record_test`. Replay a
sanitized non-test alert for rule `100110` and confirm `review_alert`.
For a live run, correlate the Wazuh alert with the JSONL row and record
firewall evidence separately from IDS detection and Gemini summarization.
