#!/usr/bin/env python3
"""Advice engine for the private i004 Desk: market regime, daily step size, and a pre-publish checker.

    python tools/desk_engine.py regime BARS_DIR            QQQ regime, stock target and the next step's line, as JSON
    python tools/desk_engine.py check ACCOUNT_JSON [PREV]  exit 1 and list every problem when the plan disagrees with itself

BARS_DIR holds get_stock_bars answers (daily, ~260 bars) that include QQQ.
Nothing here holds account data: the numbers come in at run time and go to the private Desk only.

Regime (QQQ daily closes, each compared with that day's own averages; it changes only after two closes in a row):
  Down -> Base  two closes above the 20-day average
  Base -> Up    two closes above the 200-day average
  Up   -> Base  two closes under the 200-day average
  Base -> Down  two closes under the 20-day average
Stock target per regime: Down 25%, Base 50%, Up 85% of the account (SGOV and cash are not stocks).
Speed (YY, 1 Dec): buying and selling both move at most half of the gap between today's stock share and the target
per day. Limits above the price may cover more: they only fill into strength. Stop exits are never held back.
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from preopen_plan import bars_from  # noqa: E402

TARGET = {"down": 25, "base": 50, "up": 85}
TRIAL_UNTIL = "2026-12-26"  # same date as nightly.KEEP_CORE_UNTIL: the two-week trial
NEXT = {"down": ("20-day", 20), "base": ("200-day", 200)}
CASH_LIKE = {"SGOV"}
STEP = 1 / 2


def regime(closes: list[float], early: bool = False) -> dict:
    """Walk the last ~60 sessions through the regime rules and return where QQQ stands now.
    early=True (tested 7 Dec, YY: "be good at entering uphill early"): a step UP needs one close past the line, not two;
    steps down still need two."""
    def sma(i, n):
        return sum(closes[i - n + 1:i + 1]) / n

    start = 200
    if len(closes) < start + 2:
        raise SystemExit("need at least 202 daily closes")
    state = "up" if closes[start] > sma(start, 200) else "down"
    for i in range(start + 1, len(closes)):
        a20 = [closes[j] > sma(j, 20) for j in (i - 1, i)]
        a200 = [closes[j] > sma(j, 200) for j in (i - 1, i)]
        if state == "down" and (a20[-1] if early else all(a20)):
            state = "base"
        elif state == "base" and (a200[-1] if early else all(a200)):
            state = "up"
        elif state == "base" and not any(a20):
            state = "down"
        elif state == "up" and not any(a200):
            state = "base" if any(a20) else "down"
    i = len(closes) - 1
    ma20, ma200 = sma(i, 20), sma(i, 200)
    out = {"state": state, "target": TARGET[state], "ma20": round(ma20, 2), "ma200": round(ma200, 2), "close": closes[-1]}
    if state in NEXT:
        label, n = NEXT[state]
        level = ma20 if n == 20 else ma200
        streak = 0
        for j in range(i, i - 10, -1):
            if closes[j] > sma(j, n):
                streak += 1
            else:
                break
        out["next"] = {"label": label, "level": round(level, 2), "need": 2, "streak": streak,
                       "state": "base" if state == "down" else "up", "target": TARGET["base" if state == "down" else "up"]}
    return out


def exposure(acc: dict) -> float:
    """Share of the account in stocks, in percent (cash and SGOV excluded)."""
    net = float(acc.get("net") or 0)
    stocks = sum(float(h.get("mv") or 0) for h in acc.get("holdings", []) if h["s"] not in CASH_LIKE and h.get("group") != "Cash")
    return round(stocks / net * 100, 1) if net else 0.0


def step(acc: dict, target: float) -> float:
    """Dollar amount the plan may move toward the target today (positive = sell, negative = buy)."""
    net = float(acc.get("net") or 0)
    return round((exposure(acc) - target) / 100 * net * STEP, 2)


def _sells_now(h: dict) -> bool:
    o = (h.get("order") or "").lower()
    return bool(h.get("nowQty")) or "at market" in o or (h.get("act") in ("Sell", "Trim") and h.get("tgt") is None)


def check(acc: dict, prev: dict | None = None) -> list[str]:
    """Every way the plan can contradict itself or the account. An empty list means it may be published."""
    err = []
    st = acc.get("strategy") or {}
    H = acc.get("holdings", [])
    net = float(acc.get("net") or 0)
    cash = float(acc.get("cash") or 0)
    # 1. Each holding: a known action, a sane limit, stops that never move down.
    prev_by = {h["s"]: h for h in (prev or {}).get("holdings", [])}
    for h in H:
        s, last, act, tgt, stop = h["s"], float(h.get("last") or 0), h.get("act"), h.get("tgt"), h.get("stop")
        if act not in ("Sell", "Trim", "Hold", "Buy"):
            err.append(f"{s}: unknown action {act!r}")
        if act in ("Sell", "Trim") and tgt is not None and not h.get("nowQty"):
            if tgt < last * 0.97:
                err.append(f"{s}: limit {tgt} is under the price {last}, it would sell at once; say 'at market' instead")
            if tgt > last * 1.15:
                err.append(f"{s}: limit {tgt} is more than 15% above {last}, not a real exit")
        o = h.get("order") or ""
        if act in ("Sell", "Trim") and tgt is not None and "GTC" not in o and o and "market" not in o.lower():
            err.append(f"{s}: limit order line has no GTC: {o!r}")
        ps = (prev_by.get(s) or {}).get("stop")
        if ps is not None and stop is not None and stop < ps - 1e-9:
            err.append(f"{s}: stop moved down {ps} -> {stop}")
    # 2. Starter buys: checked, stopped, small, and paid for.
    buys = st.get("buys") or []
    spend = 0.0
    for b in buys:
        for k in ("s", "qty", "price", "order", "stop", "check"):
            if b.get(k) in (None, ""):
                err.append(f"buy {b.get('s')}: missing {k}")
        v = float(b.get("qty") or 0) * float(b.get("price") or 0)
        spend += v
        bold = ((st.get("style") or {}).get("id") == "bold")
        cap = 0.25 if b.get("s") == "QQQ" else 0.20 if bold else 0.10  # QQQ up to a quarter at Base; Bold goal 20% per stock
        if net and v > net * cap:
            err.append(f"buy {b.get('s')}: {v:,.0f} is over {cap:.0%} of the account")
        if b.get("stop") is not None and b.get("price") and b["stop"] >= b["price"]:
            err.append(f"buy {b.get('s')}: stop {b['stop']} is not under the price {b['price']}")
    if spend > 0 and cash - spend < 0:
        err.append(f"planned buys {spend:,.0f} exceed cash {cash:,.0f}")
    # 3. Regime and exposure agree with the orders.
    rg = st.get("regime") or {}
    if rg.get("state") not in TARGET:
        err.append("strategy.regime.state missing")
    else:
        ex, tg = exposure(acc), rg.get("target") or TARGET[rg["state"]]   # the chosen goal may move the cap (Bold: Base 65)
        sells = [h for h in H if h.get("act") in ("Sell", "Trim")]
        # 11-26 Dec: only stops sell (YY, 11 Dec). Was read only from the QQQ row's text, so the check
        # failed every plan once YY sold that QQQ (18 Dec) although the trial still runs.
        import datetime as _dt
        trial = (any("two-week trial" in (h.get("why") or "") for h in H)
                 or _dt.date.today().isoformat() <= TRIAL_UNTIL)
        if ex > tg + 5 and not sells and not trial:
            err.append(f"{ex}% in stocks is over the {tg}% target but nothing sells")
        cap = max(0.0, step(acc, tg)) * 1.25
        # Only the index core moves by steps; a stock's own exit (stop, trend) sells in full at the open (YY, 7 Dec).
        part = sum(sum(int(n) for n in re.findall(r"Sell (\d+) MARKET", h.get("order") or "")) * float(h.get("last") or 0)
                   for h in H if h.get("s") == "QQQ")
        if part > cap + 1:
            err.append(f"part sales at today's price {part:,.0f} exceed today's step {cap:,.0f}: move the rest to a limit")
        if rg["state"] == "down" and any(not b.get("check") for b in buys):
            err.append("a buy in a Down market needs its pre-open check")
    # 4. The headline says what the orders do, nothing else.
    hl = (st.get("headline") or "").lower()
    if len(hl.split()) > 10:
        err.append("headline is over 10 words")
    if not any(_sells_now(h) for h in H) and re.search(r"\bsell(?:s|ing)? (?:\w+ )?(now|at the open|everything|at market)", hl):
        err.append("headline says sell now, but no order sells at today's price")
    if not buys and re.search(r"\bbuy\b(?! back)", hl) and rg.get("state") == "down":
        err.append("headline says buy, but there is no buy order")
    # 5. Every change against yesterday's plan is explained.
    if prev:
        said = {c.get("s") for c in st.get("changes") or []}
        prev_buys = {b["s"] for b in ((prev.get("strategy") or {}).get("buys") or [])}
        for h in H:
            p = prev_by.get(h["s"])
            if p and ((p.get("order") or p.get("act")) != (h.get("order") or h.get("act")) or p.get("tgt") != h.get("tgt")) and h["s"] not in said:
                err.append(f"{h['s']}: order changed since the last plan but is not in strategy.changes")
        for b in buys:
            if b["s"] not in prev_buys and b["s"] not in said:
                err.append(f"buy {b['s']}: new since the last plan but is not in strategy.changes")
    # 6. Every order works by itself once placed before the open: YY sleeps after 23:30 SGT and reads order types literally.
    lines = [(h["s"], h.get("order") or "") for h in H] + [(b.get("s"), b.get("order") or "") for b in buys]
    for s_, o in lines:
        if re.search(r"02:30|switch to market|market at \d", o, re.I):
            err.append(f"{s_}: order needs YY awake after the open: {o!r}")
        if re.search(r"\bat (the )?open\b", o, re.I) and not re.search(r"\bMARKET\b", o):
            err.append(f"{s_}: say MARKET or LIMIT, not 'at open': {o!r}")
    if not st.get("asof"):
        err.append("strategy.asof missing")
    return err


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "regime":
        bars = {}
        for f in sorted(glob.glob(os.path.join(sys.argv[2], "*"))):
            try:
                bars_from(json.load(open(f)), bars)
            except (ValueError, OSError):
                pass
        if "QQQ" not in bars:
            raise SystemExit("no QQQ bars found")
        print(json.dumps(regime([b[3] for b in bars["QQQ"]])))
        return
    if len(sys.argv) >= 3 and sys.argv[1] == "check":
        acc = json.load(open(sys.argv[2]))
        prev = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else None
        rg = (acc.get("strategy") or {}).get("regime") or {}
        tg = rg.get("target") or TARGET.get(rg.get("state"), 0)
        print(f"in stocks {exposure(acc)}% · target {tg}% · today's step {step(acc, tg):+,.0f} USD (+ = sell)")
        errs = check(acc, prev)
        for e in errs:
            print("FAIL", e)
        print("OK" if not errs else f"{len(errs)} problem(s): fix before publishing")
        sys.exit(1 if errs else 0)
    print(__doc__)
    sys.exit(2)


if __name__ == "__main__":
    main()
