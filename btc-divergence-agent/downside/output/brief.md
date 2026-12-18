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
- 第一修复：4h 收上 $45,130；框架修复 $45,649；更深修复 $46,693。
- 确认破位：20:00 / 24:00 的 4h 收在前低下方（当前状态：intraday only, 4h confirmation pending）。
- 投降出清确认：OI 单窗口急跌（模块线 -3%）+ 放量长下影 + L/S 明显回落，三者齐了才算投降底部证据。
- 宏观事件日（央行决议等）：预期内的结果不是新信息，偏离预期的票型/措辞才是；事件小时的 4h 收盘按同一触发线读。

## 证据表
| 模块 | 结果 |
|---|---|
| 破位 | 否 - 前低 $43,713 (12-17 04:00) -> 新低 $44,343 (12-18 10:00)，intraday only, 4h confirmation pending |
| RSI 看涨背离 | 无 - 前低 RSI 46.0 vs 新低 41.3 |
| 量能高潮 | 1.28x 72h 下跌小时中位量（1386 vs 1083 BTC） |
| OI | 窗口内 3.37%（破位前 30905 -> 最新 31945 BTC）；对前低 -0.79% 仅作背景 |
| 多空比/资金费 | L/S 2.22（前低 3.02），资金费 -0.0013%/8h |
| 分类 | partial flush |
| 跟进（与背离分开） | 破位后 4h 内新低 0 次，跟进量 0.49x |

来源：Binance 现货 1h（data-api.binance.vision）、OKX BTC-USDT-SWAP OI/多空比/资金费。RSI = Wilder 14（1h 收盘）。央行动态预期为 2026-12-16 公开周前瞻的 Reuters 调查口径，非官方承诺。
