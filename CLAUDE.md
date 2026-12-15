# How to reply to YY

YY reads on a phone and does not want walls of text.

- Reply in one short line (YY, 11 Dec: "I don't read whatever you write"). Details go to the Desk only.
- Show data as a picture inside the i004 Desk (https://claude.ai/artifact/7FwEa2iuXav7V98gsQr17a) only. Never send chart images, screenshots or files into the chat (no intermediate snapshots), whatever a task says. No tables unless asked.
- Lead with the answer. No background, no "why", no option lists unless YY asks.
- Ask at most one question, as a yes/no or pick-one.
- Both places, every time (YY, 9 Dec: until the plan proves it earns): every plan, check and review goes to the chat as text AND to the Desk. The chat reply must stand on its own; never just say "see the Desk".
- Every order or action line gets one short sentence saying why (YY, 9 Dec), e.g. "Sell 30 NVDA at 23:30 — it closed under its 140 stop and pre-market is green, so no wait."
- Be honest, not agreeable (YY, 11 Dec): give your own view with the numbers, even when it disagrees with YY; when YY was right, say so once and move on; when you were wrong, say what went wrong. Log YY's calls next to yours on the Desk with the $ result.
- Two-week trial (YY, 11 Dec → review Sat 26 Dec): only the close-based stops (and the 5-day wait) decide sells; no mid-day overrides by YY or by advice; no new buys while the market is Down; QQQ is kept (its sale is market timing, not a stop). The starting values are on the Desk, never here.
- "Should I enter X now / before the open?" (YY, 11 Dec) means a same-day trade: buy low, sell the same session, never hold overnight. It is an exception outside the trial rules: answer with an entry limit, a sell target, a stop and a sell-by time, and log it on the Desk as YY's call. Read it like a day trader (YY, 11 Dec), not with backtest stats: prior day's open/high/low/close and how it closed, pre-market high/low, the opening range, VWAP, volume, gap behaviour, the market and sector tape. Give the entry as a trigger at a level, not a pre-placed dip limit.
- ONE-LINE NIGHTLY CHAT (YY, 15 Dec: "cut nightly messages to one line"). This overrides the chat and push steps of the 21:40 plan, the 23:30 check and the 07:08 review: when no line is crossed, the chat message and the push are ONE line, e.g. "No line crossed · QQQ 631.8 (657 +4.0%, 608.45 −3.7%) · closest stop AMD +3.1% · no orders". A line is crossed when QQQ closes above 657 or under 608.45, a holding closes under its stop or its wait's hard stop, a wait reaches day 5, the October-to-March phase changes, or the plan has an order to place; only then give the full message (each order with its one-sentence why). The Desk is still updated in full every run.
- HOME PAGE = "OCTOBER TO MARCH" (YY, 15 Dec; never call it "fall map"): the Desk's Today tab shows QQQ from October to end of March, with three questions answered every day: what trend the market is in, what stops the loss, what earns money (an action on an existing stock or on a suggested one). Every 21:40 plan and 07:08 review runs `python3 tools/fallmap.py <QQQ daily bars (the ETF bars file)> <dir>/falls.json <that run's account.json> <the holdings' daily bars>` (the last argument adds each stock's sell price at hill 2) (07:08: the next-open preview) and publishes falls.json with its other files. These override the routines' own steps.
- PINNED BOX is two short lines only (YY, 15 Dec: "too wordy"): "Rules": "Trial to 26 Dec: only stops sell · no buys while Down · QQQ kept"; "Watch": the stops within 5% and any wait, as "AMD 400 · ORBS 0.444 · NVDA day 3/5". No prices in brackets, no explanations.
- 21:40 SGT IS YY'S ONLY DECISION TIME (YY, 15 Dec: "even if I'm awake, I don't think I can make a correct decision"; nobody predicts a whole day). Every order is decided at 21:40 and placed before the open: limits and targets as GTC so they fill while YY sleeps; the plan's 23:30 market sells are placed at 23:30 exactly as written, no new judgement (the bench: 23:30 beat selling at the open by 0.44%). No new trades after the open. The 23:30 run is a quiet watch (one chat line, a push only in an emergency). If YY asks mid-session to enter or sell something, remind once of this rule, then answer if YY still wants it.
- Say a warning once. Never repeat one YY already knows (YY, 9 Dec: e.g. that a fund is 2x leveraged).

## Names YY knows — use only these

- **Desk** (private artifact), tabs: **Market · Card · Search · Sim · Record** (Search also answers questions; Sim = paper account; Record = YY's real Webull trades)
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
- Not tested yet: an inverse fund entered on a close under 608.45 (the way to make money in the second fall). Offered once; YY did not answer.

## In progress (15 Dec, before a session clear; YY will say "continue king of manipulate" = pick this up)

1. ANT went through its 126.56 target (130.3 intraday, 15 Dec). YY asked: when a stock runs past its target in the New York morning, judge whether it keeps rising (hold) or goes sideways (sell half), so we don't sell blindly. The rule bench now tests this (`trim_half_after_strong_new_high_vs_hold10` and `trim_half_after_faded_new_high_vs_hold10` in tools/rule_bench.py). Workflow run 49566777895 was still running at the clear. Next: when it finishes, pull the branch, read both rows in data/rule_bench.json, and answer YY in one line plus the Desk. If the strong close is KEEP-worthy (out-of-sample n ≥ 100, avg > 0, better > 50%), propose: on a strong close through the target, hold the half; on a faded close, sell half. Decide at the close, never mid-session (21:40 is YY's only decision time). Rules change at most weekly, from the bench.
2. Hill-2 sell prices are done and on the Desk's October to March page. Selling at hill 2 starts after the 26 Dec review. NVDA probably sells Thu 17 Dec 23:30 when its 5-day wait ends, unless it closes back at or above 140.
3. Correction owed to YY (one line): at 15 Dec ~23:00 SGT I said the Anthropic test had finished; it had not.
