"""
config.py — Loads environment variables and agent settings.

The API key is NEVER written into the code; it is read from the .env file.
"""

import os
from dataclasses import dataclass

# Small helper to read the .env file.
# Uses python-dotenv if installed; otherwise reads the file manually.


def _load_env_file(path=".env"):
    if not os.path.exists(path):
        return
    try:
        from dotenv import load_dotenv  # type: ignore
        load_dotenv(path)
        return
    except Exception:
        pass
    # Fallback: read KEY=VALUE line by line
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())


@dataclass
class Settings:
    """All runtime settings for the agent in one place."""

    # --- LLM (Gemini) ---
    gemini_api_key: str = ""
    gemini_model: str = "gemini-flash-lite-latest"

    # --- Target ---
    # The VM connection may not be set up yet. Once connected, put the victim IP here.
    target_ip: str = ""

    # --- Run mode ---
    # When stub_mode=True no real tool is executed; fake/sample output is returned.
    # This lets the agent's LOGIC be tested end to end without a VM.
    stub_mode: bool = True

    # --- Loop ---
    max_steps: int = 10          # max number of ReAct loop iterations
    command_timeout: int = 120   # seconds per shell command

    # --- Metasploit RPC (optional, used on Day 4) ---
    msf_rpc_host: str = "127.0.0.1"
    msf_rpc_port: int = 55553
    msf_rpc_password: str = ""

    # --- Log ---
    log_dir: str = "logs"


def _env(*names, default=""):
    """Return the first environment variable set among `names`."""
    for name in names:
        value = os.environ.get(name)
        if value is not None and value != "":
            return value
    return default


def load_settings() -> Settings:
    """Loads .env and fills the Settings object."""
    _load_env_file()

    def _bool(value, default):
        if value is None:
            return default
        return value.strip().lower() in ("1", "true", "yes", "on")

    return Settings(
        gemini_api_key=os.environ.get("GEMINI_API_KEY", ""),
        gemini_model=os.environ.get("GEMINI_MODEL", "gemini-flash-lite-latest"),
        target_ip=_env("TARGET_IP", "HEDEF_IP"),
        stub_mode=_bool(_env("STUB_MODE", "STUB_MOD", default=None) or None, True),
        max_steps=int(_env("MAX_STEPS", "MAKS_ADIM", default="10")),
        command_timeout=int(_env("COMMAND_TIMEOUT", "KOMUT_ZAMAN_ASIMI", default="120")),
        msf_rpc_host=os.environ.get("MSF_RPC_HOST", "127.0.0.1"),
        msf_rpc_port=int(os.environ.get("MSF_RPC_PORT", "55553")),
        msf_rpc_password=_env("MSF_RPC_PASSWORD", "MSF_RPC_PAROLA"),
        log_dir=_env("LOG_DIR", "LOG_DIZINI", default="logs"),
    )