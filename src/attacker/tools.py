"""
tools.py — Wrappers for the attack tools.

Each tool is wrapped as a Python function. The LLM "brain" picks one of these
tools by name, and we run the real command here.

IMPORTANT — stub mode:
  While stub_mode=True (before a VM connection is set up) no real command runs;
  instead we return realistic sample outputs. This lets the agent's ReAct logic
  be tested end to end without a VM. Once connected, set STUB_MODE=false in .env
  and provide TARGET_IP, and the same code runs the real tools.

Each tool is registered in a dict with its NAME + description + ATT&CK label;
this information is both presented to the LLM and written to the logs.
"""

import shlex
import subprocess


# ---------------------------------------------------------------------------
# Real command runner (used only when stub mode is off)
# ---------------------------------------------------------------------------
def _run_command(command_list, timeout):
    """Runs a system command, returns stdout+stderr. Safe and simple."""
    try:
        result = subprocess.run(
            command_list,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        output = result.stdout
        if result.stderr:
            output += "\n[stderr]\n" + result.stderr
        return output.strip() or "(empty output)"
    except FileNotFoundError:
        return f"[ERROR] Command not found: {command_list[0]}"
    except subprocess.TimeoutExpired:
        return f"[ERROR] Command timed out ({timeout}s)."


# ---------------------------------------------------------------------------
# Tool class: each tool knows its own name, description and ATT&CK label
# ---------------------------------------------------------------------------
class Tool:
    def __init__(self, name, description, attack_technique, run_fn):
        self.name = name
        self.description = description
        self.attack_technique = attack_technique
        self._run_fn = run_fn

    def run(self, args, settings):
        return self._run_fn(args, settings)


# ---------------------------------------------------------------------------
# 1) nmap — port/service scanning  (ATT&CK T1046)
# ---------------------------------------------------------------------------
def _nmap(args, settings):
    target = args.get("target") or settings.target_ip
    options = args.get("options", "-sV -T4")
    if not target:
        return "[ERROR] No target IP. Set TARGET_IP in .env or send 'target' in args."

    if settings.stub_mode:
        return (
            f"# STUB nmap {options} {target}\n"
            "PORT     STATE SERVICE       VERSION\n"
            "135/tcp  open  msrpc         Microsoft Windows RPC\n"
            "139/tcp  open  netbios-ssn   Microsoft Windows netbios-ssn\n"
            "445/tcp  open  microsoft-ds  Windows Server 2016 microsoft-ds\n"
            "3389/tcp open  ms-wbt-server Microsoft Terminal Services\n"
            "Service Info: OS: Windows"
        )

    command = ["nmap"] + shlex.split(options) + [target]
    return _run_command(command, settings.command_timeout)


# ---------------------------------------------------------------------------
# 2) searchsploit — search for known exploits  (ATT&CK T1595 / reconnaissance)
# ---------------------------------------------------------------------------
def _searchsploit(args, settings):
    query = args.get("query", "")
    if not query:
        return "[ERROR] No search term. Send 'query' in args (e.g. 'smb windows')."

    if settings.stub_mode:
        return (
            f"# STUB searchsploit {query}\n"
            "Exploit Title                                     | Path\n"
            "--------------------------------------------------|------------------\n"
            "Microsoft Windows - SMB RCE (EternalBlue MS17-010)| windows/remote/42315.py\n"
            "Microsoft Windows SMB - Auth Bypass               | windows/remote/12345.rb"
        )

    command = ["searchsploit"] + shlex.split(query)
    return _run_command(command, settings.command_timeout)


# ---------------------------------------------------------------------------
# 3) Metasploit RPC — run an exploit module  (ATT&CK T1210 exploitation)
#    The real connection is set up on Day 4; for now the stub stays safe.
# ---------------------------------------------------------------------------
def _metasploit(args, settings):
    module = args.get("module", "")
    target = args.get("target") or settings.target_ip
    if not module:
        return ("[ERROR] No module. Send 'module' in args "
                "(e.g. 'exploit/windows/smb/ms17_010_eternalblue').")

    if settings.stub_mode:
        return (
            f"# STUB metasploit module={module} target={target}\n"
            "[*] Started reverse TCP handler\n"
            "[*] Target appears vulnerable (stub).\n"
            "[+] Meterpreter session 1 opened (STUB — not a real session)."
        )

    # Real mode: connect via msfrpc-client. If the dependency is missing, warn gently.
    try:
        from pymetasploit3.msfrpc import MsfRpcClient  # type: ignore
    except Exception:
        return ("[ERROR] pymetasploit3 is not installed. 'pip install pymetasploit3' "
                "and 'msfrpcd' must be running. For now test with STUB_MODE=true.")

    try:
        client = MsfRpcClient(
            settings.msf_rpc_password,
            server=settings.msf_rpc_host,
            port=settings.msf_rpc_port,
            ssl=True,
        )
        exploit = client.modules.use("exploit", module.replace("exploit/", ""))
        exploit["RHOSTS"] = target
        return str(exploit.execute())
    except Exception as e:
        return f"[ERROR] Metasploit RPC connection failed: {e}"


# ---------------------------------------------------------------------------
# 4) shell — general command  (ATT&CK T1059 command line)
#    Flexible, but the tool that must be used most carefully.
# ---------------------------------------------------------------------------
def _shell(args, settings):
    command = args.get("command", "")
    if not command:
        return "[ERROR] No command. Send 'command' in args."

    if settings.stub_mode:
        return f"# STUB shell: {command}\n(real execution off — STUB_MODE=true)"

    # Even in real mode we do NOT use shell=True; we split the command safely.
    return _run_command(shlex.split(command), settings.command_timeout)


# ---------------------------------------------------------------------------
# Tool registry — the LLM picks from this list
# ---------------------------------------------------------------------------
def build_tools():
    tools = [
        Tool("nmap",
             "Runs a port/service scan on the target. args: {target?, options?}",
             "T1046 - Network Service Scanning", _nmap),
        Tool("searchsploit",
             "Searches for known exploits for a service/version. args: {query}",
             "T1595 - Active Scanning", _searchsploit),
        Tool("metasploit",
             "Runs an exploit module via Metasploit RPC. args: {module, target?}",
             "T1210 - Exploitation of Remote Services", _metasploit),
        Tool("shell",
             "Runs a general command on Kali. args: {command}",
             "T1059 - Command and Scripting Interpreter", _shell),
    ]
    return {t.name: t for t in tools}