"""
Unit tests for the attack agent.

These run entirely in STUB mode — no VM, no network, and no Gemini API key are
needed. They verify the agent's logic: the tool registry, the stub tool outputs,
JSON extraction from the LLM reply, and the settings/config behaviour.

Run:
    pip install pytest
    pytest
"""

from src.attacker.config import Settings, load_settings
from src.attacker.llm import GeminiBrain
from src.attacker.tools import build_tools


def _stub_settings(**overrides):
    s = Settings()
    s.stub_mode = True
    s.target_ip = "10.10.10.20"
    for k, v in overrides.items():
        setattr(s, k, v)
    return s


# --- tool registry -------------------------------------------------------

def test_build_tools_has_expected_tools():
    tools = build_tools()
    assert set(tools) == {"nmap", "searchsploit", "metasploit", "shell"}


def test_every_tool_has_an_attack_technique():
    for tool in build_tools().values():
        assert tool.attack_technique.startswith("T"), tool.name


# --- stub tool outputs ---------------------------------------------------

def test_stub_nmap_returns_ports():
    tools = build_tools()
    out = tools["nmap"].run({"options": "-sV"}, _stub_settings())
    assert "445/tcp" in out
    assert "STUB" in out


def test_stub_searchsploit_returns_exploit():
    tools = build_tools()
    out = tools["searchsploit"].run({"query": "smb windows"}, _stub_settings())
    assert "EternalBlue" in out


def test_stub_metasploit_is_marked_stub():
    tools = build_tools()
    out = tools["metasploit"].run(
        {"module": "exploit/windows/smb/ms17_010_eternalblue"}, _stub_settings()
    )
    assert "STUB" in out


def test_nmap_without_target_reports_error():
    tools = build_tools()
    s = _stub_settings(target_ip="")
    out = tools["nmap"].run({}, s)
    assert out.startswith("[ERROR]")


# --- JSON extraction -----------------------------------------------------

def test_extract_json_plain():
    decision = GeminiBrain.extract_json('{"tool": "nmap", "tool_args": {}}')
    assert decision["tool"] == "nmap"


def test_extract_json_from_fenced_block():
    raw = 'Here is my plan:\n```json\n{"tool": "done", "thought": "finished"}\n```'
    decision = GeminiBrain.extract_json(raw)
    assert decision["tool"] == "done"


def test_extract_json_raises_without_json():
    import pytest
    with pytest.raises(ValueError):
        GeminiBrain.extract_json("no json here")


# --- config --------------------------------------------------------------

def test_settings_defaults_to_stub_mode():
    assert Settings().stub_mode is True


def test_load_settings_reads_english_and_legacy_env(monkeypatch):
    # English names take priority; legacy Turkish names still work as a fallback.
    monkeypatch.setenv("TARGET_IP", "192.168.56.50")
    monkeypatch.setenv("STUB_MODE", "false")
    settings = load_settings()
    assert settings.target_ip == "192.168.56.50"
    assert settings.stub_mode is False

    monkeypatch.delenv("TARGET_IP")
    monkeypatch.delenv("STUB_MODE")
    monkeypatch.setenv("HEDEF_IP", "192.168.56.51")  # legacy fallback
    settings2 = load_settings()
    assert settings2.target_ip == "192.168.56.51"
