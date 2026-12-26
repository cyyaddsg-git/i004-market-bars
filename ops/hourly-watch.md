# Hourly session watch (00:13–04:13 SGT, Tue–Sat)

WATCHES and RECORDS only (o-watch): never places, changes or cancels an order and decides nothing. Tuning goes into
the next 21:40 plan, never mid-session. Quote only prices fetched in this run.

DESK = https://claude.ai/artifact/7FwEa2iuXav7V98gsQr17a

0. `python3 tools/health.py brief`. Follow it.
1. If today's New York date is a weekend or a US market holiday (tools/preopen_plan.py HOLIDAYS), or the regular
   session is not open now (09:30-16:00 ET; 13:00 on 2026-12-24), reply only "<HH:MM> · market closed" and stop.
2. Read DESK account.json: every holding in "holdings" and strategy.other.holdings (mark "E*Trade") with its stop.
3. Webull: snapshots for those plus QQQ and SMH; M5 bars (RTH, count 80) for QQQ, SMH and each holding, into a
   file (count 250 for the ETFs, so the answer lands in a file, not the chat); compute with a script: opening range, VWAP, price vs VWAP, day high/low and where the price sits in it.
4. Per holding: % above its stop, VWAP above/below, one short shape phrase. QQQ: price, % on the day, distance to
   657, 650 and 608.45.
5. ArtifactData set, url DESK, collection "watch", doc_id = UTC time YYYY-MM-DDTHHMM, data {"at": <UTC ISO>,
   "lab": "<weekday> <HH:MM> SGT", "qqq": "QQQ <price> <% on day>", "line": "<one line: any line near, the two
   closest stops with %>", "stocks": [{"s","px","t"} every holding, closest to its stop first], "tune": "<one
   sentence: what this hour says for tonight's close and the next 21:40 plan; never an order>"}.
6. EMERGENCY only (push ONE line under 200 chars and post it): a holding more than 2 x its daily ATR under its stop;
   QQQ down more than 3% on the day; or QQQ under 608.45. Say the close decides and nothing is sold now.
7. Otherwise no push; the chat reply is ONLY the "line" text prefixed with the time, e.g.
   "01:13 · no line near · QQQ 676.2 · closest stop ROIV +0.5%".
