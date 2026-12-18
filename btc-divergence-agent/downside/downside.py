#!/usr/bin/env python3
"""BTC Divergence Agent - downside capitulation module (v2 candidate).

Mirror of the upside failed-breakout module, for breakdowns. Public data
only, no keys, no trading. It separates three things the Dec 15 evening
run conflated:

  1. Breakdown        - price breaks a prior swing low; intraday vs 4h
                        close confirmation are reported separately.
  2. Bullish RSI divergence (downside) - new price low, higher RSI low.
                        A candidate is not a confirmation.
  3. Capitulation test - three independent evidences, never merged:
       a. sell-volume climax (down-hour volume vs trailing median)
       b. OI flush (open interest falling through the break) vs
          leverage-adding (OI rising through the break)
       c. long/short + funding reset
     Classes: capitulation flush / partial flush / leverage-adding
     breakdown / orderly drift.
  4. Downside follow-through - after the breakdown hour, does selling
     continue on expanding volume, or stall (absorption)? Kept apart
     from divergence, per the Dec 13 lesson: divergence and
     follow-through failure are different signals.
  5. Reclaim ladder   - 4h closes that negate or repair the break.

Writes output/signals.json, output/brief.md, output/chart.png next to
this file. Original agent.py is untouched; merge is the user's call.
"""
import datetime
import json
import os
import statistics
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
    ls_hist = get("https://www.okx.com/api/v5/rubik/stat/contracts/long-short-account-ratio?ccy=BTC&period=1H&limit=72")["data"]
    funding = get("https://www.okx.com/api/v5/public/funding-rate?instId=BTC-USDT-SWAP")["data"][0]
    ticker = get("https://data-api.binance.vision/api/v3/ticker/24hr?symbol=BTCUSDT")

    rows = [{"t": int(r[0]), "o": float(r[1]), "h": float(r[2]), "l": float(r[3]),
             "c": float(r[4]), "v": float(r[5])} for r in klines]
    rsi = rsi_series([r["c"] for r in rows])
    for i, r in enumerate(rows):
        r["rsi"] = rsi[i]
    oi_by_t = {int(d[0]): float(d[2]) for d in oi_hist}
    ls_by_t = {int(d[0]): float(d[1]) for d in ls_hist}
    for r in rows:
        r["oi"] = oi_by_t.get(r["t"])
        r["ls"] = ls_by_t.get(r["t"])

    # --- swing lows: trough = lowest low of last 30h. Prior trough =
    # lowest low in the 30h before it that was followed by a real bounce
    # (>=0.8% above that low) before the trough. Mirror of the upside
    # swing-high logic in agent.py. ---
    trough = min(rows[-30:], key=lambda r: r["l"])
    trough_i = rows.index(trough)
    candidates = sorted(
        [r for r in rows if trough["t"] - 30 * 3600_000 <= r["t"] < trough["t"] - 3 * 3600_000],
        key=lambda r: r["l"])
    prior_trough = None
    for cand in candidates:
        between = [r for r in rows if cand["t"] < r["t"] < trough["t"]]
        if between and max(r["h"] for r in between) >= cand["l"] * 1.008:
            prior_trough = cand
            break
    after = rows[trough_i:]

    # --- 1. breakdown: intraday vs 4h-close confirmation ---
    bd = {"detected": False}
    if prior_trough:
        breach = prior_trough["l"] - trough["l"]
        # 4h closes on CST boundaries (00/04/08/12/16/20): aggregate 1h rows.
        closes_4h = {}
        for r in rows:
            dt = datetime.datetime.fromtimestamp(r["t"] / 1000, CST)
            key = dt.replace(minute=0, second=0, microsecond=0)
            key = key.replace(hour=(key.hour // 4) * 4)
            closes_4h[key] = r["c"]  # last 1h close in bucket = 4h close
        # Confirmation = first fully-closed 4h bucket ending after the
        # prior trough whose close is below the prior low. (The Dec 17
        # overnight run showed why: the break of the prior low was
        # confirmed by the 24:00 close hours before the final trough,
        # and the trough bucket itself closed back above the low - a
        # trough-anchored scan missed the confirmation entirely.)
        # Reclaim is reported separately: a confirmed break whose
        # latest closed 4h is back above the low is a failed
        # confirmation, not an unconfirmed break.
        now_cst = datetime.datetime.now(CST)
        closed_buckets = [(k + datetime.timedelta(hours=4), closes_4h[k])
                          for k in sorted(closes_4h)
                          if k + datetime.timedelta(hours=4) <= now_cst]
        confirmed_4h = None
        for end, close in closed_buckets:
            if end > datetime.datetime.fromtimestamp(prior_trough["t"] / 1000, CST) and close < prior_trough["l"]:
                confirmed_4h = end.strftime("%m-%d %H:%M")
                break
        latest_closed = closed_buckets[-1] if closed_buckets else (None, None)
        reclaimed = bool(confirmed_4h and latest_closed[1] is not None
                         and latest_closed[1] > prior_trough["l"])
        if confirmed_4h and reclaimed:
            status = "4h-confirmed, then reclaimed by latest closed 4h (failed confirmation)"
        elif confirmed_4h:
            status = "4h-confirmed"
        else:
            status = "intraday only, 4h confirmation pending"
        bd = {
            "detected": bool(breach > 0),
            "prior_low": prior_trough["l"], "prior_low_time": ts_cst(prior_trough["t"]),
            "new_low": trough["l"], "new_low_time": ts_cst(trough["t"]),
            "breach_usd": round(breach), "breach_pct": round(breach / prior_trough["l"] * 100, 2),
            "confirmed_4h_close_below_prior_low_at": confirmed_4h,
            "latest_closed_4h_close": latest_closed[1],
            "latest_closed_4h_end": latest_closed[0].strftime("%m-%d %H:%M") if latest_closed[0] else None,
            "reclaimed_after_confirmation": reclaimed,
            "confirmation_status": status,
        }

    # --- 2. bullish RSI divergence (downside), swing-low basis:
    # lower price low + higher RSI at the trough hour. ---
    rsi_div = {"detected": False}
    if prior_trough and prior_trough["rsi"] and trough["rsi"]:
        # Two RSI bases, kept apart (Dec 17 overnight lesson): RSI at
        # the trough hour's close is flattered when that hour is a
        # rebound hour; the RSI low printed during the leg is the
        # stricter momentum read. Report both; the candidate flag
        # requires the strict basis too.
        leg = [r for r in rows if prior_trough["t"] < r["t"] <= trough["t"] and r["rsi"]]
        rsi_low_row = min(leg, key=lambda r: r["rsi"]) if leg else trough
        close_basis = bool(trough["l"] < prior_trough["l"] and trough["rsi"] > prior_trough["rsi"] + 3)
        strict_basis = bool(trough["l"] < prior_trough["l"] and rsi_low_row["rsi"] > prior_trough["rsi"] + 3)
        rsi_div = {
            "candidate": strict_basis,
            "candidate_close_basis_only": bool(close_basis and not strict_basis),
            "basis": "swing lows; strict = RSI low during the leg, close = RSI at trough hour close",
            "prior_low": prior_trough["l"], "prior_rsi": round(prior_trough["rsi"], 1),
            "trough_low": trough["l"], "trough_rsi": round(trough["rsi"], 1),
            "rsi_low_in_leg": round(rsi_low_row["rsi"], 1),
            "rsi_low_time": ts_cst(rsi_low_row["t"]),
            "trough_time": ts_cst(trough["t"]),
            "note": "candidate only until price reclaims the broken low on a 4h close or RSI reclaims its prior swing; close-basis-only means momentum confirmed the leg on the strict read",
        }

    # --- 3a. sell-volume climax ---
    down_hours = [r for r in rows[-72:] if r["c"] < r["o"]]
    med_down_vol = statistics.median([r["v"] for r in down_hours]) if down_hours else None
    break_hour = trough
    vol_sig = {
        "breakdown_hour": ts_cst(break_hour["t"]),
        "breakdown_hour_vol_btc": round(break_hour["v"]),
        "median_down_hour_vol_72h_btc": round(med_down_vol) if med_down_vol else None,
        "climax_ratio": round(break_hour["v"] / med_down_vol, 2) if med_down_vol else None,
        "climax": bool(med_down_vol and break_hour["v"] >= 2.0 * med_down_vol),
    }

    # --- 3b. OI flush vs leverage-adding, measured over the breakdown
    # window (4h before the trough hour -> latest), not vs the prior
    # trough: the prior-trough comparison would credit today's break
    # with yesterday's flush. Prior-trough change kept as context. ---
    oi_sig = {}
    oi_points = [(r["t"], r["oi"]) for r in rows if r["oi"]]
    if oi_points and prior_trough:
        oi_at_prior = min(oi_points, key=lambda p: abs(p[0] - prior_trough["t"]))[1]
        oi_at_trough = min(oi_points, key=lambda p: abs(p[0] - trough["t"]))[1]
        oi_pre_break = min(oi_points, key=lambda p: abs(p[0] - (trough["t"] - 4 * 3600_000)))[1]
        oi_latest = oi_points[-1][1]
        chg_window = (oi_latest / oi_pre_break - 1) * 100
        # Peak-to-latest as a second window (Dec 17 overnight lesson):
        # OI can build into the break and flush after it; a single
        # pre-break-to-latest window nets the two out and hides both.
        window_points = [p for p in oi_points if p[0] >= trough["t"] - 4 * 3600_000]
        oi_peak_t, oi_peak = max(window_points, key=lambda p: p[1]) if window_points else (None, oi_latest)
        chg_peak = (oi_latest / oi_peak - 1) * 100
        oi_sig = {
            "oi_at_prior_low_btc": round(oi_at_prior),
            "oi_pre_break_btc": round(oi_pre_break),
            "oi_at_new_low_btc": round(oi_at_trough),
            "oi_peak_btc": round(oi_peak),
            "oi_peak_time": ts_cst(oi_peak_t) if oi_peak_t else None,
            "oi_latest_btc": round(oi_latest),
            "change_window_pct": round(chg_window, 2),
            "change_peak_to_latest_pct": round(chg_peak, 2),
            "change_prior_to_latest_pct": round((oi_latest / oi_at_prior - 1) * 100, 2),
            "flush": bool(chg_window <= -3.0),
            "flush_from_peak": bool(chg_peak <= -3.0),
            "leverage_adding": bool(chg_window >= 1.0),
        }

    # --- 3c. long/short + funding reset ---
    ls_points = [(r["t"], r["ls"]) for r in rows if r["ls"]]
    ls_sig = {}
    if ls_points and prior_trough:
        ls_at_prior = min(ls_points, key=lambda p: abs(p[0] - prior_trough["t"]))[1]
        ls_latest = ls_points[-1][1]
        ls_sig = {
            "ls_at_prior_low": round(ls_at_prior, 2),
            "ls_latest": round(ls_latest, 2),
            "reset": bool(ls_latest < ls_at_prior - 0.15),
            "crowding_up": bool(ls_latest > ls_at_prior + 0.10),
        }
    fr = float(funding["fundingRate"]) * 100
    funding_sig = {
        "funding_pct_per_8h": round(fr, 4),
        "regime": "near-zero" if abs(fr) < 0.01 else ("longs paying" if fr > 0 else "shorts paying"),
        "reset_negative": bool(fr < -0.01),
    }

    # --- capitulation classification (evidences kept separate) ---
    evidences = {
        "volume_climax": vol_sig["climax"],
        "oi_flush": oi_sig.get("flush", False),
        "ls_reset": ls_sig.get("reset", False) or funding_sig["reset_negative"],
    }
    n_ev = sum(evidences.values())
    if n_ev >= 2 and rsi_div.get("candidate"):
        klass = "capitulation flush with divergence candidate"
    elif n_ev >= 2:
        klass = "capitulation flush, no divergence yet"
    elif oi_sig.get("leverage_adding") and (ls_sig.get("crowding_up") or not ls_sig.get("reset")):
        klass = "leverage-adding breakdown (not capitulation)"
    elif n_ev == 1:
        klass = "partial flush"
    else:
        klass = "orderly drift / no capitulation evidence"

    # --- 4. downside follow-through (separate from divergence) ---
    ft = {}
    follow = after[1:5]
    if follow:
        new_lows_after = sum(1 for r in follow if r["l"] < trough["l"])
        ft = {
            "hours_observed_after_break": len(follow),
            "new_lows_after_break_hour": new_lows_after,
            "follow_avg_vol_btc": round(sum(r["v"] for r in follow) / len(follow)),
            "follow_vs_break_vol": round((sum(r["v"] for r in follow) / len(follow)) / break_hour["v"], 2),
            "stalling": bool(new_lows_after == 0 and len(follow) >= 2),
        }

    # --- 5. reclaim ladder (from recorded framework levels) ---
    levels = {
        "negate_break_4h_close_above": prior_trough["l"] if prior_trough else None,
        "first_repair_4h_close_above": 45130,
        "framework_repair_4h_close_above": 45649,
        "deeper_repair": 46693,
        "historical_supports": [42000, 40833],
    }

    last = rows[-1]
    signals = {
        "generated_at_cst": datetime.datetime.now(CST).strftime("%Y-%m-%d %H:%M CST"),
        "price_now": last["c"], "price_24h_change_pct": float(ticker["priceChangePercent"]),
        "breakdown": bd, "rsi_divergence_downside": rsi_div,
        "volume_climax": vol_sig, "oi": oi_sig, "long_short": ls_sig,
        "funding": funding_sig, "capitulation_evidences": evidences,
        "classification": klass, "follow_through": ft, "reclaim_ladder": levels,
    }

    points = []
    if bd["detected"]:
        points.append(f"Breakdown: ${bd['new_low']:,.0f} ({bd['new_low_time']}) broke prior low ${bd['prior_low']:,.0f} ({bd['prior_low_time']}) by ${bd['breach_usd']} ({bd['breach_pct']}%). Status: {bd['confirmation_status']}.")
    if rsi_div.get("candidate"):
        points.append(f"Bullish RSI divergence candidate (strict basis): RSI low in leg {rsi_div['rsi_low_in_leg']} ({rsi_div['rsi_low_time']}) vs prior-low RSI {rsi_div['prior_rsi']} on a lower price low. Candidate, not confirmation - needs a 4h reclaim of ${bd.get('prior_low', 0):,.0f}.")
    elif rsi_div.get("candidate_close_basis_only"):
        points.append(f"RSI divergence on close basis only: trough-hour RSI {rsi_div['trough_rsi']} vs prior {rsi_div['prior_rsi']}, but the RSI low in the leg was {rsi_div['rsi_low_in_leg']} ({rsi_div['rsi_low_time']}) - momentum confirmed this leg on the strict read; the close-basis candidate is weakened, not confirmed.")
    else:
        points.append(f"No bullish RSI divergence: trough RSI {rsi_div.get('trough_rsi')} vs prior {rsi_div.get('prior_rsi')} - momentum confirmed the new low.")
    points.append(f"Volume: breakdown hour {vol_sig['breakdown_hour_vol_btc']} BTC = {vol_sig['climax_ratio']}x the 72h median down-hour ({vol_sig['median_down_hour_vol_72h_btc']} BTC). Climax: {'yes' if vol_sig['climax'] else 'no'}.")
    if oi_sig:
        points.append(f"OI: {oi_sig['oi_latest_btc']:,} BTC latest, {oi_sig['change_window_pct']:+.2f}% over the breakdown window (pre-break {oi_sig['oi_pre_break_btc']:,}); peak {oi_sig['oi_peak_btc']:,} ({oi_sig['oi_peak_time']}) to latest {oi_sig['change_peak_to_latest_pct']:+.2f}%; {oi_sig['change_prior_to_latest_pct']:+.2f}% vs prior low is context only. {'Flush' if oi_sig['flush'] else ('Flush from peak only' if oi_sig['flush_from_peak'] else ('Leverage adding through the break' if oi_sig['leverage_adding'] else 'No flush'))}.")
    if ls_sig:
        points.append(f"Long/short (accounts): {ls_sig['ls_latest']} latest vs {ls_sig['ls_at_prior_low']} at prior low. {'Reset' if ls_sig['reset'] else ('Crowding up' if ls_sig['crowding_up'] else 'No reset')}. Funding {funding_sig['funding_pct_per_8h']}%/8h ({funding_sig['regime']}).")
    points.append(f"Classification: {klass}. Evidences (kept separate): volume climax={evidences['volume_climax']}, OI flush={evidences['oi_flush']}, L/S-funding reset={evidences['ls_reset']}.")
    if ft:
        points.append(f"Follow-through (separate from divergence): {ft['new_lows_after_break_hour']} new lows in {ft['hours_observed_after_break']}h after the break hour, follow volume {ft['follow_vs_break_vol']}x break volume. {'Stalling so far - absorption possible, unconfirmed.' if ft['stalling'] else 'Selling still following through.'}")
    signals["verdict_points"] = points

    out = os.path.join(HERE, "output")
    os.makedirs(out, exist_ok=True)
    json.dump(signals, open(os.path.join(out, "signals.json"), "w"), indent=2, ensure_ascii=False)

    brief = f"""# BTC 下跌侧简报（downside capitulation 模块）· {signals['generated_at_cst']}

现价 **${last['c']:,.0f}**（24h {signals['price_24h_change_pct']:+.2f}%）。公开数据，非投资建议。本简报由 v2 候选包的 downside 模块生成，与 agent.py 上涨侧简报配套阅读。

## 判定
""" + "\n".join(f"- {p}" for p in points) + f"""

## 今晚与明天的触发线
- 否定破位：4h 收回 **${levels['negate_break_4h_close_above']:,.0f}**（被破的前低）上方。
- 第一修复：4h 收上 $45,130；框架修复 $45,649；更深修复 $46,693。
- 确认破位：20:00 / 24:00 的 4h 收在前低下方（当前状态：{bd['confirmation_status']}）。
- 投降出清确认：OI 单窗口急跌（模块线 -3%）+ 放量长下影 + L/S 明显回落，三者齐了才算投降底部证据。
- 宏观事件日（央行决议等）：预期内的结果不是新信息，偏离预期的票型/措辞才是；事件小时的 4h 收盘按同一触发线读。

## 证据表
| 模块 | 结果 |
|---|---|
| 破位 | {'是' if bd['detected'] else '否'} - 前低 ${bd.get('prior_low',0):,.0f} ({bd.get('prior_low_time')}) -> 新低 ${bd.get('new_low',0):,.0f} ({bd.get('new_low_time')})，{bd.get('confirmation_status')} |
| RSI 看涨背离 | {'候选' if rsi_div.get('candidate') else '无'} - 前低 RSI {rsi_div.get('prior_rsi')} vs 新低 {rsi_div.get('trough_rsi')} |
| 量能高潮 | {vol_sig['climax_ratio']}x 72h 下跌小时中位量（{vol_sig['breakdown_hour_vol_btc']} vs {vol_sig['median_down_hour_vol_72h_btc']} BTC） |
| OI | 窗口内 {oi_sig.get('change_window_pct')}%（破位前 {oi_sig.get('oi_pre_break_btc')} -> 最新 {oi_sig.get('oi_latest_btc')} BTC）；对前低 {oi_sig.get('change_prior_to_latest_pct')}% 仅作背景 |
| 多空比/资金费 | L/S {ls_sig.get('ls_latest')}（前低 {ls_sig.get('ls_at_prior_low')}），资金费 {funding_sig['funding_pct_per_8h']}%/8h |
| 分类 | {klass} |
| 跟进（与背离分开） | 破位后 {ft.get('hours_observed_after_break')}h 内新低 {ft.get('new_lows_after_break_hour')} 次，跟进量 {ft.get('follow_vs_break_vol')}x |

来源：Binance 现货 1h（data-api.binance.vision）、OKX BTC-USDT-SWAP OI/多空比/资金费。RSI = Wilder 14（1h 收盘）。央行动态预期为 2026-12-16 公开周前瞻的 Reuters 调查口径，非官方承诺。
"""
    open(os.path.join(out, "brief.md"), "w").write(brief)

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
    if prior_trough:
        ax.axhline(prior_trough["l"], color="#888", ls="--", lw=1)
        ax.annotate(f"prior low ${prior_trough['l']:,.0f}", (xs[0], prior_trough["l"]), fontsize=8, color="#555")
    ax.axhline(trough["l"], color="#c0392b", ls="--", lw=1)
    ax.annotate(f"new low ${trough['l']:,.0f}", (datetime.datetime.fromtimestamp(trough["t"] / 1000, CST), trough["l"]),
                fontsize=9, color="#c0392b", xytext=(-60, 10), textcoords="offset points")
    ax.set_ylabel("BTCUSDT 1h")
    ax.set_title(f"Downside capitulation module - {signals['generated_at_cst']} - {klass}")
    axes[1].plot(xs, [r["rsi"] for r in plot_rows], color="#2471a3", lw=1.4)
    axes[1].axhline(30, color="#bbb", ls=":")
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
