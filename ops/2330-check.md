# 23:30 SGT quiet watch (Mon–Fri, an hour after the open)

Decides nothing and changes no order (r-decide). YY places the plan's 23:30 sells exactly as written.

DESK = https://claude.ai/artifact/7FwEa2iuXav7V98gsQr17a · Webull account 1081519169419943936

0. `python3 tools/health.py brief`. Follow it.
1. `python3 tools/preopen_plan.py --check`; if the US market is closed today (ET date), reply only
   "23:30 · market closed" and stop.
2. Read DESK account.json and rules.json = tonight's plan. Webull: open orders, positions, today's order history,
   snapshots for every holding, QQQ, SMH, AMD, MU, NVDA. Quote only prices fetched in this run.
3. EMERGENCY only (push ONE line under 200 chars and post the same line): (a) a holding more than 2 x ATR under its
   stop now: say the close decides and it sells at 23:30 tomorrow only on a confirmed break (r-stop), no order now;
   (b) QQQ down more than 3% on the day; (c) a 23:30 sell in tonight's plan is not in Webull by 23:35: remind YY of
   that one order exactly as written.
4. Otherwise no push; ONE chat line, e.g. "23:30 quiet · QQQ 676.2 (+0.2%) · no line near · 23:30 sells: none".
   Append that line to DESK bench.json "sell" list (read it first, append, publish only that file).
