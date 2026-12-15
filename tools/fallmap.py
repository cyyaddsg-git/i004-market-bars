#!/usr/bin/env python3
"""Fall map for the Desk (YY, 15 Dec): where QQQ stands between this season's first and second fall.

    python tools/fallmap.py QQQ_BARS_JSON OUT_JSON

QQQ_BARS_JSON is a get_stock_bars answer (daily, count >= 120). Writes the Desk's falls.json: the closes since
1 Sep, the season's phases, the sell zone, the fall-2 line, the buy-back zone and today's call. The past seasons'
falls are fixed below (peak close -> low close). YY's plan: sell everything near the middle's high, buy back in the
second fall. Two past seasons are a hint, not a forecast; the price lines decide, the dates only guide.
"""
import json
import sys

PAST = [
    {"season": "2024–25", "f1": ["16 Dec", "14 Jan", -6.0], "mid": ["14 Jan", "19 Feb", 6.8], "f2": ["19 Feb", "13 Mar", -13.2]},
    {"season": "2025–26", "f1": ["29 Oct", "20 Nov", -7.9], "mid": ["20 Nov", "28 Jan", 8.3], "f2": ["28 Jan", "30 Mar", -11.7]},
]
F1 = {"peak": ["2026-10-06", 759.66], "low": ["2026-11-20", 608.45]}
MID_HIGH = ["2026-12-03", 672.16]              # highest close since the fall-1 low (updated below)
MID_UP = (6.8, 8.3)                            # past middles rose this much from the fall-1 low
F2_DROP = (11.7, 13.2)                         # past second falls dropped this much from the middle's high
F2_WINDOW = ["2027-01-25", "2027-03-31"]       # both past second falls ran late Jan / mid Feb -> March


def main():
    raw = json.load(open(sys.argv[1]))
    rows = []

    def walk(o):
        if isinstance(o, dict):
            if o.get("symbol") == "QQQ" and isinstance(o.get("result"), list):
                rows.extend(o["result"])
                return
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(raw)
    bars = sorted({r["time"][:10]: float(r["close"]) for r in rows}.items())
    closes = [[d, round(c, 2)] for d, c in bars if d >= "2026-09-01"]
    d, last = closes[-1]
    after = [x for x in closes if x[0] > F1["low"][0]]
    hi = max(after, key=lambda x: x[1]) if after else MID_HIGH
    lo1 = F1["low"][1]
    sell = [round(max(lo1 * (1 + MID_UP[0] / 100), 650), 2), round(max(hi[1], lo1 * (1 + MID_UP[1] / 100)), 2)]
    buy = [round(hi[1] * (1 - F2_DROP[1] / 100), 2), round(hi[1] * (1 - F2_DROP[0] / 100), 2)]
    s20 = sum(c for _, c in bars[-20:]) / 20
    f2 = last < lo1
    if f2:
        phase, call = "fall2", f"Second fall under way: QQQ {last} closed under the {lo1} line. Wait for the buy-back zone {buy[0]}–{buy[1]}."
    elif last >= sell[0]:
        phase, call = "sell", f"In the sell zone: QQQ {last} is inside {sell[0]}–{sell[1]}. Your plan: sell everything."
    else:
        phase, call = "middle", (f"Middle (recovery): QQQ {last}. Sell zone {sell[0]}–{sell[1]} is {(sell[0] / last - 1) * 100:+.1f}% away; "
                                 f"a close under {lo1} ({(lo1 / last - 1) * 100:+.1f}%) starts the second fall.")
    out = {"asof": d, "last": last, "s20": round(s20, 2), "phase": phase, "call": call,
           "closes": closes, "f1": F1, "midHigh": hi, "sell": sell, "f2line": lo1, "buy": buy, "f2win": F2_WINDOW,
           "past": PAST,
           "note": ("Your plan (15 Dec): sell everything in the sell zone while QQQ is still in the middle; buy back in the "
                    "second fall's buy-back zone. Sizes come from the past two seasons only (2 cases): the price lines "
                    "decide, the dates only guide. The middle's high so far is " + f"{hi[1]} ({hi[0]}), {(hi[1] / lo1 - 1) * 100:+.1f}% "
                    f"from the fall-1 low, already above both past middles (+6.8%, +8.3%): fall 2 may have started from it. "
                    "YY's call (15 Dec): the middle peaks around New Year or 26 Dec, so the sell-everything rule starts "
                    "after the trial review on 26 Dec. Past middles peaked 28 Jan and 19 Feb.")}
    json.dump(out, open(sys.argv[2], "w"), ensure_ascii=False)
    print(call)


if __name__ == "__main__":
    main()
