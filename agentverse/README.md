# BTC Divergence Agent — Agentverse profile copy

Paste into the Agentverse profile (README/description/keywords
drive ASI:One discovery — write in the words a BTC user types).

- **Handle (≤20 chars):** `btc-divergence`
- **Name:** BTC Divergence Agent
- **Description:** Ask whether a BTC move is confirmed or
  diverging. Runs a live check on public data: failed breakouts,
  RSI divergence (close + leg-max calibers), open-interest
  confirmation, volume follow-through vs rejection, funding,
  ETF breadth and mining context — each judged separately.
- **Keywords:** bitcoin, BTC, divergence, breakout, RSI, open
  interest, funding rate, ETF flows, trading, quant, market
  analysis, crypto, mining, hashrate

## Example prompts

- Is this BTC move confirmed or diverging? Run a live divergence check.
- Did BTC momentum confirm this breakout?
- Check BTC leverage and volume follow-through right now.

## What it does

When price moves, did momentum, leverage, volume and ETF breadth
confirm it — or diverge? The agent fetches Binance 1h klines and
OKX open interest/funding (public, no keys), plus mempool.space
mining context, and replies with an evidence-separated verdict.
Divergence and follow-through are judged separately because they
fail separately. Eight live cases (Dec 13–18, 2026) are logged in
the repo; four changed the code. "No divergence" is reported as a
result. Not financial advice.

## Run / test

    pip install "uagents>=0.25.5"
    AGENT_SEED=<private stable seed> python3 btc_divergence_agent.py

Shipmas starter path: clone
https://github.com/nerdconf/shipmas-starter and drop this logic
into `fetch-agent/` (AGENT_MAILBOX=true). Hosted variant:
`btc_divergence_agent_hosted.py` (no Agent()/run() — platform
provides `agent`).

Repo: https://github.com/kominguestc/btc-divergence-agent
