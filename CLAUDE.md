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
- NO APPROVAL QUESTIONS FOR MY OWN FIXES (YY, 22 Dec: "if its broken, why we dont fix? ... decide how we go on without stupid question asking for approval"). When my program, the data refresh or Apex breaks, I fix it, merge it into the live version (main) and rerun it myself, then tell YY in one line what broke and that it is fixed. I ask YY only about money: buy, sell, hold, a stop or a target. I still never place, change or cancel orders.
- Say a warning once. Never repeat one YY already knows (YY, 9 Dec: e.g. that a fund is 2x leveraged).

## Names YY knows — use only these

- **Apex King** (YY's name from 16 Dec, "Apex" for short, was "i004 Desk", briefly "Northline"; "the Desk" in these notes means Apex; private artifact), tabs: **Today · Stocks · Sim · Record** (Stocks, was Search until 17 Dec, opens on YY's holdings list, each labelled Stop loss or Make money with one price; it also looks up any ticker and answers questions; going back to Today keeps your place; Sim = paper account; Record = YY's real Webull trades)
- **Ledger** (old public web app, retired 27 Oct 2026), tabs were: **Market · In-session · Intraday**. All of it now lives in Desk.

Never say file, script, workflow or service names (ask.html, horizons, engine, sim, Render, routine, build_desk…). Say what it does, in terms of a tab above: "Ledger Intraday tab", not "ask.html"; "the daily data refresh", not "horizons workflow".

## Pending for a session on YY's Mac

If the `jerrykid` folder is available, merge `SPEC-UPDATE.md` from this repo into the NASDAQ spec there, then delete `SPEC-UPDATE.md`. Do it without asking.

## Current state (22 Dec; replaces the 11 Dec and 15 Dec open items)

- Three lines decide: QQQ close above 657 = recovery on; under 608.45 = second fall; a stock closing through its stop sells. Below 650 is the hill-2 trigger.
- Hill-2 selling is ON now (YY, 18 Dec 22:50 SGT: "we aim hill 2 price now, even if there is hill 3, we can buy in for another round"): GTC limit sells at each QQQ follower's hill-2 price (from the October to March page, beta to QQQ); a QQQ close under 650 sells the followers at 23:30 the next session. Weak followers (ANT, ORBS, ROIV, ARGX, NFLX) go by their own target and stop. Buy back between hill 2 and hill 3, or at 583–594 in the second fall.
- Hills: hill 1 topped 672.16 on 3 Dec; hill 2 reached 681.60 intraday on 21 Dec (close 677.99). A close under 650 confirms hill 2 is done.
- QQQ itself was sold 18 Dec (10 at 670); "QQQ kept" in the trial rule no longer applies.
- YY's own calls in force: JEPQ kept (no hill-2 sell); ORCL sells only at 129.50, all on a close under 116.49; ORBS sell 10,000 at 0.60 GTC, no new buy.
- Targets: ANT 178.64, ROIV 49.03, ARGX 1505.17; a close there re-reads the chart (no automatic half-sell).
- Inverse fund on a close under 608.45: NO. Keep stop cash for the 583–594 buy-back.
- 26 Dec review agenda: (1) a stop should not sell a stock already far under it after a sharp fall; wait for the first bounce (NVDA sold 7–16 Dec at 124–132 cost about $2,300 vs 21 Dec); (2) drop the setups' half-sell for good.
- Session watch: hourly 00:13–04:13 SGT on trading nights, one row each to the Desk "watch" collection, push only in an emergency, never touches orders. The 07:08 review grades those rows and ends with "Tonight's plan (preview)".
- Build plan on the Desk (build.json): update each step's "st" as work lands.
- Not done, offer once if it comes up: charts on the E*Trade rows.

## Maintenance timing (YY, 22 Dec: keep the chat and me healthy; time, event and size triggers)

- CLEAR THIS CHAT, NEVER START A NEW ONE: the 21:40 plan, 23:30 check, hourly watch, 07:08 review and the 26 Dec review all fire into this session. A new chat would leave them writing to the old one.
- Never clear or tidy between 21:40 and 07:30 SGT on a trading night.
- Time: daily, the 07:08 review refreshes "Current state" if anything changed. Weekly, Saturday about 10:00 SGT: tidy these notes, check Apex matches them, write status into jerrykid if YY's Mac is connected, then tell YY in one line "clear the chat now". Monthly, the first Saturday: check every routine's wording against these notes and fix the old wording (today the 21:40 one still says "5-day wait" and "no images"; these notes win until then), and trim old Desk data.
- Event, at once in the same turn: YY makes a call or changes a rule (notes + Apex rule book + the routine wording); a line is crossed or the October-to-March phase changes (rewrite "Current state"); I give a wrong fact that came from an old note (fix the note); something breaks (fix it, one line to YY). After the chat is summarised, re-read these notes and Apex's rules.json and account.json before the next price, order or plan.
- Size: these notes over about 60 lines, or the chat summarised twice in a day, means a tidy and a clear at the next safe time.

## Rule book (16 Dec)

- Apex → More → Rule book (data file rulebook.json): one card per professional rule (rule, source, how Northline uses it). When a sell/buy rule changes, update its card in the same publish.
