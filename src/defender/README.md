# Defense agent

The agent reads a Wazuh alert for the pfSense/Snort rule `100110`. It records a
known ICMP smoke test or queues an IDS alert for operator review in a JSONL
audit log. Gemini adds a Turkish summary using limited event metadata.

Run the built-in sample without a key or a VM from the repository root:

```bash
python -m src.defender.agent --demo --preview
```

To preview an alert from the Wazuh manager, save one alert object as a JSON
file and run `python -m src.defender.agent --alert alert.json --preview`.
Omit `--preview` to request a Gemini summary with `GEMINI_API_KEY` set.
Select a different available model with `GEMINI_MODEL` or `--model`.

The `custom-gemini` program is the Wazuh Integrator entry point. Follow the
[lab setup](../../setup/README.md) for deployment and the
[defender design](../../docs/defender-design.md) for the decision and response flow.
