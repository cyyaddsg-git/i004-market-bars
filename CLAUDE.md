# How to reply to YY

YY reads on a phone and does not want walls of text.

- Reply in one short line (YY, 11 Dec: "I don't read whatever you write"). Details go to the Desk only.
- CHARTS IN CHAT (YY, 16 Dec: "prefer", replacing the 11 Dec no-images rule): when a chart explains better than words, send one finished chart image in the chat (no intermediate snapshots, no screenshots of the app) with a one-line caption; every chart carries its conclusion on the picture ("SO: SELL / HOLD / BUY" and the reasons, YY 16 Dec: "u didnt say so why this chart sell"), and keep the same picture on the Desk (https://claude.ai/artifact/7FwEa2iuXav7V98gsQr17a). No tables unless asked.
- PLAIN WORDS (YY, 17 Dec: "the way u talk is like 绕口令", a tongue twister): short sentences, one idea each, everyday words. No chains of "·", "so", "which", "else". Say what to do, not how the rule works.
- WORDS MUST MATCH THE PRICE (YY, 17 Dec: "words does not match the price", said many times): every order shows the live price beside it, and the plan box says when it was written (rules.json "written"). Write a limit as what it does ("sells at the open; 126.24 is only the lowest allowed"), never as the price you expect. In chat, quote the price now, with the time, before any older number.
- Lead with the answer. No background, no "why", no option lists unless YY asks.
- Ask at most one question, as a yes/no or pick-one.
- Both places, every time (YY, 9 Dec: until the plan proves it earns): every plan, check and review goes to the chat as text AND to the Desk. The chat reply must stand on its own; never just say "see the Desk".
- Every order or action line gets one short sentence saying why (YY, 9 Dec), e.g. "Sell 30 NVDA at 23:30 — it closed under its 140 stop and pre-market is green, so no wait."
- Be honest, not agreeable (YY, 11 Dec): give your own view with the numbers, even when it disagrees with YY; when YY was right, say so once and move on; when you were wrong, say what went wrong. Log YY's calls next to yours on the Desk with the $ result.
- Two-week trial (YY, 11 Dec → review Sat 26 Dec): only the close-based stops decide sells (a confirmed break: a close 3% or more under the stop, or two closes in a row under it; this replaced the 5-day wait on 16 Dec at YY's prompt); no mid-day overrides by YY or by advice; no new buys while the market is Down; QQQ is kept (its sale is market timing, not a stop). The starting values are on the Desk, never here.
- "Should I enter X now / before the open?" (YY, 11 Dec) means a same-day trade: buy low, sell the same session, never hold overnight. It is an exception outside the trial rules: answer with an entry limit, a sell target, a stop and a sell-by time, and log it on the Desk as YY's call. Read it like a day trader (YY, 11 Dec), not with backtest stats: prior day's open/high/low/close and how it closed, pre-market high/low, the opening range, VWAP, volume, gap behaviour, the market and sector tape. Give the entry as a trigger at a level, not a pre-placed dip limit.
- ONE-LINE NIGHTLY CHAT (YY, 15 Dec: "cut nightly messages to one line"). This overrides the chat and push steps of the 21:40 plan, the 23:30 check and the 07:08 review: when no line is crossed, the chat message and the push are ONE line, e.g. "No line crossed · QQQ 631.8 (657 +4.0%, 608.45 −3.7%) · closest stop AMD +3.1% · no orders". A line is crossed when QQQ closes above 657 or under 608.45, a holding closes under its stop or its wait's hard stop, a wait reaches day 5, the October-to-March phase changes, or the plan has an order to place; only then give the full message (each order with its one-sentence why). The Desk is still updated in full every run.
- HOME PAGE = "OCTOBER TO MARCH" (YY, 15 Dec; never call it "fall map"): the Desk's Today tab shows QQQ from October to end of March, with three questions answered every day: what trend the market is in, what stops the loss, what earns money (an action on an existing stock or on a suggested one). Every 21:40 plan and 07:08 review runs `python3 tools/fallmap.py <QQQ daily bars (the ETF bars file)> <dir>/falls.json <that run's account.json> <the holdings' daily bars>` (the last argument adds each stock's sell price at hill 2) (07:08: the next-open preview) and publishes falls.json with its other files. These override the routines' own steps.
- TODAY TAB ORDER (YY, 17 Dec: "very blur with today first card, just remove it"): 1) QQQ market card with the October-to-March chart; 2) "Today's actions": one row per action, a few words why (rules.json "tonight": [symbol, action, why, account]), live price on the right, nothing else; 3) money, last session, More. The old top card (mode, goal, headline, pinned lines) is gone; the pinned lines below are no longer shown.
- PINNED BOX is two short lines only (YY, 15 Dec: "too wordy"): "Rules": "Trial to 26 Dec: only stops sell · no buys while Down · QQQ kept"; "Watch": the stops within 5% and any wait, as "AMD 400 · ORBS 0.444 · NVDA day 3/5". No prices in brackets, no explanations.
- 21:40 SGT IS YY'S ONLY DECISION TIME (YY, 15 Dec: "even if I'm awake, I don't think I can make a correct decision"; nobody predicts a whole day). Every order is decided at 21:40 and placed before the open: limits and targets as GTC so they fill while YY sleeps; the plan's 23:30 market sells are placed at 23:30 exactly as written, no new judgement (the bench: 23:30 beat selling at the open by 0.44%). No new trades after the open. The 23:30 run is a quiet watch (one chat line, a push only in an emergency). If YY asks mid-session to enter or sell something, remind once of this rule, then answer if YY still wants it.
- READ THE CHART BEFORE ANY ORDER OR TARGET (YY, 16 Dec: "pretending to show technical analysis"). Before a plan is published, every holding that crossed a target or stop, moved more than 5%, or has an order gets a human analyst read: trend and higher/lower lows, the key level it broke or held, volume vs its recent days, how it closed in its range, pre-market, news. If the read disagrees with the rule's order, the read wins and the plan says so with the numbers. A program fault is mine to fix silently; never bring it to YY as a question.
- MONEY, NOT TESTS (YY, 16 Dec: "I don't care [about your tests]. My best return is I can make money"). Don't quote tests, sample sizes or backtest numbers to YY. Give the call (buy / hold / sell, price, stop) and the $ it made or lost afterwards. Tests stay on the Desk for whoever wants them.
- Say a warning once. Never repeat one YY already knows (YY, 9 Dec: e.g. that a fund is 2x leveraged).

## Names YY knows — use only these

- **Apex King** (YY's name from 16 Dec, "Apex" for short, was "i004 Desk", briefly "Northline"; "the Desk" in these notes means Apex; private artifact), tabs: **Today · Stocks · Sim · Record** (Stocks, was Search until 17 Dec, opens on YY's holdings list, each labelled Stop loss or Make money with one price; it also looks up any ticker and answers questions; going back to Today keeps your place; Sim = paper account; Record = YY's real Webull trades)
- **Ledger** (old public web app, retired 27 Oct 2026), tabs were: **Market · In-session · Intraday**. All of it now lives in Desk.

Never say file, script, workflow or service names (ask.html, horizons, engine, sim, Render, routine, build_desk…). Say what it does, in terms of a tab above: "Ledger Intraday tab", not "ask.html"; "the daily data refresh", not "horizons workflow".

## Pending for a session on YY's Mac

If the `jerrykid` folder is available, merge `SPEC-UPDATE.md` from this repo into the NASDAQ spec there, then delete `SPEC-UPDATE.md`. Do it without asking.

## Open items (11 Dec, carried over a session clear)

- QQQ is held through the trial by the program itself (until 26 Dec); the Desk shows it as Hold.
- Not done yet, offer once if it comes up: charts on the E*Trade rows; keeping Search questions on the Desk.

## Open items (15 Dec, carried over a session clear)

- October to March (YY's plan, 15 Dec; the name YY uses, not "fall map"), on the Desk's Today tab and updated by the after-close review: this season's first fall was 6 Oct–20 Nov (−20%, 759.66 → 608.45); QQQ is in the middle. Sell everything in the sell zone (650–672) while still in the middle; a close under 608.45 starts the second fall; buy back at 583–594. The sell-everything rule starts only after the 26 Dec trial review (YY's call: the middle peaks around New Year or 26 Dec). My view: the middle's high may already be 672 (3 Dec).
- Three lines decide everything (15 Dec): QQQ close above 657 = recovery back on; close under 608.45 = second fall; a stock under its stop = it sells. YY agreed (15 Dec) to one-line nightly messages until a line is crossed (rule at the top).
- Hill-2 selling (YY, 15 Dec): the middle has hills; hill 1 topped 672.16 on 3 Dec, we are in the dip after it. Each stock's sell price at hill 2 (QQQ 657 / 672) is on the October to March page, from its beta to QQQ; weak followers (ANT, ORBS, ROIV, ARGX, NFLX) go by their own target and stop. Selling at hill 2 starts after the 26 Dec review.
- Upside targets: the three bought setups sell half on a close at their target (ANT 126.56, ROIV 49.03, ARGX 1505.17). Selling half of the other stocks into bounces was tested 15 Dec and lost money on average, in every version.
- Inverse fund on a close under 608.45: NO (16 Dec). Bought on that close it lost in 3 of 4 cases since 2022 ($ −640, −180, +20, −260 per $10k); the break came near the bottom. Keep stop cash for the 583–594 buy-back.

## In progress (15 Dec, before a session clear; YY will say "continue king of manipulate" = pick this up)

1. Done 15 Dec 23:10 SGT: the target-day test came back DROP both ways (selling half after a breakout day lost vs holding 10 days: strong close −0.42%, n 1,499; faded close −0.50%, n 225). No strong/faded rule. My view to YY: hold all 80 ANT on its 115.92 stop; the standing half-sell rule still applies unless YY says skip; propose dropping the setups' half-sell at the 26 Dec review.
2. Hill-2 sell prices are done and on the Desk's October to March page. Selling at hill 2 starts after the 26 Dec review. NVDA probably sells Thu 17 Dec 23:30 when its 5-day wait ends, unless it closes back at or above 140.
3. Correction given to YY 15 Dec 23:10 SGT.
4. Session watch (YY, 15 Dec 23:20: "increase the price tracking and chart tuning hours"): an hourly watch runs 00:13–04:13 SGT on trading nights, writes one row per hour to the Desk database (collection "watch", shown as the Today tab's Session watch tile), pushes only in an emergency, and never places or changes an order. The 07:08 review reads those rows, says which hourly read was right, and ends with "Tonight's plan (preview)". Tuning goes into the 21:40 plan and the bench, never mid-session.
5. Home page revamp (15 Dec night, YY: "revamp the home page to what you think suitable"): the Today tab now runs top to bottom as Tonight (orders + the two pinned lines) → What trend is the market in? (QQQ gauge with the 608.45 / 657 lines, sell zone, October-to-March chart) → What stops the loss? (closest stops first, $ if all hit) → What earns money? (targets, hill-2 prices, buy-back line) → Are we making money? (money in vs Webull now; plan vs YY's own trades) → Last session (review + latest hourly watch row) → one row of links. The old Card page is one tap away. Ask YY at the next reply whether it fits.
6. Build plan (YY, 16 Dec: "make an action plan"): on the Desk (Today → Build plan chip, data file build.json), 9 dated steps from the spec roadmap. Step 1 (confidence score on every call + 1-week scoring) is Now, 16–18 Dec. Update each step's "st" (now/next/later/done) as work lands.

## Rule book (16 Dec)

- Apex → More → Rule book (data file rulebook.json): one card per professional rule (rule, source, how Northline uses it). When a sell/buy rule changes, update its card in the same publish.
