# tests/


Unit and integration tests.

The agent logic can be tested end to end in STUB mode (no real tool or VM needed):

pip install pytest
pytest

test_attacker.py covers the tool registry, the stub tool outputs, JSON extraction from the LLM reply, and the settings/config behaviour.