# NASDAQ spec — update, 26 Oct 2026

Merge into the NASDAQ spec in the Mac `jerrykid` folder, then delete this file.

## Desk — 4 tabs (27 Oct 2026)

- **Market** — how is the market today: QQQ live with today's 5-minute line, SPY, SMH, 12 key stocks as a heat grid, sectors, big movers (> $2B), top 5 headlines (refreshed each morning).
- **Card** (3 Nov) — top: today's action for the account (sell now · limit sell at target · hold, with the stocks and dollar amounts; all targets vs all stops). Then each stock: live price, one action (SELL NOW / SELL AT target / SELL HALF AT target / HOLD / HOLD · ODDS WEAK), target vs stop in % and $, and the reason: how the same target/stop plan did on the stock's last ~14 months (target first %, stop first %, average 20-day result → wait for the target or sell now), plus Claude's one-line why. Bottom: Ask Claude box (× to clear, clears after sending, no example questions; replies as ANSWER · bullets · RISK).
- **Search** — one box. A ticker shows (29 Oct): live price; odds of hitting target vs stop in 20 trading days; news and Claude's read (verdict + 3 bullets from headlines and live data); Street view (analyst ratings and target, big-order money flow, earnings); chart levels and 1D/1W/1M confidence folded. A question goes to Claude, which must fetch live quotes, odds, analysts and news before answering. Buy ideas folded below.
- **Sim** — paper account that follows the daily market call: P&L, curve, direction/range hit rates, worst drop, current paper holdings, full order history, per-stock accuracy, recent calls.

Ledger (public site) retired 27 Oct 2026.

## Daily timing (SGT, weekdays)

06:10 Ledger data rebuild → 08:00 yesterday's calls scored → 09:00 Ledger Market card → 09:25 Desk Card and Track refreshed, plus market and per-stock headlines. Account and prices are live whenever the Desk is open.

## Rules

- Desk never shows on the public Ledger; the Ledger never shows holdings or P&L.
- Desk Sell/Trim/Hold, target and stop come from Claude's last review (22–23 Oct) until a daily review is added.
- Replies to YY: 3 short lines, picture over text, only the tab names above.

## Open

1. Done 23 Nov: daily order ticket at 20:40 BKK refreshes Sell/Trim/Hold, target and stop from live Webull data.
2. Done 27 Oct: Desk Card has In-session; Desk Search has Today (Intraday). Ledger retired.
3. Search shows full analysis for 273 tickers; others get price only.

## Strategy headline and Why (23 Nov)

- Card: the action card's title is today's strategy headline (max 10 words, e.g. "One-day relief rally, trend still down → sell into the bounce"), then the counts (sell all now · sell part now · sell at target · hold), the condition that flips the plan to buying, and a closed "Why ▸" with the reasons, so the orders stay on the first screen.
- The reasons live in one place only: the Card's Why. The Market tab stays data (QQQ, key stocks, sectors, news).
- Scale-out: a holding can be sold part now and the rest on a limit; the Card shows "SELL n NOW · rest @limit".
- Both read the "strategy" block and "nowQty" in the Desk's private account file, written by the daily order ticket.

## Card layout (24 Nov)

1. Today: the strategy headline, the condition that turns the plan to buying with a tracker under it (the last 10 QQQ closes as dots against the goal line, the closes still needed, and a recent-low → goal track with today's price, live when Webull is connected), "Why this plan" (closed), and Value · Open loss · Cash.
2. Orders: exactly what to type into Webull, grouped Sell now · Sell part now · Limit orders (GTC) · Hold, with the rough dollar total per group. Tapping a row opens that stock.
3. My stocks: each stock shows the same order line, its stop rule ("Close under X → sell at next open") and one short reason. The target-vs-stop bar, past-year odds and chart levels open on tap.

## One plan everywhere (24 Nov)

For a stock YY holds, the Card's plan (action, order, stop rule) is the only advice. Search shows it under "You hold", with a link to the Card. Claude's read in Search and Ask must restate that plan and may only disagree in the RISK line. The trend label says where the trend breaks or turns (no action words). The day/week/month ranges show no SELL/HOLD pill for held stocks, and the past-year odds are shown as facts, not as a verdict.

## Review fixes (24 Nov)

- The daily plan alone decides each action. Live prices no longer flip it: a dip under a stop shows a note ("the stop counts at the close"), and a price at the limit shows "check the order filled".
- Card is one list: Today, then Orders grouped Sell now · Sell part now · Limit orders (GTC) · Hold. Each row shows price, day move, P&L, the order to type and its stop rule. Tapping it shows the reason, target vs stop, past-year odds, day/week/month ranges and a link to Search.
- Each order row checks Webull's open orders: "✓ In Webull", "Not placed in Webull yet", or what differs (DAY instead of GTC, quantity, price).
- Search, for a held stock: the plan's stop and limit prices sit on the chart-levels ladder; the trend levels read "Trend turns up above" / "Uptrend breaks under"; the 5-minute entry line is hidden.

## Today panel (24 Nov)

The top of the Card is a compact status panel, not an article: a mode chip (Sell mode / Hold mode / Buy mode, Buy once the buy signal is met) with the plan date and a "Why" button on one row; a one-line headline; the buy-signal gauge (dots for closes above the line, a track from the recent low to the line with today's price and the last 10 closes marked); and Value · Open P&L · Cash in one divided row. "Why" opens the reasons inside the panel.

## Market header and Buy back (24 Nov)

- Market tab header: one row with a session chip (Pre-market / Open / After hours / Closed), the next bell in SGT with a countdown, and a small holiday tag ("Thu off") only when one is within 3 days. The QQQ chart shows today's pre-market and session bars, captioned "Today · 5-min" or "Last session · <date>", with the last close as the dashed line. Before the open, % changes are measured from the last session's close, not Webull's previous-day move.
- Card: a Buy back list after Orders. It waits for the buy signal (QQQ closes above its 200-day two days in a row). QQQ comes first with half the cash; then each name buys, max 10% of the account, when it closes above its trend-turns-up line, sorted by distance. Small caps that caused the losses are listed as not bought back.

## Search clean-up (24 Nov)

- One trend line per stock ("Downtrend · turns up above X"); the IN/OUT pill that said the same is gone.
- Chart levels show only levels within ±25% of the price, plus the plan's stop and limits.
- While the Card's buy signal is off, nothing says BUY: day/week/month calls read "BUY AFTER SIGNAL", the 5-minute line reads "WAIT", and Buy ideas become a Watchlist ("buy only after the market buy signal"). "Exit" there reads "Breaks under".
- "Ask a question about X" puts the ticker in the search box for a question instead of asking Claude for a second verdict.

## One structure (approved 24 Nov)

Each tab answers one question; each fact has one source; only the Card advises; shared parts look the same everywhere. The Desk always opens on the Card.

- Market (what is the market doing?): session + QQQ (Today 5-min or 2-week daily chart, SPY/SMH in the figures row) · sectors · key stocks and big movers in one card · dated news. No advice.
- Card (what do I do today?): Today panel · Orders · Buy back · Ask.
- Search (one stock): header with one trend line · your plan (held, read-only from the Card) or watchlist status (not held) · Price levels (stop–now–target scale with odds, ladder, day/week/month ranges) · news & Claude's read · street view. The watchlist shows only when no stock is open.
- Sim (is the advice working?): paper curve · holdings and order history · accuracy per stock with recent calls.
- Shared parts: session chip, trend line, order line + stop, level scale, progress track, ranges block.
- Sources: daily plan → Card, Search plan, Ask, Claude's read, Buy back; trend levels → trend line, ladder, Buy back, watchlist; Webull live → prices, account, open orders, odds, street view; morning news → Market and Search news; paper account → Sim.

## Record tab (25 Nov)

A fifth tab, Record (YY's real Webull trades; Sim stays the paper account), opens with the running total versus selling at the close, then "Sells vs close": for each trading day, each stock YY sold with shares, average sell price, that day's close, the difference and the dollars missed (or saved) against selling at the close, plus a total, other trades that day and one note. Earlier days stay as one line each. The daily order ticket appends the previous day from Webull's filled orders. The record lives only in the private Desk.

## Daily summaries (25 Nov, both pages daily from 26 Nov)

- Pre-market: every trading day at 21:40 SGT (Mon–Fri US days) the order ticket rewrites the plan dated that day: push + Card Today panel + the "Pre-market plan" page in Why (headline, 3–5 reasons incl. pre-market vs last close and the day's news, risk). On a US holiday it pushes "market closed, no orders".
- After close: a recap at 07:08 SGT, Tue–Sat, for the session that just ended: QQQ/SPY/SMH closes, QQQ's day range with open and close, how the day moved, the main reason, moves in YY's names, and the levels to watch (buy signal, 20-day, support). Shown on the Card inside "Why" as the "Post-close review" page, next to the "Pre-market plan" page, with one "Plan vs day" line comparing the morning plan with what happened; pushed as one line. It also adds that day's sells to Record.

## Record vs a later close, starter buys (28 Nov)

- Record: one table, with a switch "Day's close / <later day> close". The later close comes from a `later` block on that day ({d, label, px per stock, review}); the headline total follows the switch.
- Card Orders: a "Buy · starter" group (from `strategy.buys`) for a small entry before the buy signal, shown with its order line, close-based stop and Webull status. The daily ticket re-checks it before the open (trend line, 200-day, pre-market, QQQ, news) and drops it if a check fails, saying which. The Buy back row for that stock points to it. Search shows the same plan.

## Advice engine (approved 30 Nov)

Evidence: QQQ, 42 sessions (29 Sep – 27 Nov). Selling at the open beat selling at the close by +0.37% on average (+0.52% on gap-down days over 1%). The time of day moves the price by under 1% on average; the losses came from selling everything in one day, plans that changed daily, and orders not placed.

- Regime (`tools/desk_engine.py regime`): Down → Base after two QQQ closes above the 20-day; Base → Up after two above the 200-day; back down the same way. Stock target: Down 25%, Base 50% (raised from 40% on 1 Dec so the way back is not smaller than the way out; at Base JEPQ is switched into QQQ), Up 85% (SGOV and cash are not stocks).
- Scaler: sales at today's price that no stop forces move at most a third of the gap to target per day; GTC limits above the price may cover more; a close under a stop is always a full exit.
- Checker (`tools/desk_engine.py check`): runs before every publish; fails on unknown actions, limits under the price or over 15% away, missing GTC, stops moved down, unchecked or oversized buys, buys beyond cash, over target with nothing selling, a headline that says sell/buy when no order does, part sales over the day's step, and any order change not listed in `strategy.changes`.
- Times: plan v1 at 21:40 SGT; one check at 23:30 SGT (changes only if a starter's check broke; otherwise silent or one "not placed yet" reminder); review at 07:08 SGT. Chat answers never change the Card.
- Card: regime chip (Down/Base/Up market) and plan version; headline; In stocks % → target meter with the three steps; the dot tracker to the next regime line ("To Base"); one "Next:" line; Orders grouped by what to do (Place before 22:30 · In Webull · Hold); "Changed since the last plan"; Buy back starts at Base with QQQ first.

## IPO watch (30 Nov)

New listings have no 200-day, so the trend lines can't judge them. Search shows an "IPO watch" card (from `strategy.ipo`) above the watchlist: price on a low–high track since listing with the two buy lines marked, the rule, the stop and the key dates. Rule: buy 3% only after a close above the first-day close; add 3% after a close above the listing high; max 6% per IPO; stop 8% under the buy (close-based); no buy if up over 8% pre-market, QQQ down over 1.5%, or a lockup expiry or first earnings within 5 trading days. Search shows the same rule as that stock's plan. Research on US IPOs finds the first day is usually up but the average IPO trails the market over the following years, so the rule waits for proof instead of assuming a rise.

## Plan buys scorecard (30 Nov)

Record shows a "Plan buys" card above the sells: every buy the Card called for that filled (record.json `buys`: symbol, date, qty, fill price, stop, latest close, sell price once sold) with its profit or loss, so YY can see whether the buy plan makes money. The 07:08 review keeps it current.

## Bug fixes (1 Dec)

- No order may need YY after 23:30 SGT: the "market at 02:30" step is gone; buy dip halves are DAY limits that expire, sell bounce halves are GTC limits. The checker fails any order that mentions 02:30 or says "at open" without MARKET/LIMIT.
- Order lines name the Webull order type ("Buy 3 MARKET now + Buy 3 LIMIT 616.60 DAY").
- IPO no-chasing: more than 8% above the buy line, the buy is a pullback LIMIT GTC at the line + 4%.
- JEPQ is switched into QQQ at Base so the way back is as large as the way out.

## Two layers and the daily setup hunter (1 Dec)

- Monthly layer: how much risk (regime Down/Base/Up, the $9k goal tracked monthly, the 6-month outlook on Market from `tools/outlook.py`: each past year since 2011 replayed from the last month-end close, middle line and middle-half band, regime levels dashed).
- Daily layer (the order cards): `tools/setups.py` ranks the Desk's 284-stock list by strength (own uptrend: above 50-day and 200-day; distance above the 50-day plus closeness to the 52-week high), fetches bars for the top 10 plus new listings, and finds setups: Breakout (close above the prior 20-day high on 1.5x volume), Pullback (back at the 20-day in an uptrend), IPO (above its first-day close). Each: half MARKET + half LIMIT DAY, close-based stop, target 2x risk, size = 1% risk (2% in Up), max 10% per stock, Down 2 / Base 3 / Up 4 setups. Skips a stock up over 8% before the open. Replaces the META starter and IPO special rules.

## Backtest (1 Dec, GitHub runner, 25 Nov 2024 – 30 Nov 2026, $100k paper)

- Hunter alone: +7.9% (QQQ +30.1%), worst fall −11.3%, 120 trades, 58% won, +0.28× risk per trade, never above 39% in stocks.
- Full plan (regime + QQQ core in Base/Up + hunter): +26.0%, worst fall −14.5%, 75% in stocks on average, 117 trades, 60% won. Best month +12.5% (May 2026), worst −8.9% (Jul 2026).
- Decision: the nightly plan runs at full risk (1%, 2% in Up) from 2 Dec; results file: data/backtest_setups.json.

## Exit timing (2 Dec)

The 200-day (medium layer) only marks a holding as one to exit. The short term decides when: falling (close under its 10-day average) → half per day, half MARKET + half LIMIT GTC; rising (close above its 10-day) → no sale at market, one GTC limit for all at the nearest resistance above (20-day, 50-day or 200-day, within 15%). A close back above its line → hold. Stops still exit on a close under them.

## Reviewer items (2 Dec)

- QQQ is the index core: sized by the regime target after the stocks (setups come first; QQQ shrinks to make room), sold outright in a Down market, never handled by the stock rules.
- No forced trims of stocks on a downgrade, as in the backtest: they leave by their stops and trend rules.
- Guard coded: the account 8% under its own high (strategy.peak) sizes as a Down market.
- New listings: no buy before 10 sessions after the first day (ANT from 4 Dec), anchored to the first-day close.
- Tested (2y): breakeven after 2R +29.1% vs +29.0%, same worst fall: adopted. Guard +22.1% vs +29.0%, worst fall −11.7% vs −12.8%: off (costs more than it saves). Double risk now +76.5%, worst fall −13.7%.

## Rebound setup (2 Dec)

A stock that fell 20%+ from its 20-day high to a new 20-day low within 3 sessions, then closes above the previous day's high on an up day. Buy half MARKET + half LIMIT DAY; stop under the reversal day's low (close-based); sell all at the 20-day average (GTC); 7 sessions without it → sell. Exempt from the uptrend rules. Candidates: far under their 52-week high and up today (setups.py rank). Backtest 2y: 44 rebound trades, 65% won, +0.45× risk each; full plan +40.2% (vs +28.3%), worst fall −14.7% (vs −13.3%), worst month −10.1% (vs −8.9%). On MU in Nov it fired twice: 23 Nov (−1× risk) and 27 Nov (+0.7×).
