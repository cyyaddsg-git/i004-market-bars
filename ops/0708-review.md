# 07:08 SGT after-close review (Tue–Sat)

The morning after a US session. Facts only; no new orders (they come at 21:40). Quote FRESH Webull prices. Honest,
not agreeable (t-honest). Times in SGT.

DESK = https://claude.ai/artifact/7FwEa2iuXav7V98gsQr17a · Webull account 1081519169419943936

0. `python3 tools/health.py brief`. Follow it.
1. If the session that just ended was not a trading day (tools/preopen_plan.py HOLIDAYS), skip steps 2-14 without a message;
   on Saturday still do ops/weekly.md.
2. DATA CHAIN, in the background: dispatch bars.yml → horizons.yml → settle.yml → card.yml on ref=main, each after
   the previous completes (`gh api -X POST repos/cyyaddsg-git/i004-market-bars/actions/workflows/<wf>/dispatches
   -f ref=main`; poll runs every 30 s, up to 25 min each). On a failure: read the job log, fix the cause on a branch,
   merge it into main, rerun from the failed job (t-ask: no question to YY), and say it in one line at the end.
3. Webull: snapshots for QQQ, SPY, SMH with the day's open/high/low/close and %; QQQ daily bars (count 260) and
   daily bars (count 260) for every holding in both accounts into a scratchpad bars/ folder (etf.json, stk.json);
   QQQ and chip-watch (AMD, MU, NVDA, SMH, AVGO, TSM) hourly bars (M60, RTH); positions, balance, open orders, the
   day's order history; snapshots for every holding, E*Trade holding (DESK etrade.json), Buy back name, and every
   symbol in record.json "buys" and "sells". Read DESK account.json, rules.json, falls.json, record.json.
   `python3 tools/desk_engine.py regime <bars dir>`.
4. Session watch: ArtifactData query, collection "watch", order_by at desc, limit 8. Grade each hour's "tune"
   against the close. Add a recap watch row {"k":"Session","t":"<one sentence: how the session moved, which read
   was right or wrong, what to tune at 21:40, with numbers>"}.
5. One web search (mode "extended"; "standard" finds nothing this fresh) for the day's main US market story; never invent news or numbers.
6. recap.json: {"d","label","review" (one sentence: plan vs day, what it meant for YY), "idx" QQQ/SPY/SMH close and
   %, "range" QQQ, "shape" (one sentence, SGT times), "why" (from the search), "account" {value, cash, note},
   "movers" (max 6), "watch": Regime (next step: QQQ closes above <level> two days in a row (<n>/2)), 200-day,
   Support, Chips (each close and %, the held ones vs their stop), Session, then the Next open rows of step 7,
   "next" (next session and any early close or holiday, SGT)}.
7. Next open preview from YY's actual accounts: build IN as the 21:40 plan does (after YY's trades; prev.json = DESK
   account.json) and run `python3 tools/nightly.py IN OUT/account.json --goal <goal>`. Do NOT publish this OUT. Add
   watch rows "Your trades" (what YY did that the plan did not call for, with $), "Next open" (the preview's orders
   in both accounts, plus hill-2 sells at the new closes, plus YY's own calls from state/now.json; say the 21:40 plan
   confirms them with pre-market prices), "Whole account" (stocks % now and after, vs the cap).
8. record.json (read it first; keep every earlier day): (a) the day {"d","label","goal","acts","sum","note"}: one
   act per plan order and per own trade {"ic": done|part|skip|own, "plan", "did" (with the close; whether a skipped
   order would have filled from the day's high/low), "pl"}; pl: buy = qty × (close − fill), sell = qty × (fill −
   close), skipped = what it would have made at the close if it would have filled (0 if never reached).
   When YY changes my order, write two acts: my order at MY price, and an "own" act for YY's change (lesson L9). "sum"
   {chg, plan, own, skip, done, ownNote}. (b) "later" on every day with "sells": px at this close, keep "trend" and
   append [this session, round(Σ q × (close − sold))], one-sentence review. (c) "buys": the plan's filled buys,
   "last" = this close; on a sale add "out" and "outd".
9. outlook: on the month's last trading day append the QQQ month close to data/qqq_monthly.json and commit. Run
   `python3 tools/outlook.py <dir>/outlook.json --close <date> <QQQ close> --level "20-day" <x> --level "200-day" <y>`
   and set "note" to one factual sentence.
10. October to March (d-fallmap): `python3 tools/fallmap.py <bars>/etf.json <dir>/falls.json <OUT/account.json>
    <bars>/stk.json`. If the phase changed since DESK falls.json, say it first in chat and push.
11. rules.json pinned box (d-pinned): keep "Rules" unless a rule changed; rewrite "Watch" from this close (stops
    within 5% in either account, any stop the close broke as "<SYM> broke <stop>: sells <day> 23:30").
    Rewrite "tonight" from this close as preview rows ("Preview <day>: ..."), and "written" as "<HH:MM> SGT <Day>:
    preview from <day>'s closes. The real plan comes <day> 21:40", so filled orders do not stay on Today.
12. Publish recap.json, outlook.json, record.json, rules.json, falls.json (and etrade.json if updated) to DESK
    (read the page first; only these files; omit capabilities).
13. State: rewrite state/now.json (asof, market, calls, agenda, faults) from this close; add a lesson to
    state/lessons.json for anything I got wrong; `python3 tools/health.py check` and fix every FAIL;
    commit and push on the working branch. On Saturday also do ops/weekly.md.
14. Chat and push per t-nightly (a failed data job counts as a crossed line), then one last chat line
    "Tonight's plan (preview): <the next-open orders, or no orders>". Never place, change or cancel orders.
