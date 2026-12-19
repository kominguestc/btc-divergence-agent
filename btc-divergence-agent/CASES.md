# Live case log (9 cases, 2026-12-13 to 2026-12-19)

Each case was run live on public data during the move, not backfilled.
The recurring lesson: **divergence and follow-through are separate
signals**, and on the downside **volume climax, OI flush and
long/short reset are three independent evidences** - never merge them
into one "capitulation score".

## Upside cases (agent.py)

1. **2026-12-13 evening - failed breakout, no divergence.**
   Price broke Saturday's $48,288 high, printed $48,745, closed back
   below within 3h. Peak RSI 69.4 vs prior 66.9: momentum confirmed
   the push, so the failure was follow-through, not momentum. OI did
   not chase (+0.82% in window), rejection volume matched breakout
   volume (0.96x). Read: spot/short-covering push into supply, not a
   leveraged breakout.
2. **2026-12-14 08:26 - rerun, same verdict.** The $47,405 level was
   then lost on a 4h close that afternoon; the framework from case 1
   was declared void the same day and triggers were reset.
3. **2026-12-15 morning - defense fails.** The $46,693 close defense
   failed; price cascaded to a $43,678 intraday low on 4.2x volume
   and V-reversed, with no bullish divergence (RSI 17.6 made a
   synchronous low) and leverage rebuilding into the bounce.

## Downside cases (downside/downside.py)

4. **2026-12-15 afternoon - partial flush.** Volume climax yes
   (4,008 BTC hour), OI only partly reduced (-4.7%), long/short
   2.36 not reset, no divergence. The v1 agent misread the
   capitulation sell volume as upside "rejection volume" - the gap
   that motivated the downside module.
5. **2026-12-16 17:00 - leverage-adding breakdown.** New low
   $43,411 with an RSI divergence candidate (33.8 vs 17.4), but
   volume 1.85x (below climax line), OI +1.46% through the break,
   long/short rising to 2.68. Mirror image of case 4: divergence
   candidate with leverage adding is a false-signal zone. First run
   also caught an OI-window bug (measuring OI against the prior low
   credits yesterday's flush to today's break).
6. **2026-12-16 night to 12-17 morning - candidate invalidated,
   then absorption.** The 24:00 4h close $42,842.9 confirmed the
   breakdown; 22:00-23:00 follow-through selling pushed the leg's
   RSI low to 26.9 (below the candidate's 33.8), so momentum
   confirmed the second leg. After the 02:00 low $42,511.6, seven
   hours without a new low: volume climax yes, OI -4.4% from peak
   (partial), long/short 2.93 not reset - partial flush, breakdown
   reclaimed by two 4h closes (failed confirmation). Three caliber
   fixes came out of this case: 4h-confirmation anchoring, strict
   in-leg RSI low (dual caliber), OI peak window.

## Upside case 7 (2026-12-17 night to 12-18 00:03)

7. **Repair probe fails its follow-through test.** The 20:00 4h
   close $45,760.6 (OKX) triggered the repair restart above
   $45,649. Price then pushed to $46,299.9 (OKX) / $46,302.6
   (Binance) at 22:00-23:00, but the 20:00-24:00 4h closed at
   $45,514.6 - back below the trigger, still far above the $43,678
   breakdown line: downgrade to a single-candle probe, not a
   confirmed repair and not a failed repair. The upside agent
   (Binance caliber) read a failed breakout vs the $45,864 swing
   high with OI trimming -4.58% through the push and rejection
   volume 1.0x breakout volume. This run also caught an agent bug:
   the RSI module compared against the still-forming current-hour
   candle and printed "momentum confirmed" under numbers that said
   the opposite. Fixed before Ship v1: closed candles only, RSI
   reported on close basis + leg-max basis, and an intraday higher
   high that closes back below the prior swing is reported as
   "momentum did not confirm the intraday push" - neither forced
   into "divergence" nor "confirmed".

   **Case 7 extension (2026-12-18 08:45 run).** A second probe
   pushed to $46,493 at 02:00, breaking the $46,258 swing high by
   $235, then closed back below within the hour: failed breakout
   confirmed on closed candles. RSI peak 65.0 vs prior 67.4
   (leg-max 66.6) - no classic divergence, momentum confirmed the
   push; the failure is again follow-through, not momentum. OI
   +0.14% through the breakout window and -4.36% from peak to the
   08:45 print (spot/short-covering bid, no leveraged chase);
   rejection volume 1.61x breakout volume at 07:00; funding
   0.0038%/8h near-zero. Downside module the same morning:
   capitulation flush (OI flush + L/S reset, no volume climax),
   no bullish RSI divergence, follow-through stalling. Price
   $45,218 sits between the $45,130 first-repair line and the
   $45,649 framework-repair line. Negation of the failed breakout
   now requires reclaiming $46,493; a 4h hold above $46,258 is
   the minimum repair. Mining context: hashrate 7d SMA -2.9%
   vs 30d, fee share 0.8% - miner side still not confirming.

## What the seven cases changed in the code

- Downside module added (breakdown / divergence candidate /
  capitulation test / follow-through / reclaim ladder).
- OI measured on the break window and the peak window, never
  against the prior low.
- RSI divergence requires both the trough-hour close caliber and
  the strict in-leg low caliber.
- 4h confirmation is anchored to the first closed 4h below the
  prior low after the break, with reclaims marked as failed
  confirmations.
- Swing/RSI/volume logic uses closed 1h candles only (case 7);
  upside RSI divergence is reported on close basis + leg-max basis,
  mirroring the downside dual caliber.

## Case 8 (2026-12-18 midday - second follow-through failure, dip leverage-adding)

8. **Repair fails to follow through twice; leverage adds into the
   dip.** Overnight the 00:00-04:00 4h closed $45,887 (OKX), back
   above the $45,649 repair line, then the 04:00-08:00 4h closed
   $44,844 - below the line again: a second follow-through failure
   after case 7's probe. Dual-caliber momentum read differs by
   venue, and both are reported: OKX close caliber shows a 1h
   bearish-divergence candidate (01:00 close high $46,284, RSI
   66.5 below the prior 67.4); Binance leg-max caliber (65.0 vs
   67.4, leg-max 66.6) reads no classic divergence. Either way the
   binding failure is follow-through: rejection volume 1.85x
   breakout volume at 09:00, and the 08:00-12:00 4h closed
   $44,743.8 with a new intraday low $44,343.7 undercutting the
   07:00 low. Leverage did the opposite of capitulating: OKX perp
   OI rose +4.6% from 08:00 to 12:00 (30,493 -> 31,899 BTC) into
   the dip, long/short up to 2.23, no volume climax (0.85x), no
   single-window ~-3% OI drop - capitulation three-evidence met on
   no leg. BoJ hiked +25bp to 1.50% (7-2) exactly as consensus;
   the selloff ran ahead of the 10:54 announcement, so the event
   is not scored as a surprise. Dec 17 ETF row still provisional
   at the 12:11 snapshot (IBIT/BRRR unreported; reported subtotal
   -$53.0M) - no breadth conclusion drawn. Framework: repair
   attempt continues inside $43,678-$45,649, quality weakened;
   next judge is the 12:00-16:00 close (contains the Ueda
   presser). Lesson reinforced: divergence, follow-through and
   leverage state fail separately - case 8 fails on follow-through
   and leverage while momentum is caliber-dependent.

## Case 9 (2026-12-18-19 - absorption, then repair restart)

9. **Absorption first, confirmation later.** The Dec 18 intraday
   break to $43,826 (OKX) stopped $148 above the $43,678 failure
   line and was rejected with no capitulation evidence: OI sat at
   its peak, long/short rose to 2.54, no sell-climax volume - the
   agent read absorption, not capitulation, and the 20:00-24:00 4h
   closed $45,373.2, negating the break. Two later 4h closes above
   the $45,649 repair trigger ($45,786.5 / $45,740.8) confirmed the
   repair restart and voided the $43,678-$45,649 repair-attempt
   framework; the Dec 19 12:00 4h close at $46,933.9 cleared the
   $46,493-$46,693 band. Momentum confirmed the reclaim: RSI 71.0
   vs prior swing 59.5, no divergence on either caliber. Leverage
   did not chase: OI -1.88% from the 32,066 BTC peak (covering,
   not new longs), funding near zero. Follow-through volume
   improved - rejection volume fell from 1.0x to 0.42x of breakout
   volume - but stayed thin, so the next test is $47,405. ETF
   breadth has not confirmed: Dec 17 finalized at -$89.4M net
   outflow (sixth straight day); Dec 18 still provisional (IBIT
   unreported). Lesson: the verdict was logged before the market
   confirmed it - absorption without capitulation evidence, then
   price confirmation in two separate closes, while ETF breadth
   lagged. Price repair confirmed is not the same claim as ETF
   breadth confirmed.
