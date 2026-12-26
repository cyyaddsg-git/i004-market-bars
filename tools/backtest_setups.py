#!/usr/bin/env python3
"""Backtest of the daily setup hunter (tools/setups.py) over the last 2 years, with the regime limits on top.

    python tools/backtest_setups.py fetch OUT_CSV        download ~5 years of daily bars for docs/h/index.json + QQQ (GitHub runner only:
                                                         finance hosts are blocked in the Claude sandbox)
    python tools/backtest_setups.py run BARS_CSV OUT_JSON

Replays every session of the last 504 (two years) exactly as the nightly plan would: after each close, rank the strong
stocks, look for Breakout / Pullback setups in the top 10 with tools/setups.py's own rules, and enter the next day
(half at the open, half on a dip limit that fills only if the day's low reaches it). Exits: a close under the stop
sells at the next open; the target (2x risk) sells half; the rest trails the 10-day low; 10 sessions without the
target sells. Size: 1% of equity at risk (2% in an Up market), max 10% per stock, setups capped per regime (2/3/4) and
total stock exposure capped by the regime target (25/50/85%). Costs: 0.05% per side. New listings are not tested
(their history is too short). A $100,000 paper account; no real account data is used or written.
"""
from __future__ import annotations

import csv
import datetime
import json
import os
import statistics as st
import sys
import time
import urllib.request
import zoneinfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import setups as S  # noqa: E402
from desk_engine import TARGET, regime  # noqa: E402

ET = zoneinfo.ZoneInfo("America/New_York")
COST = 0.0005
DAYS = 504


def fetch(out):
    syms = json.load(open(os.path.join(os.path.dirname(HERE), "docs", "h", "index.json")))["symbols"] + ["QQQ", "QLD"]
    # Weak and fallen names too (YY, 8 Dec), so the tests are not only today's winners.
    syms += [s for s in ("INTC", "PYPL", "NKE", "BA", "SNOW", "DIS", "WBA", "MRNA", "ZM", "PTON", "RIVN", "LCID", "SNAP", "U",
                         "ROKU", "ETSY", "SEDG", "ENPH", "PLUG", "CHPT") if s not in syms]
    rows = []
    for s in syms:
        try:
            u = f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1d&range=10y"
            d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))
            r = d["chart"]["result"][0]
            q = r["indicators"]["quote"][0]
            for i, t in enumerate(r.get("timestamp") or []):
                o, h, l, c, v = q["open"][i], q["high"][i], q["low"][i], q["close"][i], q["volume"][i]
                if None in (o, h, l, c):
                    continue
                rows.append([str(datetime.datetime.fromtimestamp(t, ET).date()), s, o, h, l, c, v or 0])
        except Exception as e:  # a missing symbol is reported, never faked
            print(f"::warning::{s} {e}")
        time.sleep(0.4)
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "s", "open", "high", "low", "close", "volume"])
        w.writerows(rows)
    print("rows", len(rows), "symbols", len({r[1] for r in rows}))


def load(path):
    by = {}
    for r in csv.DictReader(open(path)):
        by.setdefault(r["s"], []).append({"time": r["date"], "open": float(r["open"]), "high": float(r["high"]),
                                          "low": float(r["low"]), "close": float(r["close"]), "volume": float(r["volume"])})
    for s in by:
        by[s].sort(key=lambda b: b["time"])
    return by


CHIPS = {"ADI", "AMAT", "AMD", "ARM", "ASML", "AVGO", "INTC", "KLAC", "LRCX", "MCHP", "MPWR", "MRVL", "MU", "NVDA", "NXPI", "ON",
         "QCOM", "SMCI", "SNDK", "STX", "TER", "TXN", "WDC"}


def sim(B, core, breakeven=False, guard=False, rebound=False, panic=None, pyramid=None, early=False, full_core=False, winter=None,
        days=DAYS, wide=None, step_core=False, sleeve=None, no_trend_setups=False, dial=False):
    """wide: setup stops at least `wide` ATR under the close; step_core: in a Down market the QQQ core leaves half the gap
    per night instead of all at once; sleeve: share of equity held in QLD (a 2x Nasdaq fund) while QLD closes above its
    50-day average, out at the next open on a close under it (YY, 8 Dec: risk taker, no margin, 2x funds allowed).
    dial (YY, 9 Dec: the all-or-nothing Down switch dumped stocks in one night): the market state becomes a 0-5 score,
    one point each for QQQ above its 20-day, its 20-day rising over 5 sessions, QQQ above its 50-day, above its 200-day,
    and more than half of the stock list above its own 50-day. Stocks target 25% + 12% a point (25..85%); score 0-1
    sizes as Down, 2-3 as Base, 4-5 as Up. The QQQ core fills the target left after the setups (at most 25% of the
    account below 4 points, none at 0) and moves half the gap a night, both ways."""
    B = dict(B)
    q = B.pop("QQQ")
    lev = B.pop("QLD", None)
    lev_i = {b["time"]: i for i, b in enumerate(lev)} if lev else {}
    lev_qty, lev_order = 0, 0
    dates = [b["time"] for b in q]
    idx = {s: {b["time"]: i for i, b in enumerate(v)} for s, v in B.items()}
    start = max(460, len(dates) - days)
    equity, cash = 100000.0, 100000.0
    pos = {}          # s -> dict(qty, entry, stop, tgt, risk, kind, day, half_done, r_dollars)
    pending = []      # setups found tonight, entered tomorrow
    qqq_qty, qqq_order = 0, 0   # the index core in Base/Up (full plan only)
    core_sells = 0
    trades, curve = [], []
    qcl = [b["close"] for b in q]

    def price(s, d, k="close"):
        i = idx[s].get(d)
        return None if i is None else B[s][i][k]

    normal = (dict(S.RISK), S.CAP, TARGET["base"])
    for t in range(start, len(dates)):
        if winter:  # YY, 7 Dec: Dec-Mar has been flat or down; size as `winter` in those months, as normal otherwise
            w = int(dates[t][5:7]) in (12, 1, 2, 3)
            S.RISK, S.CAP, TARGET["base"] = (dict(winter["risk"]), winter["cap"], winter["base"]) if w else (dict(normal[0]), normal[1], normal[2])
        d = dates[t]
        # 1. Entries from last night's setups (open, then the dip limit).
        for su in pending:
            s = su["s"]
            i = idx[s].get(d)
            if i is None or s in pos:
                continue
            bar = B[s][i]
            if bar["open"] > su["close"] * 1.08 or bar["open"] <= su["stop"]:
                continue
            h1, h2 = su["qty"] - su["qty"] // 2, su["qty"] // 2
            fills = [(h1, bar["open"])]
            if bar["low"] <= su["dip"]:
                fills.append((h2, min(su["dip"], bar["open"])))
            qty = sum(n for n, _ in fills)
            cost = sum(n * p for n, p in fills) * (1 + COST)
            if qty < 1 or cost > cash:
                continue
            cash -= cost
            entry = cost / qty
            pos[s] = dict(qty=qty, entry=entry, stop=su["stop"], tgt=su["tgt"], kind=su["kind"], day=t, half=False,
                          risk=qty * max(entry - su["stop"], 0.01), regime=su["regime"], d=d)
        pending = []
        if qqq_order:
            o = q[t]["open"]
            if qqq_order > 0:
                n = min(qqq_order, int(cash / (o * (1 + COST))))
                cash -= n * o * (1 + COST); qqq_qty += n
            else:
                n = min(-qqq_order, qqq_qty)
                core_sells += 1
                cash += n * o * (1 - COST); qqq_qty -= n
            qqq_order = 0
        if lev_order and d in lev_i:
            o = lev[lev_i[d]]["open"]
            if lev_order > 0:
                n = min(lev_order, int(cash / (o * (1 + COST))))
                cash -= n * o * (1 + COST); lev_qty += n
            else:
                n = min(-lev_order, lev_qty)
                cash += n * o * (1 - COST); lev_qty -= n
            lev_order = 0
        # 2. Exits during the day (target) and at the close (stop / trail / time) executed at the next open.
        for s in list(pos):
            p = pos[s]
            i = idx[s].get(d)
            if i is None:
                continue
            bar = B[s][i]
            if p.get("exit_next"):
                px = bar["open"] * (1 - COST)
                cash += p["qty"] * px
                p["pnl"] = p.get("pnl", 0) + p["qty"] * (px - p["entry"])
                trades.append(dict(s=s, kind=p["kind"], regime=p["regime"], d=p["d"], out=d, r=p["pnl"] / p["risk"], pnl=p["pnl"], days=t - p["day"]))
                del pos[s]
                continue
            if p.pop("add_next", 0):  # pyramid: the add fills at the open; the whole position's stop moves to the first entry
                n = min(p["add_qty"], int(cash / (bar["open"] * (1 + COST))))
                if n >= 1:
                    cost = n * bar["open"] * (1 + COST)
                    cash -= cost
                    first = p["entry"]
                    p["entry"] = (p["entry"] * p["qty"] + cost) / (p["qty"] + n)
                    p["qty"] += n
                    p["stop"] = max(p["stop"], first)
                    p["added"] = True
            if p["kind"] == "Rebound" and bar["high"] >= p["tgt"]:
                px = max(p["tgt"], bar["open"]) * (1 - COST)
                cash += p["qty"] * px
                p["pnl"] = p.get("pnl", 0) + p["qty"] * (px - p["entry"])
                trades.append(dict(s=s, kind=p["kind"], regime=p["regime"], d=p["d"], out=d, r=p["pnl"] / p["risk"], pnl=p["pnl"], days=t - p["day"]))
                del pos[s]
                continue
            if p["kind"] != "Rebound" and not p["half"] and bar["high"] >= p["tgt"] and p["qty"] >= 2:
                n = p["qty"] // 2
                px = max(p["tgt"], bar["open"]) * (1 - COST)
                cash += n * px
                p["pnl"] = p.get("pnl", 0) + n * (px - p["entry"])
                p["qty"] -= n
                p["half"] = True
                if breakeven:  # the rest can no longer turn into a loss
                    p["stop"] = max(p["stop"], p["entry"])
            lo10 = min(x["low"] for x in B[s][max(0, i - 10):i]) if i >= 10 else 0
            if bar["close"] < p["stop"] or (p["half"] and bar["close"] < lo10) or (not p["half"] and t - p["day"] >= {"Rebound": 7, "Panic": 20}.get(p["kind"], 10)):
                p["exit_next"] = True
            # YY, 4 Dec: "ARGX and ROIV can add more." Pyramid test: a Breakout/Pullback that closes pyramid R above its
            # entry (before its half-sale) adds half its shares once at the next open, within the 15% per-stock cap.
            elif (pyramid and p["kind"] in ("Breakout", "Pullback") and not p["half"] and not p.get("added")
                  and bar["close"] >= p["entry"] + pyramid * p["risk"] / p["qty"]):
                n = min(p["qty"] // 2, int((S.CAP * equity - p["qty"] * bar["close"]) / bar["close"]))
                if n >= 1:
                    p["add_next"], p["add_qty"] = 1, n
        # 3. Mark to market.
        held = sum(p["qty"] * (price(s, d) or p["entry"]) for s, p in pos.items())
        qv = qqq_qty * qcl[t]
        lv = lev_qty * lev[lev_i[d]]["close"] if lev_qty and d in lev_i else 0.0
        equity = cash + held + qv + lv
        held += qv + lv
        curve.append((d, round(equity, 2), round(held / equity * 100, 1)))
        # 4. Tonight's plan: regime, strong list, setups for tomorrow.
        rg = regime(qcl[:t + 1], early)["state"] if t >= 202 else "down"
        peak_eq = max(locals().get("peak_eq", equity), equity)
        if guard and equity < 0.92 * peak_eq:  # account 8% under its own high: Down sizes
            rg = "down"
        market = []
        for s, v in B.items():
            i = idx[s].get(d)
            if i is None or i < 252:
                continue
            c = [x["close"] for x in v[i - 199:i + 1]]
            a = S.atr(v[i - 15:i + 1])
            market.append({"s": s, "p": v[i]["close"], "s20": sum(c[-20:]) / 20, "s50": sum(c[-50:]) / 50, "s200": sum(c) / 200,
                           "hi52": max(x["high"] for x in v[i - 251:i + 1]), "atr": a})
        ranked = S.strong(market)[:10]
        tgt_pct, score = TARGET[rg], None
        if dial and t >= 260 and market:
            s20, s20_5 = sum(qcl[t - 19:t + 1]) / 20, sum(qcl[t - 24:t - 4]) / 20
            s50, s200 = sum(qcl[t - 49:t + 1]) / 50, sum(qcl[t - 199:t + 1]) / 200
            breadth = sum(m["p"] > m["s50"] for m in market) / len(market)
            score = int(qcl[t] > s20) + int(s20 > s20_5) + int(qcl[t] > s50) + int(qcl[t] > s200) + int(breadth > 0.5)
            tgt_pct = 25 + 12 * score
            rg = "down" if score <= 1 else "base" if score <= 3 else "up"
        if core and score is not None:
            want = 0.0 if score == 0 else tgt_pct / 100 * equity - (held - qv - lv)
            want = max(0.0, min(want, 0.25 * equity if score <= 3 else want))
            qqq_order = int((want - qv) / 2 / qcl[t]) if abs(want - qv) > 0.02 * equity else 0
            if want == 0 and qqq_qty:
                qqq_order = -max(1, qqq_qty // 2)
        elif core:  # QQQ fills the regime target left after the setups, half the gap per night; none in a Down market
            want = (TARGET[rg] / 100 * equity - (held - qv - lv)) if rg in ("base", "up") else 0
            want = max(0.0, min(want, 0.25 * equity if rg == "base" else want))
            qqq_order = int((want - qv) / (1 if full_core else 2) / qcl[t]) if abs(want - qv) > 0.02 * equity else 0
            if want == 0 and qqq_qty:
                qqq_order = -qqq_qty if not step_core else -max(1, qqq_qty // 2)
        if sleeve and d in lev_i and lev_i[d] >= 50:
            j = lev_i[d]
            lc = lev[j]["close"]
            on = lc > sum(x["close"] for x in lev[j - 49:j + 1]) / 50
            want_l = int(sleeve * equity / lc) if on else 0
            if (not on and lev_qty) or (on and abs(want_l - lev_qty) * lc > 0.02 * equity):
                lev_order = want_l - lev_qty
        room = tgt_pct / 100 * equity - (held - qv - lv)  # setups come first; the QQQ core shrinks to make room
        n_open = len(pos)
        for m in ranked:
            if n_open + len(pending) >= S.MAX_SETUPS[rg]:
                break
            s = m["s"]
            if s in pos:
                continue
            i = idx[s][d]
            hist = B[s][i - 59:i + 1]
            det = S.detect(s, hist, m, None)
            if not det:
                continue
            kind, level, stop, why = det
            if no_trend_setups:  # bench 8 Dec: Breakout and Pullback buys did not beat QQQ out-of-sample
                continue
            close = hist[-1]["close"]
            a = S.atr(hist) or close * 0.03
            if wide:
                stop = min(stop, S.r2(close - wide * a))
            dip = S.r2(max(level, close - 0.5 * a))
            entry = (close + dip) / 2
            per = entry - stop
            if per <= 0:
                continue
            qty = int(min(S.RISK[rg] * equity / per, S.CAP * equity / entry, max(room, 0) / entry))
            if qty < 2:
                continue
            room -= qty * entry
            pending.append(dict(s=s, kind=kind, qty=qty, stop=stop, tgt=S.r2(entry + 2 * per), dip=dip, close=close, regime=rg))
        if rebound:
            cands = []
            for k, v in B.items():
                i = idx[k].get(d)
                if i is None or i < 25 or k in pos or any(x["s"] == k for x in pending):
                    continue
                if v[i]["close"] < 20:
                    continue
                det = S.detect_rebound(k, v[i - 59:i + 1] if i >= 59 else v[:i + 1])
                if det:
                    cands.append((k, det, v[i]))
            cands.sort(key=lambda z: z[1][2] / z[1][1])  # deepest-looking first: tightest stop relative to price last
            for k, (kind, level, stop, why, tgt), bar in cands:
                if n_open + len(pending) >= S.MAX_SETUPS[rg]:
                    break
                close = bar["close"]
                a = S.atr(B[k][idx[k][d] - 15:idx[k][d] + 1]) or close * 0.03
                dip = S.r2(close - 0.5 * a)
                entry = (close + dip) / 2
                per = entry - stop
                if per <= 0 or tgt <= entry:
                    continue
                qty = int(min(S.RISK[rg] * equity / per, S.CAP * equity / entry, max(room, 0) / entry))
                if qty < 2:
                    continue
                room -= qty * entry
                pending.append(dict(s=k, kind=kind, qty=qty, stop=stop, tgt=tgt, dip=dip, close=close, regime=rg))
        if panic:
            # YY, 4 Dec: "help me earn back from a losing AI stock." Panic day: a stock already 25%+ under its 52-week
            # high falls 7%+ in one day -> buy at the next open, hold 20 sessions, close-based stop 2 ATR under the close.
            # panic="all" for every stock, "chips" for the chip stocks only. Biggest one-day fall first.
            cands = []
            for k, v in B.items():
                i = idx[k].get(d)
                if i is None or i < 252 or k in pos or any(x["s"] == k for x in pending):
                    continue
                if panic == "chips" and k not in CHIPS:
                    continue
                c = v[i]["close"]
                ch = c / v[i - 1]["close"] - 1
                if c < 20 or ch > -0.07 or c > 0.75 * max(x["high"] for x in v[i - 251:i + 1]):
                    continue
                cands.append((ch, k, v[i]))
            cands.sort()
            for ch, k, bar in cands:
                if n_open + len(pending) >= S.MAX_SETUPS[rg]:
                    break
                close = bar["close"]
                a = S.atr(B[k][idx[k][d] - 15:idx[k][d] + 1]) or close * 0.03
                stop = S.r2(close - 2 * a)
                dip = S.r2(close - 0.5 * a)
                entry = (close + dip) / 2
                per = entry - stop
                if per <= 0:
                    continue
                qty = int(min(S.RISK[rg] * equity / per, S.CAP * equity / entry, max(room, 0) / entry))
                if qty < 2:
                    continue
                room -= qty * entry
                pending.append(dict(s=k, kind="Panic", qty=qty, stop=stop, tgt=entry * 100, dip=dip, close=close, regime=rg))
    # Results.
    end_q, start_q = qcl[-1], qcl[start - 1]
    eq = [e for _, e, _ in curve]
    peak, mdd = eq[0], 0.0
    for e in eq:
        peak = max(peak, e)
        mdd = min(mdd, e / peak - 1)
    streak = worst = 0
    for tr in trades:
        streak = streak + 1 if tr["pnl"] < 0 else 0
        worst = max(worst, streak)

    def summ(ts):
        if not ts:
            return {"n": 0}
        w = [x for x in ts if x["pnl"] > 0]
        return {"n": len(ts), "win": round(len(w) / len(ts) * 100), "avg_r": round(st.mean(x["r"] for x in ts), 2),
                "best_r": round(max(x["r"] for x in ts), 1), "worst_r": round(min(x["r"] for x in ts), 1),
                "pnl": round(sum(x["pnl"] for x in ts)), "avg_days": round(st.mean(x["days"] for x in ts), 1)}
    res = {"from": dates[start], "to": dates[-1], "start": 100000, "end": round(eq[-1]),
           "return_pct": round((eq[-1] / 100000 - 1) * 100, 1), "qqq_pct": round((end_q / start_q - 1) * 100, 1),
           "max_drop_pct": round(mdd * 100, 1), "avg_in_stocks_pct": round(st.mean(x for _, _, x in curve), 1),
           "worst_losing_streak": worst, "all": summ(trades),
           "by_kind": {k: summ([x for x in trades if x["kind"] == k]) for k in ("Breakout", "Pullback", "Rebound", "Panic")},
           "by_regime": {k: summ([x for x in trades if x["regime"] == k]) for k in ("down", "base", "up")},
           "months": {}, "trades": trades[-40:], "curve": curve[::5]}
    for d, e, _ in curve:
        res["months"][d[:7]] = e
    yrs, prev = {}, 100000.0
    for d, e, _ in curve:
        yrs[d[:4]] = e
    res["years"] = {}
    for y in sorted(yrs):
        res["years"][y] = round((yrs[y] / prev - 1) * 100, 1)
        prev = yrs[y]
    qy, qp = {}, qcl[start - 1]
    for i in range(start, len(dates)):
        qy[dates[i][:4]] = qcl[i]
    res["qqq_years"] = {}
    for y in sorted(qy):
        res["qqq_years"][y] = round((qy[y] / qp - 1) * 100, 1)
        qp = qy[y]
    # longest stretch under a previous high, in sessions
    pk, run, longest = eq[0], 0, 0
    for e in eq:
        run = 0 if e >= pk else run + 1
        pk = max(pk, e)
        longest = max(longest, run)
    res["longest_under_high_days"] = longest
    res["core_sells"] = core_sells
    S.RISK, S.CAP, TARGET["base"] = dict(normal[0]), normal[1], normal[2]
    return res


def run(bars_csv, out_json):
    B = load(bars_csv)
    out = {"hunter_only": sim(B, False), "full_plan": sim(B, True)}
    # YY, 1 Dec: "can I double the risk to reach the goal in 5 months?" Same plan, bigger bets.
    base_risk, base_cap, base_max = dict(S.RISK), S.CAP, dict(S.MAX_SETUPS)
    S.RISK = {k: v * 2 for k, v in base_risk.items()}
    S.CAP = 0.20
    out["double_risk"] = sim(B, True)
    S.MAX_SETUPS = {k: v + 2 for k, v in base_max.items()}
    out["double_risk_more_setups"] = sim(B, True)
    S.RISK, S.CAP, S.MAX_SETUPS = base_risk, base_cap, base_max
    # Reviewer's open items (2 Dec): breakeven stop after the 2R half-sale, and the -8% account guard.
    out["breakeven"] = sim(B, True, breakeven=True)
    out["guard"] = sim(B, True, guard=True)
    out["breakeven_guard"] = sim(B, True, breakeven=True, guard=True)
    # YY, 2 Dec: "will the model buy the rebound after a sharp drop?" Same plan plus Rebound setups.
    out["rebound"] = sim(B, True, breakeven=True, rebound=True)
    out["rebound_only"] = sim(B, False, breakeven=True, rebound=True)
    # YY, 3 Dec: "use the window once the market turns Base; small steady wins lose to sudden drops." Bigger bets in
    # Base and Up only (Down unchanged), against double risk everywhere; all with the rebound plan.
    base_target = TARGET["base"]
    for name, risk, cap, tg in (("rebound_double", {"down": 0.02, "base": 0.02, "up": 0.04}, 0.20, None),
                                ("turn_2pct", {"down": 0.01, "base": 0.02, "up": 0.02}, 0.15, None),
                                ("turn_2pct_base65", {"down": 0.01, "base": 0.02, "up": 0.03}, 0.15, 65),
                                ("turn_3pct_base65", {"down": 0.01, "base": 0.03, "up": 0.03}, 0.20, 65)):
        S.RISK, S.CAP = risk, cap
        if tg:
            TARGET["base"] = tg
        out[name] = sim(B, True, breakeven=True, rebound=True)
        S.RISK, S.CAP = base_risk, base_cap
        TARGET["base"] = base_target
    # YY, 4 Dec: panic-day buys in beaten-down stocks, on top of the current plan (rebound), all stocks vs chips only.
    out["panic_all"] = sim(B, True, breakeven=True, rebound=True, panic="all")
    out["panic_chips"] = sim(B, True, breakeven=True, rebound=True, panic="chips")
    # YY, 4 Dec: add to winning setups (ARGX, ROIV) once they are 1R / 0.5R up, on top of the current plan.
    out["pyramid_1r"] = sim(B, True, breakeven=True, rebound=True, pyramid=1.0)
    out["pyramid_half_r"] = sim(B, True, breakeven=True, rebound=True, pyramid=0.5)
    # YY, 7 Dec: "quit entirely and be good at entering uphill early", on the Bold goal YY chose. Early = one close past
    # the line steps the market UP (two still step it down); full core = QQQ fills the whole gap the first night.
    S.RISK, S.CAP, TARGET["base"] = {"down": 0.01, "base": 0.03, "up": 0.03}, 0.20, 65
    out["bold_early"] = sim(B, True, breakeven=True, rebound=True, early=True)
    out["bold_full_core"] = sim(B, True, breakeven=True, rebound=True, full_core=True)
    out["bold_early_full_core"] = sim(B, True, breakeven=True, rebound=True, early=True, full_core=True)
    # YY, 7 Dec: "from December until March, 15 years or the past 2, it is flat or down": Bold most of the year, Balanced
    # sizing (1% risk, 10% per stock, Base 50%) from December to March.
    out["bold_winter_balanced"] = sim(B, True, breakeven=True, rebound=True,
                                      winter=dict(risk={"down": 0.01, "base": 0.01, "up": 0.02}, cap=0.10, base=50))
    # YY, 8 Dec: "I'm a risk taker; your mechanism sells everything on a scare, then earns back small." Race Bold against
    # a Risk-taker goal over 2 years and over the longest window the bars allow (2020 crash and 2022 bear included):
    # one close steps the market up (as fast as it steps down), the QQQ core leaves in steps, setup stops at least
    # 2.5 ATR wide, and up to 10% in a 2x Nasdaq fund (QLD, no margin) while it holds above its 50-day.
    for span, nd in (("2y", DAYS), ("long", 2000)):
        out[f"race_bold_{span}"] = sim(B, True, breakeven=True, rebound=True, days=nd)
        out[f"race_risk_taker_{span}"] = sim(B, True, breakeven=True, rebound=True, days=nd, early=True, step_core=True,
                                             wide=2.5, sleeve=0.10)
        out[f"race_risk_taker_no_sleeve_{span}"] = sim(B, True, breakeven=True, rebound=True, days=nd, early=True,
                                                       step_core=True, wide=2.5)
        # Bench 8 Dec: Breakout/Pullback buys lost to QQQ out-of-sample; does the whole account do better without them?
        out[f"race_risk_taker_no_trend_setups_{span}"] = sim(B, True, breakeven=True, rebound=True, days=nd, early=True,
                                                             step_core=True, wide=2.5, no_trend_setups=True)
        # YY, 9 Dec: a market dial instead of the Down/Base/Up switch. Pre-registered: the dial goes live for a goal only
        # if it beats that goal's race above in BOTH windows on return, with a worst fall at most 3 points deeper.
        out[f"race_risk_taker_dial_{span}"] = sim(B, True, breakeven=True, rebound=True, days=nd, early=True,
                                                  step_core=True, wide=2.5, dial=True)
        out[f"race_bold_dial_{span}"] = sim(B, True, breakeven=True, rebound=True, days=nd, dial=True)
    S.RISK, S.CAP, TARGET["base"] = base_risk, base_cap, base_target
    json.dump(out, open(out_json, "w"))
    for k, res in out.items():
        print(k, json.dumps({x: v for x, v in res.items() if x not in ("trades", "curve", "months", "by_kind", "by_regime")}))
        ms = sorted(res["months"])
        prev, line = 100000, []
        for m in ms:
            line.append(f"{m}:{(res['months'][m] / prev - 1) * 100:+.1f}%")
            prev = res["months"][m]
        print("  monthly:", " ".join(line))


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "fetch":
        fetch(sys.argv[2])
    elif len(sys.argv) >= 4 and sys.argv[1] == "run":
        run(sys.argv[2], sys.argv[3])
    else:
        print(__doc__)
        sys.exit(2)
