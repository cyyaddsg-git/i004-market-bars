# NASDAQ spec: restructured, 16 Dec 2026

Merge into the NASDAQ spec in the Mac `jerrykid` folder, then delete this file. This version **replaces the spec's
structure**: Goals → Engines → Presents, with each part tied to the code that builds it, the data it reads and writes,
how it is measured, and what is still missing. The dated change log from 26 Oct to 15 Dec is kept, shortened, in §8.

How to use this spec in development:
- Every part has an ID (G1, E3, P2…). Name the ID in each commit, task and Desk note that changes that part.
- A part is **done** only when its "Measured by" line has a result on the Desk, not when its code runs.
- A rule changes only after the rule bench (§5.3) says KEEP: out-of-sample n ≥ 100, average > 0, better > 50%.
- Status words: **live** (runs every day), **partial** (some of it runs), **planned** (no code yet).

---

## 1. Goals

### G1. Predict each stock: 1D, 1W and 1M direction and a target price, at over 70% accuracy

| Horizon | Call | Target price | Measured now (out of sample) |
|---|---|---|---|
| 1D | up / down | day range (band) | direction 51% (base 51%), 80% range held 80% |
| 1W (5 sessions) | up / down | week range | direction 52% (base 52%), 80% range held 81% |
| 1M (20 sessions) | up / down | month range | direction 52% (base 52%), 80% range held 82% |
| 1Y | (context only) | none | direction 59% |

Honest gap: no horizon is near 70% on direction. A coin is 50%. Published research and our own tests both say a
call on **every stock every day** will not reach 70%. The path that can:

1. **Confidence gate.** Each call gets a calibrated probability (the share of past calls at that score that were right).
   Only calls at ≥ 70% are shown as a prediction; the rest read "no edge today". Report two numbers per horizon:
   accuracy of the shown calls, and **coverage** (share of stock-days that got a call). Goal: accuracy ≥ 70% at coverage ≥ 20%.
2. **Ranges before points.** The target price is a range with a stated hit rate (the band is already 78% at 1D).
   A single price is shown only as the middle of the range.
3. **Score every call.** Every published call is logged before the move and settled after it (no back-filling).

Built by: `engine/horizons.py` (1D/5D/1M read: MA20 + ATR14 + hysteresis), `engine/build_horizons.py` (prebuild for
~250 names), `engine/predictions.py` (log + settle), `engine/score.py` (accuracy per horizon).
Data: `docs/h/*` (published reads), `data/predictions.csv` (the record), `engine/accuracy.json` (per stock).
Measured by: settled accuracy and coverage per horizon on the Desk (Sim tab), refreshed daily.
Confidence test (16 Dec, `tools/confidence.py bench`, 27 large stocks + QQQ, fit to end-2024, judged 2025–Dec 2026,
~13,000 calls per horizon): a model on trend, moves, ATR and the QQQ trend gives **no direction edge out of sample**
at any horizon (stated 72% came true 53% at 1M; a monthly rolling refit did no better). **No 70% gate exists** on
price data alone. The **range** is the honest 70%+ claim: close ± k·ATR·√days held 80–82% at 1D/1W/1M (k 0.88/0.95/1.04).
Rule from now: a call's shown confidence is capped at what its bin earned out of sample (≈51–58%); the range carries the 80%.
Status: **partial**. Calls and scoring live for 1D/1M; 1W measured in the bench, not yet logged nightly; no direction gate.
Next: (a) log each holding's 1D/1W/1M call + 80% range nightly and settle them (1W every Saturday 07:08);
(b) show the range ("8 in 10") and the capped confidence on Search and Today; (c) bench new inputs one at a time —
earnings dates, volume, sector, news tone — and keep one only if it creates a gate (≥70% on ≥100 calls out of sample).

### G2. Predict the market: 1D, 1W, 1M and 1Y direction, read against the past 2–5 years

| Horizon | Built by | Reference |
|---|---|---|
| 1D | regime + pre-market read in the 21:40 plan | last 10 closes vs the 20-day |
| 1W–1M | regime (`tools/desk_engine.py regime`), October-to-March map (`tools/fallmap.py`) | this season vs 2024–25 and 2025–26 |
| 1M–6M | `tools/outlook.py` | every year since 2011 replayed from the last month-end |
| 1Y | 200-day trend + outlook band | 15 years of monthly closes |

Three lines decide the market call today: QQQ close above 657 = recovery on; close under 608.45 = second fall; the
20-day (648.96) = Down ↔ Base.
Data: `data/qqq_monthly.json`, `data/qqq_seasons.json`, Desk `falls.json`, `outlook.json`.
Measured by: same log-and-settle as G1, on QQQ only, per horizon. Status: **partial** (calls live; not scored).
Next: log the market call nightly into `predictions.csv` as symbol QQQ and score it like a stock; extend the season
map from 2 to 5 past seasons (2021–22 to 2025–26) so the fall sizes come from 5 cases, not 2.

### G3. Turn predictions plus the user's investment style into one daily action per stock

Inputs: G1 and G2 calls, the holdings (Webull live + E*Trade), the chosen style, the rules in force (§6).
Styles (Desk goal picker): **Careful · Balanced · Bold · Risk-taker** — each sets risk per trade, stock cap per regime,
stop width and how fast the plan buys back. Backtest per style on the Desk (return, worst fall, vs QQQ).
Output: one action per stock (Hold / Sell at close-stop / Sell half at target / Buy setup), each with the exact
Webull order (type, quantity, price, GTC/DAY) and one sentence of why.
Built by: `tools/nightly.py` (whole plan, same prices → same orders), `tools/setups.py` (buy setups),
`tools/preopen_plan.py` (pre-open action/target/stop), `tools/desk_engine.py check` (refuses a plan that disagrees with itself).
Data: Desk `account.json` and `plan-careful|balanced|bold|risk.json`.
Measured by: Record (YY's real trades vs plan), plan-buys scorecard, plan vs YY's own calls in $.
Status: **live**.

---

## 2. Engines

### E1. Chart drawing and projection
Draws exactly what the engines decide on, nothing decorative, and projects forward with ranges, not lines.
- Stock chart + levels: `engine/chart.py` (trend levels, stop, target, ladder).
- Ranges 1D/1W/1M: `engine/horizons.py`.
- Intraday: `engine/intraday.py` (opening range, VWAP, entry line), `engine/session.py` (in-session card).
- Market: `tools/fallmap.py` (October to March, hills, hill-2 sell prices per stock), `tools/outlook.py` (6-month band).
- Hourly session watch (00:13–04:13 SGT): price vs stop, VWAP, range position → Desk database `watch`.
Scheduled: **Session watch** — hourly 00:13–04:13 SGT, Tue–Sat · **October to March refresh** — inside the 07:08 review, Tue–Sat · **Engine levels refresh** — 06:30 SGT, Tue–Sat.
Status: **live**. Next: one shared chart component on the Desk (same axes, colours and markers on Today, Search, Sim).

### E2. News compilation and summarization
- Morning refresh (09:25 SGT): market headlines + per-stock headlines for every holding → Desk `news.json`.
- Summary: the plan's "News" reason and Search's "Claude's read" (verdict + 3 bullets), always dated and sourced.
Scheduled: **Desk data + news refresh** — 09:25 SGT, Mon–Fri.
Status: **partial**. Collects and summarizes; does not yet tag cause (earnings, rating change, macro, lockup) or tone.
Next: (a) tag each item {cause, tone −1..+1, stocks}; (b) feed tone into the G1 bench as a feature — kept only if it lifts gated accuracy; (c) an "unexplained move" flag when a holding moves > 2 ATR with no dated story.

### E3. Stock-analyst advisor → action cards
Reads like a human analyst: trend, levels, setups, Street view (ratings, targets, money flow, earnings dates), news,
then writes the action card. It may only restate the plan for a held stock and disagree in the RISK line.
- Nightly plan 21:40 SGT (YY's only decision time), 23:30 quiet watch, 07:08 review with "Tonight's plan (preview)".
- Same-day trade answer ("should I enter X now?"): entry trigger, target, stop, sell-by time; logged as YY's call.
Built by: `tools/nightly.py`, `tools/setups.py`, `tools/desk_engine.py`, the scheduled plan/watch/review runs.
Scheduled: **Nightly plan** — 21:40 SGT, Mon–Fri · **Quiet watch** — 23:30 SGT, Mon–Fri · **After-close review** — 07:08 SGT, Tue–Sat · **Trial review** — once, Sat 26 Dec 09:00 SGT.
Status: **live**. Next: the card shows G1's confidence next to each action.

### E4. Psychologist advisor (planned)
A coach for decision habits, not a clinical service. Watches YY's trading record and listens to YY's questions; gives
short, practical advice that makes decisions steadier.
- Inputs: Record (real fills vs the plan and vs the close), YY's calls log, time of each trade (SGT), messages to the Desk.
- Detects patterns, each with its $ cost: selling before the close, mid-session overrides, chasing after a gap,
  moving a stop down, repeated questions on the same stock within a day, trading after a loss.
- Gives: (a) a weekly habit note (one pattern, its $ cost, one change to try); (b) an in-the-moment reply when a
  question arrives outside 21:40 ("this is a mid-session decision; your record on those is −$X; the plan is Y");
  (c) pre-commitment: the 21:40 rule, a short checklist before any order outside the plan.
- Measured by: $ of plan-breaking trades per week, falling; YY's own rating of confidence (1–5, optional, weekly).
Built by: nothing yet. Parts exist: Record tab, YY's calls log, the 21:40-only rule.
Next: (a) a pattern scan over `record.json` + Webull order history; (b) a "Habits" section in the advisor window; (c) weekly note in the 07:08 Saturday review.
Scheduled (planned): **Habit note** — weekly, inside the Saturday 07:08 review (first Sat 9 Jan).

### Supporting engines
- **E0 Data:** `engine/feed.py` (Webull SDK, one auth path), `fetch.py` + bars workflow (daily bars), `api/app.py` (live bars for the pages), Webull live in the Desk.
  Scheduled: **Data chain** (daily bars → ranges → settle → card) — dispatched by the 07:08 review, Tue–Sat · **API warm-up** — every 10 min, 21:00–06:00 SGT, Mon–Fri.
- **E5 Scoring and bench:** `engine/predictions.py`, `engine/score.py`, `engine/sim.py` (paper book from 27 Aug, $100k), `tools/rule_bench.py` (one fixed test for every rule), `tools/backtest_setups.py`.
  Scheduled: **Settle + score** — in the 07:08 data chain, Tue–Sat · **Rule bench + backtest** — on every push of a rule file (no clock).
- **E6 Desk builder:** `tools/build_desk.py` and the scheduled runs that publish the Desk files.
  Scheduled: **Desk data + news refresh** — 09:25 SGT, Mon–Fri · **Engine levels refresh** — 06:30 SGT, Tue–Sat · every 21:40 / 07:08 run republishes its own files.

### E7. Agent health: memory, state and the conversation (22 Dec)

Why: rules were patched into four places (agent notes, this spec, the job prompts, the pinned box) and drifted;
long chats get summarised and lose detail; the agent asked YY about its own faults. YY: "keep agent thinking and
conversation healthy".

**One source per kind of fact**
| Fact | Only source | Shown in |
|---|---|---|
| YY's standing rules (active + retired with dead phrases) | `state/rules.json` | CLAUDE.md and §6 here (generated by `tools/health.py sync`) |
| Current state: lines, hills, YY's calls per stock, agenda, pending, faults | `state/now.json` | the brief; Apex |
| My mistakes, cause, fix | `state/lessons.json` | the brief (last five) |
| Each scheduled job's steps | `ops/*.md` | the job prompt is a one-line pointer |

**Engine** `tools/health.py`: `sync` regenerates the rule blocks · `brief` prints the state, calls, agenda, last
lessons and the check result (read at session start, after a summary, first in every job) · `check` fails on: a
generated block out of date, a retired rule's dead phrase in any live document, a hand-written dated rule outside the
block, `now.json` older than 4 days, an ops file missing or not starting with the brief, a malformed rule or lesson.

**Loop**
- Every turn: answers come from the brief plus fresh Webull prices, never from chat memory.
- Event, same turn: YY's call or rule → `rules.json` + sync + Rule book; state change → `now.json`; my mistake →
  `lessons.json`; a fault → fix, merge, rerun, one line to YY.
- Daily (07:08): rewrite `now.json`, run `check`, fix every FAIL.
- Weekly (Saturday after the review, `ops/weekly.md`): merge and retire rules, match Apex, fix job steps, a lesson
  that repeated changes a rule or step (not the note), then one line to YY: clear the chat now.
- The conversation: one long chat that every job reports into. Clear it (never start a new one) at the weekly tidy
  or after two summaries in a day, never 21:40–07:30 SGT on a trading night. Big data goes to files and is read by
  scripts; jobs write detail to Apex and one line to the chat.

---

## 3. Presents (the Desk)

### P1. Look: dark blue theme and logo
Default dark blue ground (navy), with a light theme that follows the phone. One accent for actions, red/green only for
money. Name: **Apex King** (YY, 16 Dec; briefly Northline, then Apex). A small north-arrow-over-a-line mark in the header and as the app icon.
Status: **done** 16 Dec (renamed Apex, arrow mark in the header, compass home-screen icon, previous dark palette kept: YY, 16 Dec, "the previous dark blue is better"; a navy version was tried and reverted).

### P2. Today: market, holdings, potential buy-ins
Top to bottom: Tonight (orders + two pinned lines) → What trend is the market in? (QQQ gauge with 608.45 / 657 and
the sell zone, October-to-March chart) → What stops the loss? (closest stops first, $ if all hit) → What earns money?
(targets, hill-2 prices, buy-back line) → **Potential buy-ins** (setups that pass the regime, with entry, stop, target;
"none while Down" otherwise) → Are we making money? → Last session (review + hourly watch).
Status: **live** (15 Dec), except a separate potential buy-ins block (today folded into "What earns money").

### P3. Financial advisor window
One window that holds the conversation with both advisors: E3 for "what do I do with X", E4 for "should I, now?".
Answers cite the plan, the numbers and the record; they never change tonight's orders.
Status: **partial** (Ask box answers questions; no history, no E4).

### P4. Records, analysts, simulation
- Record: YY's real trades vs the close and vs the plan; plan-buys scorecard; money in vs worth now.
- Analysts: Search — one stock: price, G1 calls with confidence, levels, Street view, news and Claude's read.
- Simulation: Sim — paper account and per-horizon accuracy (G1/G2 measurement lives here).
Status: **live**.

Tab map (now → presents): Today = P2 · Search = P4 analysts · Sim = P4 simulation · Record = P4 record · Ask = P3.

---

## 4. Scheduled work (every job, SGT; US trading days unless noted)

Times in SGT (UTC+8, no daylight saving). The 21:40 plan is pinned to 08:40 New York time, so it moves to 20:40 SGT
when US daylight saving starts (Sun 14 Mar 2027). "Tue–Sat" SGT = the morning after a US session.

| Brief name | Repeat pattern | Cron | Engines | What it does |
|---|---|---|---|---|
| Engine levels refresh | 06:30, Tue–Sat | `30 22 * * 1-5` UTC | E1 E6 | rebuilds the Desk's market levels from the latest ranges |
| After-close review + data chain | 07:08, Tue–Sat | `8 7 * * 2-6` SGT | E0 E1 E3 E5 | dispatches daily bars → ranges → settle → card; review, Record, October to March, tonight's preview; reads the hourly watch rows |
| Desk data + news refresh | 09:25, Mon–Fri | `25 1 * * 1-5` UTC | E0 E2 E6 | market, track and news files for the Desk |
| Nightly plan | 21:40, Mon–Fri (08:40 ET) | `40 8 * * 1-5` New York | E3 G3 | **the only decision time**; every order decided, GTC limits placed before the open |
| Quiet watch | 23:30, Mon–Fri | `30 23 * * 1-5` SGT | E3 | places only the plan's 23:30 sells as written; one chat line |
| Session watch | hourly 00:13–04:13, Tue–Sat | `13 0-4 * * 2-6` SGT | E1 | one Desk `watch` row per hour; pushes only in an emergency; never touches orders |
| API warm-up | every 10 min, 21:00–06:00, Mon–Fri | `*/10 13-21 * * 1-5` UTC | E0 | keeps the live price service awake for the Desk's intraday views |
| Rule bench + backtest | on every push of a rule file | (push) | E5 | one fixed test for each rule; KEEP/DROP verdict |
| Weekly tidy | Sat, after the review | (in the 07:08 job) | E7 | rules, state, job steps and Apex matched; health check; "clear the chat now" |
| Trial review | once, Sat 26 Dec 09:00 | one-shot | E3 E5 | two-week trial verdict; decides the half-sell and hill-2 rules |
| Intraday / session cards | on demand | (manual) | E1 | rebuilt when asked |
| ~~Pre-open alert~~ | retired (was 08:46 ET) | — | — | folded into the 21:40 plan |

Known issue: the 06:30 levels refresh runs before the 07:08 chain rebuilds the ranges, so it shows the previous
session's levels until 09:25. Fix: move it to 07:40, or fold it into the 07:08 chain.
Planned additions: **Weekly scoring** (1W calls settled, Sat 07:08, step 1) · **Habit note** (weekly, Sat 07:08, from 9 Jan).

Chat replies: one line when no line is crossed; full message (each order with its why) when one is.

---

## 5. Data and checks

### 5.1 Desk files
`account.json` (plan + holdings) · `plan-*.json` (per style) · `market.json` · `track.json` · `news.json` ·
`record.json` · `recap.json` · `outlook.json` · `rules.json` (pinned box) · `falls.json` (October to March) ·
`two.json` (next two weeks) · `bench.json` (rule tests + notes) · database `watch` (hourly rows), `settings/goal`.

### 5.2 Repo data
`data/bars.csv` · `data/predictions.csv` · `data/rule_bench.json` · `data/backtest_setups.json` ·
`data/qqq_monthly.json` · `data/qqq_seasons.json` · `data/book.json`, `data/orders.csv` (paper book).

### 5.3 Checks before anything ships
- Agent health: `tools/health.py check` prints "health: OK" (E7) before every commit of rules, state or job steps.
- Plan checker: `tools/desk_engine.py check` must pass before every Desk publish.
- Rule bench: KEEP only if out-of-sample n ≥ 100, average > 0, better > 50%. Current: 3 kept, 8 dropped.
- Prediction record: calls are logged before the move; settled calls are never edited.

---

## 6. Rules in force

Generated from `state/rules.json` (E7); talk and ops rules are in CLAUDE.md.

<!-- rules:begin (generated by tools/health.py sync from state/rules.json; do not edit here) -->

### Trading rules

- 21:40 SGT is YY's only decision time. Every order is decided then and placed before the open, limits as GTC. The plan's 23:30 sells are placed at 23:30 exactly as written. No new trades after the open, by YY or by me. If YY asks mid-session, remind once, then answer if YY still wants it. [r-decide, YY 15 Dec: "even if I'm awake, I don't think I can make a correct decision"]
- A stop sells only on a confirmed break at the close: a close 3% or more under the stop, or two closes in a row under it. It then sells at 23:30 SGT the next session. [r-stop, YY 16 Dec]
- Hill-2 selling is on. GTC limit sells at each QQQ follower's hill-2 price (October to March page). A QQQ close under 650 sells the followers at 23:30 the next session. Weak followers (ANT, ORBS, ROIV, ARGX, NFLX) go by their own target and stop. Buy back between hill 2 and hill 3, or at 583-594 in the second fall. [r-hill2, YY 18 Dec: "we aim hill 2 price now, even if there is hill 3, we can buy in for another round"]
- QQQ close above 657 = recovery on. Close under 608.45 = second fall: no inverse fund; keep the cash for the 583-594 buy-back. [r-lines, YY 15 Dec]
- No new buys while the market is Down. [r-down, YY 11 Dec]
- A close at a setup's target (ANT, ROIV, ARGX) means a fresh chart read and a new stop; no automatic half-sell. [r-target, YY 16 Dec]
- Read the chart before any order or target: trend and higher or lower lows, the level it broke or held, volume vs its recent days, where it closed in its range, pre-market, news. If the read disagrees with the program's order, the read wins and the plan says so with the numbers. [r-chart, YY 16 Dec: "pretending to show technical analysis"]
- That question means a same-day trade, never held overnight, outside the other rules. Answer like a day trader (prior day's range and close, pre-market range, opening range, VWAP, volume, gap, market and sector tape): an entry trigger at a level, a sell target, a stop, a sell-by time. Log it on Apex as YY's call. [r-daytrade, YY 11 Dec: "should I enter X now / before the open?"]
- I never place, change or cancel orders. YY places every order. [r-noorders, YY 21 Nov]

### Apex (the Desk)

- Today tab, top to bottom: 1) QQQ card with the October-to-March chart, answering every day what trend the market is in, what stops the loss, what earns money; 2) Today's actions, one row per action from rules.json "tonight" [symbol, action, why, account] with the live price on the right; 3) money, last session, More. [d-today, YY 17 Dec: "very blur with today first card, just remove it"]
- The pinned box is two short lines: "Rules" (the trading rules in force, in a few words) and "Watch" (stops within 5%, as "ROIV 41.77 · NVDA 140"). No prices in brackets, no explanations. [d-pinned, YY 15 Dec: "too wordy"]
- The home page is "October to March". Every 21:40 plan and 07:08 review runs tools/fallmap.py with the QQQ bars, that run's account.json and the holdings' bars, and publishes falls.json. [d-fallmap, YY 15 Dec: "we do this chart checking every day"]
- When a sell or buy rule changes, update its card in Apex's Rule book (rulebook.json) in the same publish. [d-rulebook, YY 16 Dec]

Retired rules (6) are listed in state/rules.json; never follow them.
<!-- rules:end -->

---

## 7. Roadmap (order of work)

1. G1 calibration + confidence gate + 1W scoring (makes the 70% goal measurable).
2. G2 market call logged and scored; season map extended to 5 past seasons.
3. P1 dark blue theme and logo.
4. P2 potential buy-ins block.
5. E2 cause/tone tags; tested as a G1 feature.
6. E4 pattern scan + Habits in the advisor window (P3).
7. Not tested yet: an inverse fund entered on a close under 608.45.

---

## 8. Change log (kept short; details in git history)

- 26–27 Oct: Desk replaces the public Ledger (Market · Card · Search · Sim; Ledger retired 27 Oct).
- 23–24 Nov: daily order ticket; strategy headline and Why; Card layout; one plan everywhere; Today panel; Buy back; Search clean-up; one structure (each tab one question, each fact one source).
- 25 Nov: Record tab; pre-market plan 21:40 and after-close review 07:08.
- 28 Nov: Record vs a later close; starter buys.
- 30 Nov: advice engine (regime Down/Base/Up, scaler, checker); IPO watch; plan-buys scorecard.
- 1 Dec: two layers + daily setup hunter (Breakout, Pullback, IPO); backtest (full plan +26.0% vs QQQ +30.1%, worst fall −14.5%).
- 2 Dec: exit timing on the 10-day; QQQ as index core; rebound setup (full plan +40.2%, worst fall −14.7%).
- 8 Dec: one fixed rule bench for every rule.
- 9–11 Dec: replies in chat and on the Desk; every order with a why; two-week trial (to 26 Dec); same-day trade answers.
- 15 Dec: October to March (home page), three lines (657 / 608.45 / stops), hill-2 sell prices, one-line nightly chat, 21:40 only decision time, hourly session watch, Today page revamp; half-sell after a breakout day tested and dropped.
- 16 Dec: confidence test — no direction edge at any horizon, 80% ranges hold (G1).
- 16 Dec: spec restructured into Goals → Engines → Presents (this file); every scheduled job listed with name and repeat pattern (§4) and under its engine.
- 22 Dec: E7 agent health: one source per fact (state/), generated rule blocks, job steps in ops/, health check in every review; data refresh falls back to the last list when Nasdaq times out.
