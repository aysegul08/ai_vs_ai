"""
main.py — Entry point that starts the attack agent.

Run:
    python -m src.attacker.main
    python -m src.attacker.main --task "Find and exploit the SMB service on the target"
    python -m src.attacker.main --target 192.168.56.20   # real VM IP

Security: this agent must ONLY be run on an isolated, authorized lab network.
"""

import argparse

from .agent import AttackAgent
from .config import load_settings


def main():
    parser = argparse.ArgumentParser(description="AI vs AI — Attack agent (Kali)")
    parser.add_argument("--task", default="Discover the target machine, find open "
                        "services, search for vulnerabilities and gain access with a "
                        "suitable exploit.",
                        help="High-level task to give the agent.")
    parser.add_argument("--target", default=None,
                        help="Target IP (falls back to TARGET_IP in .env).")
    parser.add_argument("--real", action="store_true",
                        help="Disables stub mode; runs real tools (when a VM is connected).")
    args = parser.parse_args()

    settings = load_settings()
    if args.target:
        settings.target_ip = args.target
    if args.real:
        settings.stub_mode = False

    # In real mode a target IP is required — so no accidental attack on nothing.
    if not settings.stub_mode and not settings.target_ip:
        print("[ERROR] In real mode TARGET_IP is required (--target or .env).")
        return

    agent = AttackAgent(settings)
    agent.run(args.task)


if __name__ == "__main__":
    main()