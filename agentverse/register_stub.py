#!/usr/bin/env python3
"""Print the agent address + canonical Agentverse profile URL.

Address derivation is local (seed -> identity); no network, no
registration side effects. Actual registration = run agent.py,
open the Agent Inspector URL it prints, Connect -> Mailbox with
Chat Protocol enabled, then fill the Agentverse profile at once
(indexing to ASI:One takes 8-24h).

The seed is read from .env / AGENT_SEED and is never printed.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def load_dotenv():
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    try:
        for line in open(path):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
    except FileNotFoundError:
        pass


def main():
    load_dotenv()
    seed = os.environ.get("AGENT_SEED")
    if not seed:
        print("AGENT_SEED missing. Generate one and put it in .env:")
        print('  python3 -c "import secrets; print(secrets.token_hex(24))"')
        return 1
    from uagents.crypto import Identity
    address = Identity.from_seed(seed, 0).address
    print("BTC Divergence Agent - registration card")
    print(f"  address : {address}")
    print(f"  profile : https://agentverse.ai/agents/details/{address}/profile")
    print(f"  asi1    : https://asi1.ai/ai/{address}")
    print(f"  mailbox : {os.environ.get('AGENT_MAILBOX', 'true')}")
    print(f"  telemetry keys set: MS_PROJECT_ID={'yes' if os.environ.get('MS_PROJECT_ID') else 'no'}, "
          f"MS_INGEST_KEY={'yes' if os.environ.get('MS_INGEST_KEY') else 'no'}")
    print("Next: python3 agent.py -> open Agent Inspector -> Connect -> Mailbox")
    print("      -> fill profile README/description/keywords (see PROFILE.md)")
    print("      -> test in ASI:One with the direct address while the handle indexes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
