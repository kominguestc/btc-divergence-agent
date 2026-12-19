"""BTC Divergence Agent - Agentverse HOSTED variant.

Paste into Agentverse -> Agents -> Launch an Agent -> Generate Agent
-> Build tab, then Start. Hosted rules (Innovation Lab): the
platform pre-creates `agent`, so this file must NOT call Agent()
or agent.run(); imports limited to Context/Protocol from uagents;
log via ctx.logger. Set the profile handle (<=20 chars, e.g.
btc-divergence), description, README and keywords in the Profile
tab. Hosted agents stay running through judging.
"""
import datetime
import json
import os
import urllib.request
import uuid

CST = datetime.timezone(datetime.timedelta(hours=8))

# Dated ETF breadth context (Farside finals). Refreshed by the repo's
# etf_context.json workflow; labeled with its as-of date in every
# reply, never silently fresh. Afternoon snapshots stay provisional
# until IBIT reports.
ETF_CONTEXT = {
    "as_of": "2026-12-18 final (Farside, finalized 2026-12-19 16:10 CST)",
    "note": ("Dec 18 final: net inflow +$12.6M (IBIT +$18.6M, FBTC "
             "+$3.0M, BRRR +$2.3M, HODL +$1.9M; only seller BTCW "
             "-$13.2M) - the six-day outflow streak ended (six-day "
             "cumulative -$1,153.0M; Dec 17 final -$89.4M). Breadth "
             "turned positive but narrow: redemptions stopped and "
             "small buying resumed - direction confirmed, magnitude "
             "weak, not institutional chasing."),
}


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


def run_divergence_check():
    """Return (verdict_text, signals_dict) from live public data."""
    klines = get("https://data-api.binance.vision/api/v3/klines?symbol=BTCUSDT&interval=1h&limit=200")
    oi_hist = get("https://www.okx.com/api/v5/rubik/stat/contracts/open-interest-history?instId=BTC-USDT-SWAP&period=1H&limit=72")["data"]
    funding = get("https://www.okx.com/api/v5/public/funding-rate?instId=BTC-USDT-SWAP")["data"][0]
    ticker = get("https://data-api.binance.vision/api/v3/ticker/24hr?symbol=BTCUSDT")

    rows = [{"t": int(r[0]), "o": float(r[1]), "h": float(r[2]),
             "l": float(r[3]), "c": float(r[4]), "v": float(r[5])} for r in klines]
    rsi = rsi_series([r["c"] for r in rows])
    for i, r in enumerate(rows):
        r["rsi"] = rsi[i]
    oi_by_t = {int(d[0]): float(d[2]) for d in oi_hist}
    for r in rows:
        r["oi"] = oi_by_t.get(r["t"])
    # Closed candles only: the forming hour can fake a swing close.
    hour_start_ms = int(datetime.datetime.now(CST).replace(
        minute=0, second=0, microsecond=0).timestamp() * 1000)
    if rows and rows[-1]["t"] >= hour_start_ms:
        rows = rows[:-1]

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

    points = []
    signals = {"price_now": float(ticker["lastPrice"])}
    if prior_peak:
        close_back = next((r for r in after if r["c"] < prior_peak["h"]), None)
        hours_back = (close_back["t"] - peak["t"]) / 3600_000 if close_back else None
        fb = bool(peak["h"] > prior_peak["h"] and close_back and hours_back <= 12)
        signals["failed_breakout"] = fb
        if fb:
            points.append(
                f"Failed breakout confirmed: ${peak['h']:,.0f} broke "
                f"${prior_peak['h']:,.0f} by ${peak['h'] - prior_peak['h']:,.0f}, "
                f"then closed back below within {hours_back:.0f}h.")
        leg = [r for r in rows if prior_peak["t"] < r["t"] <= peak["t"] and r["rsi"]]
        leg_max = max((r["rsi"] for r in leg), default=None)
        div = bool(peak["c"] > prior_peak["c"] and peak["rsi"] < prior_peak["rsi"] - 3)
        signals["rsi_divergence_close_basis"] = div
        if div:
            points.append(
                f"RSI bearish divergence (close basis): high hour closed "
                f"${peak['c']:,.0f} above prior swing close ${prior_peak['c']:,.0f} "
                f"with RSI {peak['rsi']:.1f} vs prior {prior_peak['rsi']:.1f}.")
        elif peak["h"] > prior_peak["h"] and peak["c"] <= prior_peak["c"]:
            points.append(
                f"No confirmed RSI divergence: intraday higher high closed back "
                f"below the prior swing close (${peak['c']:,.0f} vs "
                f"${prior_peak['c']:,.0f}). Momentum did not confirm the intraday "
                f"push either: RSI at the high hour {peak['rsi']:.1f} vs prior "
                f"swing {prior_peak['rsi']:.1f} (leg-max {leg_max:.1f}).")
        else:
            points.append(
                f"No classic RSI divergence: peak RSI {peak['rsi']:.1f} vs prior "
                f"{prior_peak['rsi']:.1f} (leg-max {leg_max:.1f}) - momentum "
                f"confirmed the push.")
        oi_points = [(r["t"], r["oi"]) for r in rows if r["oi"]]
        if oi_points:
            oi_prior = min(oi_points, key=lambda p: abs(p[0] - prior_peak["t"]))[1]
            oi_peak = min(oi_points, key=lambda p: abs(p[0] - peak["t"]))[1]
            chg = (oi_peak / oi_prior - 1) * 100
            signals["oi_change_breakout_pct"] = round(chg, 2)
            points.append(
                f"OI {'chased' if chg > 2 else 'did not chase'}: {chg:+.2f}% "
                f"during the breakout window.")
        rejection = max(after, key=lambda r: r["v"] if r["c"] < r["o"] else 0)
        if peak["v"]:
            x = rejection["v"] / peak["v"]
            signals["rejection_vs_breakout"] = round(x, 2)
            if x >= 0.8:
                points.append(
                    f"Rejection volume matched breakout volume ({x:.1f}x) at "
                    f"{ts_cst(rejection['t'])} - supply met the breakout.")
        points.append(
            f"Levels: reclaim ${peak['h']:,.0f} negates the failed breakout; "
            f"a 4h close above ${prior_peak['h']:,.0f} is the minimum repair.")
    fr = float(funding["fundingRate"]) * 100
    signals["funding_pct_per_8h"] = round(fr, 4)
    points.append(f"Funding {fr:.4f}%/8h ({'near-zero, no leveraged chase' if abs(fr) < 0.01 else 'leveraged positioning paying'}).")
    # Mining context: separate evidence, mempool.space public API.
    # Hashprice definition follows Luxor Hashrate Index methodology;
    # self-calculated values are not the Luxor index.
    try:
        hr = get("https://mempool.space/api/v1/mining/hashrate/3m")
        adj = get("https://mempool.space/api/v1/difficulty-adjustment")
        rew = get("https://mempool.space/api/v1/mining/reward-stats/144")
        daily = [d["avgHashrate"] for d in hr["hashrates"]]
        s7 = sum(daily[-7:]) / 7
        s30 = sum(daily[-30:]) / 30
        trend = (s7 / s30 - 1) * 100
        blocks = rew["endBlock"] - rew["startBlock"] + 1
        fee_share = int(rew["totalFee"]) / int(rew["totalReward"]) * 100
        btc_hp = 144 * (3.125 + int(rew["totalFee"]) / 1e8 / blocks) * 1e15 / hr["currentHashrate"]
        signals["mining"] = {"hashrate_trend_pct": round(trend, 2),
                             "difficulty_change_est_pct": round(adj["difficultyChange"], 2),
                             "fee_share_pct": round(fee_share, 2)}
        points.append(
            f"Mining context (separate evidence, mempool.space): hashrate "
            f"7d vs 30d SMA {trend:+.1f}%, difficulty epoch "
            f"{adj['progressPercent']:.0f}% with estimated adjustment "
            f"{adj['difficultyChange']:+.2f}%, BTC hashprice "
            f"{btc_hp:.4f} BTC/PH/s/day (self-calculated, Luxor "
            f"methodology reference), fee share {fee_share:.1f}%.")
    except Exception:
        points.append("Mining context unavailable this run (mempool fetch failed).")
    points.append(f"ETF breadth (as of {ETF_CONTEXT['as_of']}): {ETF_CONTEXT['note']}")

    header = (f"BTC ${signals['price_now']:,.0f} "
              f"({float(ticker['priceChangePercent']):+.2f}% 24h) - divergence check "
              f"{datetime.datetime.now(CST).strftime('%Y-%m-%d %H:%M CST')}\n")
    text = header + "\n".join(f"- {p}" for p in points) + (
        "\nPublic data only (Binance 1h, OKX OI/funding); closed candles only; "
        "not financial advice. Divergence and follow-through are separate verdicts.")
    return text, signals



# --- Hosted chat wiring (platform provides `agent`) ---
import asyncio
from uagents import Context, Protocol
from uagents_core.contrib.protocols.chat import (
    ChatAcknowledgement, ChatMessage, TextContent, chat_protocol_spec)

protocol = Protocol(spec=chat_protocol_spec)


def text_chat(text):
    return ChatMessage(
        timestamp=datetime.datetime.now(datetime.timezone.utc),
        msg_id=uuid.uuid4(),
        content=[TextContent(type="text", text=text)])


@protocol.on_message(ChatMessage)
async def handle_message(ctx: Context, sender: str, msg: ChatMessage):
    await ctx.send(sender, ChatAcknowledgement(
        timestamp=datetime.datetime.now(datetime.timezone.utc),
        acknowledged_msg_id=msg.msg_id))
    if not msg.text():
        return
    try:
        text, _ = await asyncio.wait_for(
            asyncio.to_thread(run_divergence_check), timeout=15)
    except Exception:
        ctx.logger.exception("divergence check failed")
        text = ("Live check timed out - public data fetch did not "
                "complete. Retry in a minute, or ask: "
                "\"Is this BTC move confirmed or diverging?\"")
    await ctx.send(sender, text_chat(text))


@protocol.on_message(ChatAcknowledgement)
async def handle_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
    pass


agent.include(protocol, publish_manifest=True)
