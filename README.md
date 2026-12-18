# BTC Divergence Agent

A public-data divergence sentinel for BTC quant research. When price moves,
it checks with evidence whether momentum, leverage, volume and ETF breadth
confirmed the move — or diverged from it.

**Live demo:** https://kominguestc.github.io/btc-divergence-agent/
(recomputes the check in your browser from Binance + OKX public APIs,
closed candles only, packaged snapshot as fallback — no login, no keys)

**Run locally:**

```bash
python3 btc-divergence-agent/run_all.py
```

No API keys required. Dependencies: Python 3 standard library +
matplotlib (charts only).

**Chat agent:** `agentverse/` — Fetch.ai Agentverse variants
(mailbox + hosted), answering upside / downside / mining queries.

## Why this exists

Most divergence calls are vibes. This agent separates the signals that are
usually merged into one score — RSI divergence, follow-through failure,
OI flush, volume climax, funding reset, ETF breadth — and reports each on
its own evidence. "No divergence" is reported as a result, and a
divergence candidate with leverage still adding is flagged as a
false-signal zone, not a bottom.

Eight live cases (2026-12-13 to 2026-12-18) are logged in
`btc-divergence-agent/CASES.md`; four of them changed the code. Built for
Merry Shipmas (Fetch.ai challenge). First real user: the maintainer's own
BTC research workflow.

## Outputs

- `btc-divergence-agent/output/combined.md` — both sides + mining context in one page
- `btc-divergence-agent/output/brief.md`, `output/signals.json`, `output/chart.png` (upside)
- `btc-divergence-agent/downside/output/brief.md`, `downside/output/signals.json`,
  `downside/output/chart.png` (downside)
- `btc-divergence-agent/output/mining_brief.md`, `output/mining_signals.json` (mining context)

## Modules

Upside (`agent.py`):

| Module | Question it answers |
|---|---|
| Failed breakout | Did price break a swing high and close back below it within hours? |
| RSI divergence | Did momentum (Wilder RSI 14, 1h) make a lower high while price made a higher high? |
| OI confirmation | Did OKX open interest chase the move, or fade? |
| Volume follow-through | Did post-breakout up-volume persist, and how big was the rejection hour? |
| Funding regime | Near-zero funding = short-covering/spot bid, not leveraged chase |
| ETF breadth | Dated context file (`etf_context.json`): is ETF demand broad, or one fund carrying the week? |

Downside (`downside/downside.py`):

| Module | Question it answers |
|---|---|
| Breakdown | New low vs prior swing low; intraday break vs 4h-close confirmation reported separately, reclaims marked as failed confirmations |
| RSI divergence candidate | Dual caliber: trough-hour close RSI and strict in-leg RSI low must agree |
| Capitulation test | Three independent evidences, never merged: volume climax, OI flush (break window + peak window), long/short + funding reset |
| Follow-through | After the break hour, does selling continue on expanding volume or stall (absorption)? Kept apart from divergence |
| Reclaim ladder | 4h closes that negate or repair the break |

"No divergence" is reported as a result. The verdict is
evidence-weighted: a failed breakout with confirming RSI and fading
OI reads differently from a classic RSI-divergence top, and a
divergence candidate with leverage still adding is flagged as a
false-signal zone, not a bottom.

Mining context (`mining_context.py`, separate evidence, never merged
into the verdicts):

| Metric | Question it answers |
|---|---|
| Hashrate trend (7d vs 30d SMA) | Are miners committing capital behind the price move? |
| Difficulty adjustment estimate | Is the next retarget confirming expansion or miner switch-off? (weighted only past ~50% epoch progress) |
| BTC hashprice + fee share | Is miner revenue healthy (fees carrying) or subsidy-dominated with margin compression? |

Live mining series come from the mempool.space public API. The
hashprice definition follows Luxor Hashrate Index methodology; the
self-calculated value is not the Luxor index. Dated Luxor public
values live in `luxor_snapshot.json` with source URL and timestamp
(Luxor API access requires a Premium key).

## Data & honesty rules

- Binance spot 1h klines via `data-api.binance.vision` (public).
- OKX BTC-USDT-SWAP funding rate, open-interest history and
  long/short account ratio (public).
- ETF flows enter only as a dated context file with its source and
  as-of date printed in the brief; stale context is labeled, never
  silently fresh. Afternoon ETF snapshots are provisional until the
  largest fund (IBIT) reports.
- No trading, no strategy parameters, no keys, no personal data.
- Not financial advice. Levels are research triggers, not orders.

## License

MIT — see `LICENSE`.

## Maintainer

Maintained by [@kominguestc](https://github.com/kominguestc).
Issues and questions welcome — please include the case timestamp and
the output you got.
