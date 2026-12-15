#!/usr/bin/env python3
"""One fixed test bench for every plan rule (YY, 8 Dec: "your test is too straightforward, and your rules change on
every piece of my feedback"). Each rule is judged the same way, against a plain alternative, after costs:

    python tools/rule_bench.py daily BARS_CSV OUT_JSON [M30_FOLDER]

BARS_CSV is the backtest's daily bars (date,s,open,high,low,close,volume; tools/backtest_setups.py fetch). M30_FOLDER,
optional, holds get_stock_bars answers with 30-minute bars for the intraday timing tests (Webull keeps ~3 months).

For every rule: cases, average and median advantage over the plain alternative (in %, costs 0.1% per side where a
trade happens), how often it beats it, the worst 10% of its own result, and the same split in-sample (to end-2024) vs
out-of-sample (2025 on), and by QQQ up years vs down years. Verdict: KEEP only if it beats the alternative
out-of-sample on at least 100 cases (average advantage > 0 and better in more than half); otherwise the simple
default stays. Rules change at most once a week, from this bench, never from a single night.
No account data is read or written.
"""
from __future__ import annotations

import datetime
import glob
import json
import os
import statistics as st
import sys
import zoneinfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import setups as S  # noqa: E402
from backtest_setups import load  # noqa: E402

COST = 0.001          # per side
SPLIT = "2025-01-01"  # in-sample before, out-of-sample from
NY = zoneinfo.ZoneInfo("America/New_York")


def q10(v):
    v = sorted(v)
    return v[int(0.1 * (len(v) - 1))] if v else None


def summ(rows):
    """rows: (date, adv, own) with adv = rule minus alternative, own = the rule's own result, both in %.
    alt_worst10 = the worst 10% of the alternative (own - adv): what the rule protects against."""
    if not rows:
        return {"n": 0}
    a = [r[1] for r in rows]
    return {"n": len(rows), "avg": round(st.mean(a), 2), "med": round(st.median(a), 2),
            "better": round(sum(x > 0 for x in a) / len(a) * 100), "worst10": round(q10([r[2] for r in rows]), 1),
            "alt_worst10": round(q10([r[2] - r[1] for r in rows]), 1)}


def judge(rows, upyears):
    ins = [r for r in rows if r[0] < SPLIT]
    oos = [r for r in rows if r[0] >= SPLIT]
    out = {"all": summ(rows), "in": summ(ins), "out": summ(oos),
           "up_years": summ([r for r in rows if upyears.get(r[0][:4])]),
           "down_years": summ([r for r in rows if upyears.get(r[0][:4]) is False])}
    o = out["out"]
    out["verdict"] = "KEEP" if o["n"] >= 100 and o["avg"] > 0 and o["better"] > 50 else (
        "TOO FEW CASES" if o["n"] < 100 else "DROP")
    return out


def stopline(b, i):
    a = S.atr(b[i - 15:i + 1]) or b[i]["close"] * 0.03
    return min(x["low"] for x in b[i - 20:i]) - 0.25 * a, a


def daily_tests(B):
    q = B["QQQ"]
    qi = {x["time"]: k for k, x in enumerate(q)}
    yr = {}
    for x in q:
        yr.setdefault(x["time"][:4], []).append(x["close"])
    upyears = {y: v[-1] > v[0] for y, v in yr.items()}

    def qret(d0, d1, k0="open"):
        i, j = qi.get(d0), qi.get(d1)
        return None if i is None or j is None else (q[j]["close"] / q[i][k0] - 1) * 100

    T = {k: [] for k in ("stop_exit_sell_vs_hold20", "stop_exit_green_premarket_sell_open", "stop_exit_red_premarket_sell_open",
                         "stop_exit_red_wait5_vs_open", "stop_exit_any_wait5_vs_open", "trend_exit_under200_vs_hold20", "entry_breakout_vs_qqq",
                         "entry_pullback_vs_qqq", "entry_rebound_vs_qqq", "qqq_down_sell_vs_hold20",
                         "trim_half_at_20d_high_down_vs_hold20", "trim_half_at_20day_avg_down_vs_hold20",
                         "trim_half_at_20d_high_any_vs_hold20", "trim_half_at_20d_high_qqq_under200_vs_hold20",
                         "trim_half_at_20day_avg_qqq_under200_vs_hold20", "trim_half_after_strong_new_high_vs_hold10",
                         "trim_half_after_faded_new_high_vs_hold10")}
    for s, b in B.items():
        if s in ("QQQ", "QLD") or len(b) < 260:
            continue
        last_stop = last_trend = -99
        last_trim = {}
        c = [x["close"] for x in b]
        for i in range(252, len(b) - 21):
            d = b[i + 1]["time"]
            o = b[i + 1]["open"]
            hold20 = (b[i + 20]["close"] / o - 1) * 100
            line, a = stopline(b, i)
            # Stop exit: a close under the stop sells at the next open; the alternative holds 20 sessions.
            if c[i] < line and i - last_stop > 20:
                last_stop = i
                T["stop_exit_sell_vs_hold20"].append((d, -hold20 - 2 * COST * 100, -2 * COST * 100))
                gap = o / c[i] - 1
                w5 = (b[i + 5]["close"] / o - 1) * 100
                hard = c[i] - 2 * a
                for k in range(i + 1, i + 6):  # waiting is cut short by a close 2 ATR under the break
                    if b[k]["close"] < hard:
                        w5 = (b[min(k + 1, len(b) - 1)]["open"] / o - 1) * 100
                        break
                T["stop_exit_any_wait5_vs_open"].append((d, w5, w5))  # live from 10 Dec: wait whatever the pre-market
                if gap > 0.003:
                    T["stop_exit_green_premarket_sell_open"].append((d, -w5, 0.0))
                elif gap < -0.003:
                    T["stop_exit_red_premarket_sell_open"].append((d, -w5, 0.0))
                    T["stop_exit_red_wait5_vs_open"].append((d, w5, w5))
            # Trend exit (dropped 8 Dec): under the 200-day and under the 10-day -> sell; alternative holds 20 sessions.
            s200 = sum(c[i - 199:i + 1]) / 200
            s10 = sum(c[i - 9:i + 1]) / 10
            if c[i] < s200 and c[i] < s10 and c[i - 1] >= sum(c[i - 200:i]) / 200 and i - last_trend > 20:
                last_trend = i
                T["trend_exit_under200_vs_hold20"].append((d, -hold20 - 2 * COST * 100, -2 * COST * 100))
            # Upside trim (YY, 15 Dec: "two hands"): a weak stock (under its 50-day) that bounces to a target within 10
            # sessions sells half there; the alternative keeps it all. Both are judged 20 sessions after the touch
            # (stops ignored on both sides). Down = QQQ under its 20-day on the signal day.
            qk = qi.get(b[i]["time"])
            if qk is not None and qk >= 20 and c[i] < sum(c[i - 49:i + 1]) / 50:
                qdown = q[qk]["close"] < sum(x["close"] for x in q[qk - 19:qk + 1]) / 20
                q200 = qk >= 200 and q[qk]["close"] < sum(x["close"] for x in q[qk - 199:qk + 1]) / 200
                hi20 = max(x["high"] for x in b[i - 19:i + 1])
                for name, tgt, ok in (("trim_half_at_20d_high_down_vs_hold20", hi20, qdown),
                                      ("trim_half_at_20day_avg_down_vs_hold20", sum(c[i - 19:i + 1]) / 20, qdown),
                                      ("trim_half_at_20d_high_any_vs_hold20", hi20, True),
                                      ("trim_half_at_20d_high_qqq_under200_vs_hold20", hi20, q200),
                                      ("trim_half_at_20day_avg_qqq_under200_vs_hold20", sum(c[i - 19:i + 1]) / 20, q200)):
                    if not ok or tgt <= c[i] * 1.01 or i - last_trim.get(name, -99) <= 20:
                        continue
                    for k in range(i + 1, min(i + 11, len(b) - 21)):
                        if b[k]["high"] >= tgt:
                            px = max(tgt, b[k]["open"])
                            later = b[k + 20]["close"]
                            T[name].append((b[k]["time"], 50 * (px - later) / px - 50 * COST, 50 * (later / px - 1) - 50 * COST))
                            last_trim[name] = i
                            break
            # Target day (YY, 15 Dec: ANT ran through its target; sell half, or hold because it keeps rising?). A day up 3%+
            # that trades above its 20-day high: strong = closes in the top quarter of its range and above that high;
            # faded = closes in the bottom 40% of its range. Selling half at the next open vs holding 10 sessions.
            hi20p = max(x["high"] for x in b[i - 20:i])
            rng = b[i]["high"] - b[i]["low"]
            if c[i] >= c[i - 1] * 1.03 and b[i]["high"] > hi20p and rng > 0 and i - last_trim.get("tday", -99) > 10:
                pos = (c[i] - b[i]["low"]) / rng
                name = ("trim_half_after_strong_new_high_vs_hold10" if pos >= 0.75 and c[i] > hi20p else
                        "trim_half_after_faded_new_high_vs_hold10" if pos <= 0.4 else None)
                if name:
                    later = b[i + 10]["close"]
                    T[name].append((d, 50 * (o - later) / o - 50 * COST, 50 * (later / o - 1) - 50 * COST))
                    last_trim["tday"] = i
            # Entries: the setup finder's rules on every strong stock, held as the plan does (stop on a close, 10
            # sessions; Rebound: its target, 7 sessions), against QQQ over the same days.
            m = {"s": s, "p": c[i], "s20": sum(c[i - 19:i + 1]) / 20, "s50": sum(c[i - 49:i + 1]) / 50, "s200": s200,
                 "hi52": max(x["high"] for x in b[i - 251:i + 1]), "atr": a}
            hist = b[i - 59:i + 1]
            kinds = []
            if S.strong([m]):
                det = S.detect(s, hist, m, None)
                if det:
                    kinds.append((det[0], det[2], None, 10))
            rb = S.detect_rebound(s, hist)
            if rb:
                kinds.append(("Rebound", rb[2], rb[4], 7))
            for kind, stop, tgt, hold in kinds:
                if o <= stop or o > c[i] * 1.08:
                    continue
                out_px, out_d = None, None
                for k in range(i + 1, min(i + 1 + hold, len(b) - 1)):
                    if tgt and b[k]["high"] >= tgt:
                        out_px, out_d = max(tgt, b[k]["open"]), b[k]["time"]
                        break
                    if b[k]["close"] < stop:
                        out_px, out_d = b[k + 1]["open"], b[k + 1]["time"]
                        break
                if out_px is None:
                    k = min(i + hold, len(b) - 2)
                    out_px, out_d = b[k]["close"], b[k]["time"]
                own = (out_px / o - 1) * 100 - 2 * COST * 100
                qq = qret(d, out_d)
                if qq is not None:
                    T["entry_" + kind.lower() + "_vs_qqq"].append((d, own - qq, own))
    # QQQ regime sell: the day QQQ makes its second close under its 20-day (Base -> Down); alternative holds 20 sessions.
    qc = [x["close"] for x in q]
    last = -99
    for i in range(220, len(q) - 21):
        u = [qc[j] < sum(qc[j - 19:j + 1]) / 20 for j in (i - 2, i - 1, i)]
        if not u[0] and u[1] and u[2] and i - last > 20:
            last = i
            h = (qc[i + 20] / q[i + 1]["open"] - 1) * 100
            T["qqq_down_sell_vs_hold20"].append((q[i + 1]["time"], -h - 2 * COST * 100, -2 * COST * 100))
    return {k: judge(v, upyears) for k, v in T.items()}, upyears


def intraday_tests(B, folder):
    """Exit and buy timing on 30-minute bars: the open (22:30 SGT in winter) against one hour after (23:30)."""
    M = {}
    for s, rows in S.load_bars(folder).items():
        d = {}
        for x in rows:
            t = datetime.datetime.fromisoformat(x["time"].replace("+0000", "+00:00")).astimezone(NY)
            d.setdefault(t.strftime("%Y-%m-%d"), {})[t.strftime("%H:%M")] = x
        M[s] = {k: v for k, v in d.items() if len(v) == 13}
    T = {"exit_1h_after_open_vs_open": [], "buy_1h_after_open_vs_open": []}
    for s, b in B.items():
        if s not in M:
            continue
        for i in range(252, len(b) - 1):
            nd = b[i + 1]["time"]
            day = M[s].get(nd)
            if not day:
                continue
            o, h1 = float(day["09:30"]["open"]), float(day["10:30"]["open"])
            line, _ = stopline(b, i)
            if b[i]["close"] < line:
                T["exit_1h_after_open_vs_open"].append((nd, (h1 / o - 1) * 100, (h1 / o - 1) * 100))
            c = [x["close"] for x in b[i - 59:i + 1]]
            m = {"s": s, "p": c[-1], "s20": sum(c[-20:]) / 20, "s50": sum(c[-50:]) / 50,
                 "s200": sum(x["close"] for x in b[i - 199:i + 1]) / 200, "hi52": max(x["high"] for x in b[i - 251:i + 1]),
                 "atr": S.atr(b[i - 15:i + 1])}
            if S.strong([m]) and S.detect(s, b[i - 59:i + 1], m, None):
                T["buy_1h_after_open_vs_open"].append((nd, -(h1 / o - 1) * 100, -(h1 / o - 1) * 100))
    return {k: judge(v, {}) for k, v in T.items()}


def main():
    if len(sys.argv) < 4 or sys.argv[1] != "daily":
        print(__doc__)
        sys.exit(2)
    B = load(sys.argv[2])
    res, upyears = daily_tests(B)
    if len(sys.argv) > 4 and os.path.isdir(sys.argv[4]):
        res.update(intraday_tests(B, sys.argv[4]))
    out = {"symbols": len(B), "from": min(b[0]["time"] for b in B.values()), "to": max(b[-1]["time"] for b in B.values()),
           "qqq_up_years": upyears, "rules": res}
    json.dump(out, open(sys.argv[3], "w"), indent=1)
    print(f"{out['symbols']} symbols, {out['from']} to {out['to']}")
    for k, r in res.items():
        a, o = r["all"], r["out"]
        print(f"{r['verdict']:13s} {k:40s} all n={a.get('n', 0):5d} avg {a.get('avg', 0):+.2f}  | out-of-sample n={o.get('n', 0):4d} "
              f"avg {o.get('avg', 0):+.2f} better {o.get('better', 0)}%  worst10 {o.get('worst10')} alt {o.get('alt_worst10')}")


if __name__ == "__main__":
    main()
