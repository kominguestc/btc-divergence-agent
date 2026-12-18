#!/usr/bin/env python3
"""BTC Divergence Agent (MVP).

Public-data only. No API keys, no trading, no strategy parameters.
Reads Binance spot 1h klines (data-api.binance.vision), OKX swap
funding / open interest, and a dated ETF-context file, then writes
a divergence brief (Markdown + JSON + chart).

What it checks, and what it does NOT claim:
  1. Failed breakout  - price breaks a prior swing high, then closes
                        back below it within a few hours.
  2. RSI divergence   - swing-high price vs swing-high RSI (Wilder 14).
  3. OI confirmation  - did open interest chase the breakout, or fade?
  4. Volume follow-through - post-breakout up-volume vs rejection volume.
  5. Funding regime   - near-zero funding = no leveraged chase.
  6. ETF breadth      - dated context only; stale until refreshed.

A module saying "no divergence" is a result, not a failure. The brief
separates evidence strength instead of forcing one signal.
"""
import datetime
import json
import os
import urllib.request

CST = datetime.timezone(datetime.timedelta(hours=8))
HERE = os.path.dirname(os.path.abspath(__file__))


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read())


def ts_cst(ms):
    return datetime.datetime.fromtimestamp(ms / 1000, CST).strftime("%m-%d %H:%M")


def rsi_series(closes, n=14):
    out = [None] * len(closes)
    gains, losses = [0.0], [0.0]
    for i in range(1, len(closes)):
        d = closes[i] - closes[i - 1]
        gains.append(max(d, 0.0))
        losses.append(max(-d, 0.0))
    ag = sum(gains[1:n + 1]) / n
    al = sum(losses[1:n + 1]) / n
    out[n] = 100 - 100 / (1 + ag / al) if al else 100.0
    for i in range(n + 1, len(closes)):
        ag = (ag * (n - 1) + gains[i]) / n
        al = (al * (n - 1) + losses[i]) / n
        out[i] = 100 - 100 / (1 + ag / al) if al else 100.0
    return out


def main():
    klines = get("https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1h&limit=200")
    oi_hist = get("https://www.okx.com/api/v5/rubik/stat/contracts/open-interest-history?instId=BTC-USDT-SWAP&period=1H&limit=72")["data"]
    funding = get("https://www.okx.com/api/v5/public/funding-rate?instId=BTC-USDT-SWAP")["data"][0]
    ticker = get("https://data-api.binance.vision/api/v3/ticker/24hr?symbol=BTCUSDT")

    rows = [{
        "t": int(r[0]), "o": float(r[1]), "h": float(r[2]), "l": float(r[3]),
        "c": float(r[4]), "v": float(r[5]),
    } for r in klines]
    rsi = rsi_series([r["c"] for r in rows])
    for i, r in enumerate(rows):
        r["rsi"] = rsi[i]

    oi_by_t = {int(d[0]): float(d[2]) for d in oi_hist}  # BTC-denominated OI
    for r in rows:
        r["oi"] = oi_by_t.get(r["t"])

    # Drop the still-forming current-hour candle from all swing/RSI/volume
    # logic: an incomplete candle can fake a swing close and a volume
    # collapse. Live price comes from the ticker instead.
    hour_start_ms = int(datetime.datetime.now(CST).replace(
        minute=0, second=0, microsecond=0).timestamp() * 1000)
    if rows and rows[-1]["t"] >= hour_start_ms:
        rows = rows[:-1]

    # --- swing highs: latest breakout attempt = highest high of last 30h.
    # Prior swing = highest high in the 30h before the peak that was followed
    # by a real pullback (>=0.8% below that high) before the peak. The
    # pullback condition keeps an older higher high from a previous leg
    # (e.g. three days ago) from swallowing the local swing being broken. ---
    peak = max(rows[-30:], key=lambda r: r["h"])
    peak_i = rows.index(peak)
    candidates = sorted(
        [r for r in rows if peak["t"] - 30 * 3600_000 <= r["t"] < peak["t"] - 3 * 3600_000],
        key=lambda r: r["h"], reverse=True)
    prior_peak = None
    for cand in candidates:
        between = [r for r in rows if cand["t"] < r["t"] < peak["t"]]
        if between and min(r["l"] for r in between) <= cand["h"] * 0.992:
            prior_peak = cand
            break
    after = rows[peak_i:]

    # --- 1. failed breakout ---
    fb = {"detected": False}
    if prior_peak:
        breach = peak["h"] - prior_peak["h"]
        close_back = next((r for r in after if r["c"] < prior_peak["h"]), None)
        hours_back = (close_back["t"] - peak["t"]) / 3600_000 if close_back else None
        fb = {
            "detected": bool(breach > 0 and close_back and hours_back <= 12),
            "prior_high": prior_peak["h"], "prior_high_time": ts_cst(prior_peak["t"]),
            "new_high": peak["h"], "new_high_time": ts_cst(peak["t"]),
            "breach_usd": round(breach), "breach_pct": round(breach / prior_peak["h"] * 100, 2),
            "close_back_time": ts_cst(close_back["t"]) if close_back else None,
            "hours_to_close_back": hours_back,
        }

    # --- 2. RSI divergence, two calibers kept separate ---
    # Close basis: the new-high hour must CLOSE above the prior swing close
    # while its RSI prints lower. Leg-max basis: highest RSI anywhere in
    # the push leg vs the prior swing RSI. An intraday higher high that
    # closes back below the prior swing is a failed breakout, not a
    # confirmed divergence; it is reported as "momentum did not confirm
    # the intraday push" instead of forcing either label.
    rsi_div = {"detected": False}
    if prior_peak and prior_peak["rsi"] and peak["rsi"]:
        leg = [r for r in rows if prior_peak["t"] < r["t"] <= peak["t"] and r["rsi"]]
        leg_max_rsi = max((r["rsi"] for r in leg), default=None)
        close_basis = bool(peak["c"] > prior_peak["c"] and peak["rsi"] < prior_peak["rsi"] - 3)
        rsi_div = {
            "detected": close_basis,
            "caliber": "close basis (new-high hour close vs prior swing close)",
            "prior_close": prior_peak["c"], "prior_rsi": round(prior_peak["rsi"], 1),
            "peak_close": peak["c"], "peak_rsi": round(peak["rsi"], 1),
            "peak_close_time": ts_cst(peak["t"]),
            "leg_max_rsi": round(leg_max_rsi, 1) if leg_max_rsi else None,
            "intraday_high_above_prior": bool(peak["h"] > prior_peak["h"]),
            "closed_above_prior": bool(peak["c"] > prior_peak["c"]),
        }

    # --- 3. OI confirmation during breakout window ---
    oi_sig = {}
    oi_points = [(r["t"], r["oi"]) for r in rows if r["oi"]]
    if oi_points and prior_peak:
        oi_at_prior = min(oi_points, key=lambda p: abs(p[0] - prior_peak["t"]))[1]
        oi_at_peak = min(oi_points, key=lambda p: abs(p[0] - peak["t"]))[1]
        oi_latest = oi_points[-1][1]
        oi_sig = {
            "oi_at_prior_high_btc": round(oi_at_prior),
            "oi_at_new_high_btc": round(oi_at_peak),
            "change_during_breakout_pct": round((oi_at_peak / oi_at_prior - 1) * 100, 2),
            "oi_latest_btc": round(oi_latest),
            "change_peak_to_latest_pct": round((oi_latest / oi_at_peak - 1) * 100, 2),
            "chased": bool(oi_at_peak > oi_at_prior * 1.02),
        }

    # --- 4. volume follow-through vs rejection ---
    vol_sig = {}
    if after:
        breakout_vol = peak["v"]
        follow = after[1:5]
        rejection = max(after, key=lambda r: r["v"] if r["c"] < r["o"] else 0)
        vol_sig = {
            "breakout_hour_vol_btc": round(breakout_vol),
            "follow_through_avg_vol_btc": round(sum(r["v"] for r in follow) / len(follow)) if follow else None,
            "rejection_hour": ts_cst(rejection["t"]),
            "rejection_vol_btc": round(rejection["v"]),
            "rejection_vs_breakout": round(rejection["v"] / breakout_vol, 2) if breakout_vol else None,
        }

    # --- 5. funding ---
    fr = float(funding["fundingRate"]) * 100
    funding_sig = {
        "funding_pct_per_8h": round(fr, 4),
        "annualized_pct": round(fr * 3 * 365, 1),
        "regime": "near-zero, no leveraged chase" if abs(fr) < 0.01 else ("longs paying" if fr > 0 else "shorts paying"),
    }

    # --- 6. ETF breadth context (dated, may be stale) ---
    etf = {}
    etf_path = os.path.join(HERE, "etf_context.json")
    if os.path.exists(etf_path):
        etf = json.load(open(etf_path))

    last = rows[-1]
    day_low = min(r["l"] for r in rows[-24:])
    live_price = float(ticker["lastPrice"])
    round_resistance = (int(live_price // 1000) + 1) * 1000
    levels = {
        "reclaim_to_negate_failure": peak["h"],
        "hold_above_4h": prior_peak["h"] if prior_peak else None,
        "intraday_low_24h": day_low,
        "round_resistance_above": round_resistance,
    }

    signals = {
        "generated_at_cst": datetime.datetime.now(CST).strftime("%Y-%m-%d %H:%M CST"),
        "price_now": live_price, "price_24h_change_pct": float(ticker["priceChangePercent"]),
        "failed_breakout": fb, "rsi_divergence": rsi_div,
        "oi_confirmation": oi_sig, "volume": vol_sig,
        "funding": funding_sig, "etf_breadth": etf, "next_levels": levels,
    }

    # --- verdict: evidence-weighted, no forced signal ---
    points = []
    if fb["detected"]:
        points.append(f"Failed breakout confirmed: ${fb['new_high']:,.0f} broke ${fb['prior_high']:,.0f} by ${fb['breach_usd']}, then closed back below within {fb['hours_to_close_back']:.0f}h.")
    if rsi_div.get("detected"):
        points.append(f"RSI bearish divergence on the close basis: new-high hour closed ${rsi_div['peak_close']:,.0f} above the prior swing close ${rsi_div['prior_close']:,.0f} with RSI {rsi_div['peak_rsi']} vs prior {rsi_div['prior_rsi']}.")
    elif rsi_div.get("intraday_high_above_prior") and not rsi_div.get("closed_above_prior"):
        points.append(f"No confirmed RSI divergence: the push made an intraday higher high but closed back below the prior swing close (${rsi_div['peak_close']:,.0f} vs ${rsi_div['prior_close']:,.0f}), so the close-basis test cannot confirm. Momentum did not confirm the intraday push either: RSI at the high hour was {rsi_div['peak_rsi']} vs prior swing {rsi_div['prior_rsi']} (leg-max {rsi_div['leg_max_rsi']}). Divergence and follow-through stay separate verdicts.")
    elif rsi_div:
        points.append(f"No classic RSI divergence: peak RSI {rsi_div.get('peak_rsi')} vs prior {rsi_div.get('prior_rsi')} (leg-max {rsi_div.get('leg_max_rsi')}) - momentum confirmed the push; any failure is follow-through, not momentum.")
    if oi_sig and not oi_sig["chased"]:
        points.append(f"OI did not chase: {oi_sig['change_during_breakout_pct']}% during the breakout window, {oi_sig['change_peak_to_latest_pct']}% from peak to now - spot/short-covering bid, not new leveraged longs.")
    if vol_sig.get("rejection_vs_breakout", 0) >= 0.8:
        points.append(f"Rejection volume matched breakout volume ({vol_sig['rejection_vs_breakout']}x) at {vol_sig['rejection_hour']} - supply met the breakout.")
    points.append(f"Funding {funding_sig['funding_pct_per_8h']}%/8h ({funding_sig['regime']}).")
    if etf:
        points.append(f"ETF breadth (as of {etf.get('as_of')}): {etf.get('breadth_note')}")
    signals["verdict_points"] = points

    out = os.path.join(HERE, "output")
    os.makedirs(out, exist_ok=True)
    json.dump(signals, open(os.path.join(out, "signals.json"), "w"), indent=2, ensure_ascii=False)

    brief = f"""# BTC Divergence Brief · {signals['generated_at_cst']}

Price now **${live_price:,.0f}** (24h {signals['price_24h_change_pct']:+.2f}%). Public data only; not trading advice. Swing logic uses closed 1h candles only.

## Verdict
""" + "\n".join(f"- {p}" for p in points) + f"""

## Next trigger levels
- Reclaim **${levels['reclaim_to_negate_failure']:,.0f}** (latest swing high) to negate the failed breakout.
- A 4h close holding above **${levels['hold_above_4h']:,.0f}** (prior swing high) is the minimum repair.
- Resistance above: ${levels['round_resistance_above']:,.0f} round number. Support reference: 24h low ${levels['intraday_low_24h']:,.0f}.
- ETF: the next per-fund print answers whether institutions chased the reclaim (IBIT resumption is the breadth test); afternoon snapshots stay provisional until IBIT reports.

## Evidence table
| Module | Result |
|---|---|
| Failed breakout | {'YES' if fb['detected'] else 'no'} - ${fb.get('prior_high',0):,.0f} ({fb.get('prior_high_time')}) -> ${fb.get('new_high',0):,.0f} ({fb.get('new_high_time')}), close back {fb.get('close_back_time')} |
| RSI divergence | {'YES' if rsi_div.get('detected') else 'no'} - prior RSI {rsi_div.get('prior_rsi')} vs peak {rsi_div.get('peak_rsi')} |
| OI confirmation | {'chased' if oi_sig.get('chased') else 'did not chase'} - {oi_sig.get('change_during_breakout_pct')}% during breakout |
| Volume | rejection {vol_sig.get('rejection_vs_breakout')}x breakout volume ({vol_sig.get('rejection_hour')}) |
| Funding | {funding_sig['funding_pct_per_8h']}%/8h, {funding_sig['regime']} |
| ETF breadth | as of {etf.get('as_of','n/a')} - {etf.get('breadth_note','')} |

Sources: Binance spot 1h (data-api.binance.vision), OKX BTC-USDT-SWAP funding/OI, ETF context file dated {etf.get('as_of','n/a')} (Farside per-fund table; provisional rows labeled provisional until IBIT/FBTC report). RSI = Wilder 14 on 1h closes.
"""
    open(os.path.join(out, "brief.md"), "w").write(brief)

    # --- chart ---
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plot_rows = rows[-60:]
    xs = [datetime.datetime.fromtimestamp(r["t"] / 1000, CST) for r in plot_rows]
    fig, axes = plt.subplots(3, 1, figsize=(11, 7), sharex=True,
                             gridspec_kw={"height_ratios": [3, 1, 1], "hspace": 0.08})
    ax = axes[0]
    ax.plot(xs, [r["c"] for r in plot_rows], color="#f7931a", lw=1.6)
    ax.fill_between(xs, [r["l"] for r in plot_rows], [r["h"] for r in plot_rows], color="#f7931a", alpha=0.15)
    if prior_peak:
        ax.axhline(prior_peak["h"], color="#888", ls="--", lw=1)
        ax.annotate(f"prior high ${prior_peak['h']:,.0f}", (xs[0], prior_peak["h"]), fontsize=8, color="#555")
    ax.axhline(peak["h"], color="#c0392b", ls="--", lw=1)
    ax.annotate(f"breakout ${peak['h']:,.0f} -> " + ("rejected" if fb.get("detected") else "not rejected yet"), (datetime.datetime.fromtimestamp(peak["t"] / 1000, CST), peak["h"]),
                fontsize=9, color="#c0392b", xytext=(-150, -16), textcoords="offset points")
    ax.set_ylabel("BTCUSDT 1h")
    fb_txt = "failed breakout" if fb.get("detected") else "breakout not rejected yet"
    rsi_txt = "RSI divergence" if rsi_div.get("detected") else "no RSI divergence"
    oi_txt = "OI chased" if (oi_sig and oi_sig.get("chased")) else "OI did not chase"
    ax.set_title(f"BTC Divergence Agent - {signals['generated_at_cst']} - {fb_txt}, {rsi_txt}, {oi_txt}")
    axes[1].plot(xs, [r["rsi"] for r in plot_rows], color="#2471a3", lw=1.4)
    axes[1].axhline(70, color="#bbb", ls=":"); axes[1].axhline(30, color="#bbb", ls=":")
    axes[1].set_ylabel("RSI 14 (1h)")
    oi_xs = [x for x, r in zip(xs, plot_rows) if r["oi"]]
    oi_ys = [r["oi"] / 1000 for r in plot_rows if r["oi"]]
    axes[2].plot(oi_xs, oi_ys, color="#1e8449", lw=1.4)
    axes[2].set_ylabel("OKX OI (k BTC)")
    for a in axes:
        a.grid(alpha=0.25)
    fig.autofmt_xdate()
    fig.savefig(os.path.join(out, "chart.png"), dpi=150, bbox_inches="tight")
    print(brief)
    print("Wrote output/signals.json, output/brief.md, output/chart.png")


if __name__ == "__main__":
    main()
