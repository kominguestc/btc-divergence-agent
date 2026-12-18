#!/usr/bin/env python3
"""Run both sides of the BTC Divergence Agent v2 candidate.

Upside (agent.py): failed breakout / RSI divergence / OI chase /
volume follow-through / funding / ETF breadth.
Downside (downside/downside.py): breakdown confirmation / divergence
candidate (dual RSI caliber) / capitulation test with three separate
evidences / follow-through / reclaim ladder.

Writes output/ (upside) and downside/output/ (downside), then a
combined summary at output/combined.md. Public data only, no keys.
"""
import os, subprocess, sys, datetime
HERE = os.path.dirname(os.path.abspath(__file__))
CST = datetime.timezone(datetime.timedelta(hours=8))

def run(script, cwd):
    r = subprocess.run([sys.executable, script], cwd=cwd, capture_output=True, text=True, timeout=180)
    print(r.stdout.strip() or r.stderr.strip()[-500:])
    return r.returncode == 0

ok_up = run(os.path.join(HERE, "agent.py"), HERE)
ok_dn = run(os.path.join(HERE, "downside", "downside.py"), os.path.join(HERE, "downside"))
ok_mine = run(os.path.join(HERE, "mining_context.py"), HERE)
now = datetime.datetime.now(CST).strftime("%Y-%m-%d %H:%M CST")
def head(path, n=14):
    try:
        return "\n".join(open(path).read().splitlines()[:n])
    except Exception as e:
        return f"(missing: {e})"
combined = f"""# BTC Divergence Agent v2 - combined run - {now}

Both sides ran on live public data. Read the two briefs together:
divergence and follow-through are judged separately on each side.

## Upside brief (agent.py)
{head(os.path.join(HERE,'output','brief.md'))}

## Downside brief (downside/downside.py)
{head(os.path.join(HERE,'downside','output','brief.md'))}

## Mining context (mining_context.py, separate evidence)
{head(os.path.join(HERE,'output','mining_brief.md'))}

Full outputs: output/brief.md, output/signals.json, output/chart.png,
downside/output/brief.md, downside/output/signals.json,
downside/output/chart.png, output/mining_brief.md,
output/mining_signals.json. Case history: CASES.md.
Public data only; not trading advice.
"""
open(os.path.join(HERE, "output", "combined.md"), "w").write(combined)
print("Wrote output/combined.md")
sys.exit(0 if (ok_up and ok_dn and ok_mine) else 1)
