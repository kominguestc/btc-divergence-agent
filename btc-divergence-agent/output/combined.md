# BTC Divergence Agent v2 - combined run - 2026-12-18 16:12 CST

Both sides ran on live public data. Read the two briefs together:
divergence and follow-through are judged separately on each side.

## Upside brief (agent.py)
# BTC Divergence Brief · 2026-12-18 16:12 CST

Price now **$44,796** (24h -0.64%). Public data only; not trading advice. Swing logic uses closed 1h candles only.

## Verdict
- Failed breakout confirmed: $46,493 broke $46,258 by $235, then closed back below within 0h.
- No classic RSI divergence: peak RSI 65.0 vs prior 67.4 (leg-max 66.6) - momentum confirmed the push; any failure is follow-through, not momentum.
- OI did not chase: 0.14% during the breakout window, 1.43% from peak to now - spot/short-covering bid, not new leveraged longs.
- Rejection volume matched breakout volume (1.85x) at 12-18 09:00 - supply met the breakout.
- Funding -0.0013%/8h (near-zero, no leveraged chase).
- ETF breadth (as of 2026-12-17 final (Farside snapshot 2026-12-18 16:11 CST; IBIT and FBTC both reported, all 12 funds reported)): Dec 17 final: net outflow -$89.4M, the sixth straight finalized outflow day (six-day total -$1,153.0M). Breadth is no longer zero on the buy side: BTC +$47.0M and MSBT +$2.6M bought, while GBTC -$62.1M led selling, with IBIT -$36.4M, FBTC -$33.0M and BITB -$7.5M also out; TBIT, BTCO, EZBC, BRRR, HODL and BTCW all reported 0.0. The outflow narrowed sharply versus Dec 16 (-$281.6M) because IBIT and FBTC redemptions shrank (IBIT -$120.8M to -$36.4M, FBTC -$137.9M to -$33.0M), but the group is still net selling and the streak extends. Price repair has no net ETF inflow confirmation yet; Dec 17 is a deceleration, not a turn to broad buying.

## Next trigger levels
- Reclaim **$46,493** (latest swing high) to negate the failed breakout.

## Downside brief (downside/downside.py)
# BTC 下跌侧简报（downside capitulation 模块）· 2026-12-18 16:12 CST

现价 **$44,794**（24h -0.65%）。公开数据，非投资建议。本简报由 v2 候选包的 downside 模块生成，与 agent.py 上涨侧简报配套阅读。

## 判定
- No bullish RSI divergence: trough RSI 41.3 vs prior 46.0 - momentum confirmed the new low.
- Volume: breakdown hour 1386 BTC = 1.28x the 72h median down-hour (1083 BTC). Climax: no.
- OI: 31,945 BTC latest, +3.37% over the breakdown window (pre-break 30,905); peak 31,970 (12-18 14:00) to latest -0.08%; -0.79% vs prior low is context only. Leverage adding through the break.
- Long/short (accounts): 2.22 latest vs 3.02 at prior low. Reset. Funding -0.0013%/8h (near-zero).
- Classification: partial flush. Evidences (kept separate): volume climax=False, OI flush=False, L/S-funding reset=True.
- Follow-through (separate from divergence): 0 new lows in 4h after the break hour, follow volume 0.49x break volume. Stalling so far - absorption possible, unconfirmed.

## 今晚与明天的触发线
- 否定破位：4h 收回 **$43,713**（被破的前低）上方。

## Mining context (mining_context.py, separate evidence)
# Mining context - 2026-12-18 16:12 CST

Separate context evidence for the BTC Divergence Agent. Mining
economics confirm or diverge from price on their own timescale;
they are never merged into the divergence/capitulation verdicts.

- Hashrate trend falling: 7d SMA 957 EH/s vs 30d 986 EH/s (-2.9%). Miner commitment not confirming price strength.
- Difficulty: epoch 43% complete, estimated adjustment -0.19% (early-epoch, low weight); previous retarget -7.18%.
- BTC hashprice (self-calculated): 0.0005 BTC/PH/s/day ($21 reference); fee share 1.0% of miner revenue over 144 blocks. Subsidy-dominated revenue; fee demand is not confirming.
- Luxor public snapshot (2026-12-18 00:16 CST (values as of 2026-12-14 18:00 UTC per source), https://hashrateindex.com/blog/hashrate-index-roundup-december-14-2026/): spot hashprice $21.82 /PH/s/day, forward curve noted in snapshot. Luxor data layer; live series above are mempool-derived.

Sources: mempool.space public API (hashrate/3m, difficulty-adjustment,
reward-stats/144, prices). Hashprice definition follows Luxor
Hashrate Index methodology (docs.luxor.tech/hashrateindex/hashprice);

Full outputs: output/brief.md, output/signals.json, output/chart.png,
downside/output/brief.md, downside/output/signals.json,
downside/output/chart.png, output/mining_brief.md,
output/mining_signals.json. Case history: CASES.md.
Public data only; not trading advice.
