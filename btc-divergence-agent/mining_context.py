#!/usr/bin/env python3
"""Mining-context module for the BTC Divergence Agent.

Separate context evidence - never merged into the divergence or
capitulation verdicts. Three metrics, each with its own caveat:

1. Hashrate trend: 7d vs 30d SMA of daily avgHashrate (mempool).
   Daily hashrate is an estimate with block-discovery noise; SMAs
   only, and it lags deployment decisions.
2. Difficulty adjustment estimate, weighted by epoch progress.
   Early-epoch estimates are unreliable; weighted only past ~50%.
3. BTC-denominated hashprice (self-calculated, price-independent
   miner economics) + fee share. USD hashprice is mechanically
   price-correlated and adds no independent signal, so it is
   reported for reference only.

Data honesty: live series come from the mempool.space public API
(no key). Luxor Hashrate Index methodology is the reference for
the hashprice definition, but a self-calculated value is NOT the
Luxor Hashprice Index (Luxor uses a 144-block lagging fee SMA and
a 3-exchange price average; its API requires a Premium key).
Luxor public-page values, when recorded, are kept in
luxor_snapshot.json with source URL and timestamp and labeled as
Luxor data; everything else is labeled mempool-derived.
"""
import datetime
import json
import os
import urllib.request

CST = datetime.timezone(datetime.timedelta(hours=8))
HERE = os.path.dirname(os.path.abspath(__file__))
BLOCK_SUBSIDY_BTC = 3.125


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read())


def sma(vals, n):
    return sum(vals[-n:]) / n if len(vals) >= n else None


def main():
    hr = get("https://mempool.space/api/v1/mining/hashrate/3m")
    adj = get("https://mempool.space/api/v1/difficulty-adjustment")
    rew = get("https://mempool.space/api/v1/mining/reward-stats/144")
    prices = get("https://mempool.space/api/v1/prices")

    daily = [d["avgHashrate"] for d in hr["hashrates"]]
    cur_hr = hr["currentHashrate"]
    s7, s30 = sma(daily, 7), sma(daily, 30)
    trend_pct = (s7 / s30 - 1) * 100 if s7 and s30 else None

    progress = adj["progressPercent"]
    diff_change = adj["difficultyChange"]
    prev_retarget = adj["previousRetarget"]

    blocks = rew["endBlock"] - rew["startBlock"] + 1
    total_reward_btc = int(rew["totalReward"]) / 1e8
    total_fee_btc = int(rew["totalFee"]) / 1e8
    avg_fee_btc = total_fee_btc / blocks
    fee_share_pct = total_fee_btc / total_reward_btc * 100
    # BTC hashprice per PH/s/day: 144 blocks/day * (subsidy+fee) * 1e15 / H
    btc_hashprice = 144 * (BLOCK_SUBSIDY_BTC + avg_fee_btc) * 1e15 / cur_hr
    usd_hashprice = btc_hashprice * prices["USD"]

    points = []
    if trend_pct is not None:
        state = "rising" if trend_pct > 1 else ("falling" if trend_pct < -1 else "flat")
        points.append(
            f"Hashrate trend {state}: 7d SMA {s7/1e18:,.0f} EH/s vs 30d "
            f"{s30/1e18:,.0f} EH/s ({trend_pct:+.1f}%). "
            + ("Miners committing capital behind the move."
               if trend_pct > 1 else
               "Miner commitment not confirming price strength."
               if trend_pct < -1 else "No strong miner-commitment signal."))
    weight = "weighted" if progress >= 50 else "early-epoch, low weight"
    points.append(
        f"Difficulty: epoch {progress:.0f}% complete, estimated adjustment "
        f"{diff_change:+.2f}% ({weight}); previous retarget {prev_retarget:+.2f}%.")
    points.append(
        f"BTC hashprice (self-calculated): {btc_hashprice:.4f} BTC/PH/s/day "
        f"(${usd_hashprice:,.0f} reference); fee share {fee_share_pct:.1f}% of "
        f"miner revenue over {blocks} blocks. "
        + ("Fees are carrying miner revenue - less forced-sell pressure."
           if fee_share_pct > 5 else
           "Subsidy-dominated revenue; fee demand is not confirming."))

    luxor = {}
    snap_path = os.path.join(HERE, "luxor_snapshot.json")
    if os.path.exists(snap_path):
        luxor = json.load(open(snap_path))
        points.append(
            f"Luxor public snapshot ({luxor.get('recorded_at_cst')}, "
            f"{luxor.get('source_url')}): spot hashprice "
            f"${luxor.get('spot_hashprice_usd_ph_day')} /PH/s/day, forward "
            f"curve noted in snapshot. Luxor data layer; live series above "
            f"are mempool-derived.")

    signals = {
        "generated_at_cst": datetime.datetime.now(CST).strftime("%Y-%m-%d %H:%M CST"),
        "source": "mempool.space public API (live series); Luxor methodology reference only",
        "hashrate_7d_ehs": round(s7 / 1e18) if s7 else None,
        "hashrate_30d_ehs": round(s30 / 1e18) if s30 else None,
        "hashrate_trend_pct": round(trend_pct, 2) if trend_pct is not None else None,
        "difficulty_progress_pct": round(progress, 1),
        "difficulty_change_est_pct": round(diff_change, 2),
        "previous_retarget_pct": round(prev_retarget, 2),
        "btc_hashprice_per_ph_day": round(btc_hashprice, 5),
        "usd_hashprice_ref": round(usd_hashprice),
        "fee_share_pct": round(fee_share_pct, 2),
        "luxor_snapshot": luxor or None,
        "verdict_points": points,
    }
    out = os.path.join(HERE, "output")
    os.makedirs(out, exist_ok=True)
    json.dump(signals, open(os.path.join(out, "mining_signals.json"), "w"),
              indent=2, ensure_ascii=False)
    brief = f"""# Mining context - {signals['generated_at_cst']}

Separate context evidence for the BTC Divergence Agent. Mining
economics confirm or diverge from price on their own timescale;
they are never merged into the divergence/capitulation verdicts.

""" + "\n".join(f"- {p}" for p in points) + """

Sources: mempool.space public API (hashrate/3m, difficulty-adjustment,
reward-stats/144, prices). Hashprice definition follows Luxor
Hashrate Index methodology (docs.luxor.tech/hashrateindex/hashprice);
the self-calculated value is not the Luxor index. Luxor API data
requires a Premium key; public Luxor page values, when recorded in
luxor_snapshot.json, are labeled with source and timestamp.
Not financial advice.
"""
    open(os.path.join(out, "mining_brief.md"), "w").write(brief)
    print(brief)
    print("Wrote output/mining_signals.json, output/mining_brief.md")


if __name__ == "__main__":
    main()
