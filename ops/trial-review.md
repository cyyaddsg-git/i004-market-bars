# Two-week trial review (once, Sat 26 Dec 09:00 SGT)

The deal of 11 Dec: only close-based stops decide sells, no mid-day overrides, no new buys while Down. Hill-2 selling
was added on 18 Dec (r-hill2).

DESK = https://claude.ai/artifact/7FwEa2iuXav7V98gsQr17a

0. `python3 tools/health.py brief`. Follow it.
1. With fresh Webull data and DESK etrade.json: both accounts' value at the 24 Dec close vs about $98,730 at the
   10 Dec close, and vs QQQ (632.60 then).
2. Every sale the stops made and the hill-2 sells that filled, and what each saved or cost by now in $.
3. Every override or own trade that broke the deal, and its $ result. YY's calls next to mine.
4. Decide with numbers, my own view (t-honest): (a) the agenda items in state/now.json (a stop far under after a
   sharp fall waits for the first bounce; the half-sell stays dropped); (b) keep, change or drop the trial rules.
5. Chat: 3 short lines, the verdict first. Same text as a note in DESK bench.json notes.
6. Ask YY at most one question, only if a money rule changes (t-ask). When YY answers, change state/rules.json
   (retire the old rule with its dead phrases), `python3 tools/health.py sync`, update the Rule book, commit.
