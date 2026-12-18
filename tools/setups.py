#!/usr/bin/env python3
"""Daily setup hunter for the private i004 Desk: finds the few stocks set up for a big short move, with the exact orders.

    python tools/setups.py rank MARKET_JSON [N]
        Strongest N names (default 10) from the Desk's market.json, then up to N rebound candidates (far under their
        52-week high, up today), as symbols, one per line: fetch their daily bars.
    python tools/setups.py find MARKET_JSON BARS_DIR SNAPSHOTS_JSON --net NET --regime down|base|up
                           [--held SYM,SYM] [--ipo IPO_JSON]
        Setups for tonight as JSON (a list of strategy.buys entries), strongest first.

Two layers, one plan (YY, 1 Dec): the monthly layer sets how much risk is allowed (regime); this daily layer finds where.
A setup is only taken in a stock that is in its own uptrend (close above its 50-day and 200-day), so a falling
market never pushes the plan into falling stocks. Kinds:
  Breakout  close above the highest high of the 20 sessions before it, on volume 1.5x its 20-day average
  Pullback  an uptrend stock back at its 20-day average (low touched it, close within 1.5% above it)
  IPO       a listing under ~6 months closing above its first-day close (no 200-day yet)
Orders (nothing needs YY after the open): half MARKET at the open + half LIMIT DAY a little lower.
Stop: close-based, under the setup's level by 1 ATR (Pullback 1.5 ATR, IPO 8%). Target: 2x the risk.
Size: risk 1% of the account (2% in an Up market) between entry and stop, max 10% of the account per stock.
How many: Down 2 · Base 3 · Up 4. Skip a stock up more than 8% before the open (no chasing) or already held.
Account numbers arrive at run time only; nothing here holds account data.
"""
from __future__ import annotations

import glob
import json
import math
import os
import re
import sys

MAX_SETUPS = {"down": 2, "base": 3, "up": 4}
RISK = {"down": 0.01, "base": 0.01, "up": 0.02}
CAP = 0.10
WIDE = None  # Risk-taker goal (bench 8 Dec): Breakout/Pullback stops at least WIDE ATR under the close
PREF = re.compile(r"^[A-Z]{3,5}[LMNOPZ]$")  # preferred and note lines in the list (AGNCL, HBANZ...)


def strong(market: list[dict]) -> list[dict]:
    """Stocks in their own uptrend, strongest first: distance above the 50-day plus closeness to the 52-week high."""
    out = []
    for m in market:
        p, s50, s200, hi = m.get("p"), m.get("s50"), m.get("s200"), m.get("hi52")
        if not (p and s50 and s200 and hi) or p < 20 or not m.get("atr"):
            continue
        if PREF.match(m["s"]) and m["s"] not in ("GOOGL", "FOXA", "NWSA"):
            continue
        if p > s50 > s200 * 0.98 and p > s200:
            m = dict(m, score=round((p / s50 - 1) * 100 + 50 * (p / hi), 2))
            out.append(m)
    return sorted(out, key=lambda m: -m["score"])


def load_bars(folder: str) -> dict:
    """{symbol: [bar dicts oldest first]} from any get_stock_bars answers saved in a folder."""
    out = {}

    def walk(o):
        if isinstance(o, dict):
            if "symbol" in o and isinstance(o.get("result"), list):
                rows = [b for b in o["result"] if float(b.get("close") or 0) > 0]
                out[o["symbol"]] = sorted(rows, key=lambda b: b["time"])
                return
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    for f in sorted(glob.glob(os.path.join(folder, "*"))):
        try:
            walk(json.load(open(f)))
        except (ValueError, OSError):
            pass
    return out


def atr(b, n=14):
    tr = [max(float(b[i]["high"]) - float(b[i]["low"]), abs(float(b[i]["high"]) - float(b[i - 1]["close"])),
              abs(float(b[i]["low"]) - float(b[i - 1]["close"]))) for i in range(1, len(b))]
    return sum(tr[-n:]) / min(n, len(tr)) if tr else None


def r2(v):
    return round(v, 4 if v < 1 else 2)


def detect(sym: str, b: list[dict], m: dict | None, ipo: dict | None):
    """The one setup this stock shows today, or None. Returns (kind, level, stop, why)."""
    if len(b) < 22 and not ipo:
        return None
    c = float(b[-1]["close"]); lo = float(b[-1]["low"]); a = atr(b) or c * 0.03
    if ipo:
        line = ipo["buy1"]
        if len(b) < 11:  # at least 10 sessions after the first day before any buy (price discovery)
            return None
        if c > line:
            return ("IPO", line, r2(c * 0.92), f"holding above its first-day close {line} ({(c / line - 1) * 100:.1f}% above)")
        return None
    hi20 = max(float(x["high"]) for x in b[-21:-1])
    vol = float(b[-1].get("volume") or 0); v20 = sum(float(x.get("volume") or 0) for x in b[-21:-1]) / 20
    if c > hi20 and v20 and vol >= 1.5 * v20:
        return ("Breakout", hi20, r2(hi20 - a), f"closed {r2(c)} above its 20-day high {r2(hi20)} on {vol / v20:.1f}x volume")
    s20 = (m or {}).get("s20") or sum(float(x["close"]) for x in b[-20:]) / 20
    if lo <= s20 * 1.003 and s20 <= c <= s20 * 1.015:
        return ("Pullback", s20, r2(s20 - 1.5 * a), f"pulled back to its 20-day {r2(s20)} in an uptrend and held it")
    return None


def detect_rebound(sym: str, b: list[dict]):
    """Rebound (YY, 2 Dec: "buy the rebound after a sharp drop"): a stock that fell 20%+ from its 20-day high to a new
    20-day low within the last 3 sessions, then today closes above yesterday's high on an up day (a reversal).
    Returns (kind, level, stop, why, target) or None. Target = the 20-day average (where rebounds usually stall);
    stop = today's low - 0.25 ATR, close-based."""
    if len(b) < 25:
        return None
    t, y = b[-1], b[-2]
    c, o = float(t["close"]), float(t["open"])
    hi20 = max(float(x["high"]) for x in b[-21:-1])
    lo3 = min(float(x["low"]) for x in b[-3:])
    lo20 = min(float(x["low"]) for x in b[-20:])
    if lo3 > lo20 or lo3 > hi20 * 0.80:
        return None
    if not (c > float(y["high"]) and c > o):
        return None
    a = atr(b) or c * 0.03
    tgt = sum(float(x["close"]) for x in b[-20:]) / 20
    if tgt < c * 1.03:
        return None
    stop = r2(float(t["low"]) - 0.25 * a)
    return ("Rebound", c, stop, f"fell {(1 - lo3 / hi20) * 100:.0f}% from its 20-day high, then closed {r2(c)} above yesterday's high", r2(tgt))


def rebound_rank(market: list[dict], n=10) -> list[str]:
    """Candidates for a rebound: liquid stocks far under their 52-week high that rose today, biggest rise first."""
    out = [m for m in market if (m.get("p") or 0) >= 20 and m.get("hi52") and m["p"] < 0.85 * m["hi52"] and (m.get("ch") or 0) > 0
           and not (PREF.match(m["s"]) and m["s"] not in ("GOOGL", "FOXA", "NWSA"))]
    return [m["s"] for m in sorted(out, key=lambda m: -(m.get("ch") or 0))[:n]]


def find(market, bars, snaps, net, regime, held=(), ipos=(), room=None):
    by = {m["s"]: m for m in market}
    ranked = strong(market)
    order = [m["s"] for m in ranked]
    ipo_by = {i["s"]: i for i in ipos}
    cands = [s for s in order if s in bars] + [s for s in ipo_by if s in bars and s not in order]
    out = []
    risk = RISK[regime] * net
    for s in cands:
        if s in held:
            continue
        b = bars[s]
        d = detect(s, b, by.get(s), ipo_by.get(s))
        if not d:
            continue
        kind, level, stop, why = d
        q = snaps.get(s) or {}
        pre = float(q.get("extend_hour_last_price") or q.get("price") or b[-1]["close"])
        close = float(b[-1]["close"])
        if pre > close * 1.08:
            continue  # gapped up too far before the open: no chasing
        if pre <= stop:
            continue  # already under the stop
        a = atr(b) or close * 0.03
        if WIDE and kind != "IPO":
            stop = r2(min(stop, close - WIDE * a))
        dip = r2(max(level, close - 0.5 * a)) if kind != "IPO" else r2(max(level * 1.02, close - 0.5 * a))
        entry = (pre + dip) / 2
        per = entry - stop
        if per <= 0:
            continue
        qty = int(min(risk / per, CAP * net / max(entry, pre), (room if room is not None else 1e18) / max(entry, pre)))
        if qty < 2:
            continue
        if room is not None:
            room -= qty * max(entry, pre)
        h1, h2 = qty - qty // 2, qty // 2
        tgt = r2(entry + 2 * per)
        out.append({"s": s, "kind": kind, "qty": qty, "price": r2(pre),
                    "order": f"Buy {h1} MARKET now (fills at the 22:30 open) + Buy {h2} LIMIT {dip} DAY",
                    "stop": stop, "tgt": tgt, "risk": round(qty * per),
                    "why": f"{kind}: {why}.",
                    "check": f"{s} {r2(pre)} before the open (closed {r2(close)}); stop {stop} close-based; target {tgt} (2x risk); risk ${qty * per:,.0f}"})
        if len(out) >= MAX_SETUPS[regime]:
            break
    # Rebounds (backtest 2 Dec: 44 trades, 65% won, +0.45x risk each; full plan +40.2% vs +28.3%): any stock with bars
    # in the folder that shows a sharp drop and a reversal day, while slots and room remain. Whole position exits at the
    # 20-day average (tgt); 7 sessions without it, sell.
    for s, b in bars.items():
        if len(out) >= MAX_SETUPS[regime]:
            break
        if s in held or any(o["s"] == s for o in out) or float(b[-1]["close"]) < 20:
            continue
        d = detect_rebound(s, b)
        if not d:
            continue
        kind, level, stop, why, tgt = d
        q = snaps.get(s) or {}
        close = float(b[-1]["close"])
        pre = float(q.get("extend_hour_last_price") or q.get("price") or close)
        if pre > close * 1.08 or pre <= stop or pre >= tgt:
            continue
        a = atr(b) or close * 0.03
        dip = r2(close - 0.5 * a)
        entry = (pre + dip) / 2
        per = entry - stop
        if per <= 0:
            continue
        qty = int(min(RISK[regime] * net / per, CAP * net / max(entry, pre), (room if room is not None else 1e18) / max(entry, pre)))
        if qty < 2:
            continue
        if room is not None:
            room -= qty * max(entry, pre)
        h1, h2 = qty - qty // 2, qty // 2
        out.append({"s": s, "kind": kind, "qty": qty, "price": r2(pre),
                    "order": f"Buy {h1} MARKET now (fills at the 22:30 open) + Buy {h2} LIMIT {dip} DAY",
                    "stop": stop, "tgt": tgt, "risk": round(qty * per), "why": f"Rebound: {why}; aims for its 20-day average {tgt}.",
                    "check": f"{s} {r2(pre)} before the open (closed {r2(close)}); stop {stop} close-based; target {tgt} (sell all); risk ${qty * per:,.0f}"})
    return out


def main():
    a = sys.argv[1:]
    if len(a) >= 2 and a[0] == "rank":
        n = int(a[2]) if len(a) > 2 else 10
        mk = json.load(open(a[1]))
        top = [m["s"] for m in strong(mk)[:n]]
        for x in top + [x for x in rebound_rank(mk, n) if x not in top]:
            print(x)
        return
    if len(a) >= 4 and a[0] == "find":
        market, bars = json.load(open(a[1])), load_bars(a[2])
        snaps = {x["symbol"]: x for x in json.load(open(a[3])) if isinstance(x, dict) and x.get("symbol")}
        opt = {"--net": None, "--regime": "down", "--held": "", "--ipo": None}
        rest = a[4:]
        while rest:
            k = rest.pop(0)
            opt[k] = rest.pop(0)
        ipos = json.load(open(opt["--ipo"])) if opt["--ipo"] else []
        res = find(market, bars, snaps, float(opt["--net"]), opt["--regime"], set(filter(None, opt["--held"].split(","))), ipos)
        print(json.dumps(res, indent=1))
        return
    print(__doc__)
    sys.exit(2)


if __name__ == "__main__":
    main()
