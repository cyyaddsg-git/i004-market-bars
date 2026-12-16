#!/usr/bin/env python3
"""The whole nightly plan as one program: data in, orders out. Same prices always give the same orders.

    python tools/nightly.py IN_DIR OUT_JSON [--goal careful|balanced|bold|risk] [--risk 0.5]

IN_DIR (fetched by the 21:40 SGT task just before it runs this):
    balance.json      get_account_balance            positions.json   get_account_positions
    snapshots.json    get_stock_snapshot rows (extended hours) for every holding, QQQ and the setup candidates
    bars/             get_stock_bars (daily, ~260) for every holding and QQQ
    sbars/            get_stock_bars (daily, ~60) for the hunter's top 10, the IPO watch and strategy.watch (YY's own picks)
    market.json       the Desk's market.json         prev.json        the Desk's current account.json
    etrade.json       optional: YY's E*Trade account, typed from YY's screenshot (no API): {"asof", "cash",
                      "positions": [{"symbol", "quantity", "cost_price", "last_price"}]}; its symbols need bars too
Writes the Desk's account.json with every order decided. The task only adds the news, the reasons and the headline
wording afterwards (strategy.reasons / risk), then runs `desk_engine.py check` before publishing.

Layers (YY, 1 Dec):
  Monthly  regime from QQQ (desk_engine.regime): Down 25% / Base 50% / Up 85% of the account in stocks.
  Daily    holdings stay only while in their own uptrend and above their stop; new money goes only to the setups the
           hunter finds (setups.find), sized by risk; in Base/Up, QQQ is bought toward the target.
Speed: half of the gap to the target per day, both ways. Orders: sells all at MARKET (7 Dec); buys half MARKET + half LIMIT (sell GTC a little higher,
buy DAY a little lower); a close under a stop sells everything the next day. Nothing needs YY after 22:30 SGT.
No account data is stored here: the numbers come in at run time and go to the private Desk only.
"""
from __future__ import annotations

import datetime as _dt
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import setups as SU  # noqa: E402
from desk_engine import NEXT, TARGET, regime  # noqa: E402
from preopen_plan import atr, bars_from, live_price  # noqa: E402

CASH_LIKE = {"SGOV"}
# YY's goal (7 Dec: "like FitLog asks muscle build, maintain or fat loss, the goal leads to a different strategy"), chosen
# on the Desk's Card. Each is a tested variant in data/backtest_setups.json (2 years, $100k start).
GOALS = {
    "careful": dict(name="Careful", bt="rebound_only", desc="Stock setups only, no QQQ core: more cash, smaller falls."),
    "balanced": dict(name="Balanced", bt="rebound", desc="Stock setups plus the QQQ core sized by the market, 1% risk per setup."),
    "bold": dict(name="Bold", bt="race_bold_2y", desc="3% risk per setup in Base and Up markets, up to 65% in stocks in Base."),
    # YY, 8 Dec: "I'm a risk taker; the plan sells everything on a scare, then earns back small." Raced against Bold on
    # the test bench (265 stocks, 2018-2026): +524% vs +322% long run, +53% vs +50% over 2 years; worst fall -27% vs -30%
    # long run, -20% vs -17% over 2 years. The 2x-fund sleeve lost in both windows, so it is not in the goal.
    "risk": dict(name="Risk-taker", bt="race_risk_taker_no_sleeve_2y",
                 desc="Bold sizing; buys back after one close, the QQQ core leaves in steps, setup stops 2.5 ATR wide. No margin."),
}
GOAL = "balanced"
EARLY = False       # one close past the line steps the market up (Risk-taker)
KEEP_CORE_UNTIL = "2026-12-26"  # two-week trial (YY, 11 Dec): only close-based stops sell; the QQQ core is not timed
STEP_CORE = False   # in a Down market the QQQ core leaves half per night, not all at once (Risk-taker)
GUARD = False


def load(p, default=None):
    try:
        return json.load(open(p))
    except (OSError, ValueError):
        return default


def r2(v):
    return None if v is None else round(v, 4 if abs(v) < 1 else 2)


def bars_dir(folder):
    out = {}
    if os.path.isdir(folder):
        for f in sorted(os.listdir(folder)):
            bars_from(load(os.path.join(folder, f), {}), out)
    return out  # {sym: [(date, high, low, close)] oldest first}


def plan(src):
    bal = load(os.path.join(src, "balance.json"), {})
    pos = load(os.path.join(src, "positions.json"), [])
    snaps = {x["symbol"]: x for x in load(os.path.join(src, "snapshots.json"), []) if isinstance(x, dict) and x.get("symbol")}
    prev = load(os.path.join(src, "prev.json"), {}) or {}
    market = load(os.path.join(src, "market.json"), []) or []
    B = bars_dir(os.path.join(src, "bars"))
    pst = prev.get("strategy") or {}
    prev_h = {h["s"]: h for h in prev.get("holdings", [])}
    usd = next((a for a in bal.get("account_currency_assets", []) if a.get("currency") == "USD"), {})
    cash = float(usd.get("cash_balance") or 0)

    # Monthly layer: the regime.
    q = B["QQQ"]
    qc = [x[3] for x in q]
    rg = regime(qc, EARLY)
    state = rg["state"]
    qpre = live_price(snaps.get("QQQ"), qc[-1])
    qmove = (qpre / qc[-1] - 1) * 100
    bounce = qmove >= 1.0

    # Holdings at tonight's prices.
    H = []
    for p in pos:
        s, qty, avg = p["symbol"], float(p["quantity"]), float(p["cost_price"])
        price = live_price(snaps.get(s), float(p["last_price"]))
        H.append(dict(s=s, qty=int(qty) if qty == int(qty) else qty, avg=avg, last=r2(price), mv=round(qty * price, 2),
                      pnl=round(qty * (price - avg), 2), pct=round((price / avg - 1) * 100, 2), group=(prev_h.get(s) or {}).get("group", "")))
    # YY's E*Trade account (4 Dec: "Card advice include coverage for this account until it is empty"): same stock rules,
    # no new buys there, and it counts in the whole-account stocks share that sizes everything else.
    et = load(os.path.join(src, "etrade.json"), {}) or {}
    prev_e = {h["s"]: h for h in ((pst.get("other") or {}).get("holdings") or [])}
    E = []
    for p in et.get("positions") or []:
        s, qty, avg = p["symbol"], float(p["quantity"]), float(p["cost_price"])
        price = live_price(snaps.get(s), float(p["last_price"]))
        E.append(dict(s=s, acct="E*Trade", qty=int(qty) if qty == int(qty) else qty, avg=avg, last=r2(price), mv=round(qty * price, 2),
                      pnl=round(qty * (price - avg), 2), pct=round((price / avg - 1) * 100, 2)))
    e_cash = float(et.get("cash") or 0)
    wb_net = sum(h["mv"] for h in H) + cash
    net = wb_net + sum(h["mv"] for h in E) + e_cash
    # Guard (YY's goal sheet, 1 Dec): the account 8% under its own high sizes as a Down market, whatever QQQ says.
    peak = max(float(pst.get("peak") or 0), net)
    # Backtest 2 Dec: the guard cost 7 points of return (+22.1% vs +29.0%) to save 1 point of worst fall (-11.7% vs
    # -12.8%), so it is off; the peak is still tracked and shown.
    guard = GUARD and net < 0.92 * peak
    size_state = "down" if guard else state
    target = TARGET[size_state] / 100 * net
    ipo = {i["s"]: i for i in pst.get("ipo") or []}
    held_setups = pst.get("held_setups") or {}

    def sell_lines(n, s, b, last, full_limit=False):
        """All of it at MARKET, one hour after the open (YY, 8 Dec: the open sells at the day's low). On 81 days after a stop
        break (31 stocks, Jul-Dec 2026, 30-minute bars) the price an hour after the open beat the open 65% of the time,
        +0.64% on average; 60% of those days made their low in the first hour."""
        from datetime import datetime
        from zoneinfo import ZoneInfo
        sgt = "23:30" if datetime.now(ZoneInfo("America/New_York")).utcoffset().total_seconds() == -5 * 3600 else "22:30"
        return f"Sell {n} MARKET 1 hour after the open ({sgt} SGT)", None

    def rule(h, old, held_setups):
        s = h["s"]
        b = B.get(s) or []
        last = h["last"]
        c = [x[3] for x in b]
        s200 = sum(c[-200:]) / 200 if len(c) >= 200 else None
        a = atr(b) if len(b) > 15 else last * 0.03
        lo20 = min(x[2] for x in b[-20:]) if len(b) >= 20 else last * 0.9
        stop = max([v for v in (old.get("stop"), r2(lo20 - 0.25 * a)) if v is not None]) if b else old.get("stop")
        if held_setups.get(s) and stop is not None:  # never below the stop the setup was bought with
            stop = max(stop, held_setups[s]["stop"])
        if (held_setups.get(s) or {}).get("half") and stop is not None:
            stop = max(stop, r2(h["avg"]))  # after the 2R half-sale the rest can no longer turn into a loss
        close = c[-1] if c else last
        up = (close > ipo[s]["buy1"]) if s in ipo else (s200 is not None and close > s200)
        line = f"{'its first-day close ' + str(ipo[s]['buy1']) if s in ipo else ('its 200-day ' + str(r2(s200)) if s200 else 'no 200-day')}"
        if stop is not None and close < stop:
            # Bench 8 Dec (265 stocks, 2016-2026): after a stop break, waiting up to 5 sessions beat selling at the open
            # out-of-sample both after a red pre-market (+1.58%, 543 cases) and a green one (+0.48%, 693 cases). Live for
            # every stop break from 10 Dec (YY: the plan kept selling at the low). The wait ends early on a close 2 ATR
            # under the break close (then out the next morning).
            w = old.get("wait")
            if not w and b:
                w = {"from": b[-1][0], "close": r2(close), "hard": r2(close - 2 * a)}
            if w:
                days = sum(1 for x in b if x[0] > w["from"])
                if days < 5 and close >= w["hard"]:
                    h.update(act="Hold", tgt=None, stop=stop, wait=w,
                             why=f"Closed {r2(close)} under its stop {stop} on {w['from']}: waiting up to 5 sessions ({days} so far), "
                                 f"since selling the next morning tested worse. Sells on a close under {w['hard']} or after day 5.")
                    return
            o, lim = sell_lines(int(h["qty"]), s, b, last)
            h.update(act="Sell", tgt=lim, stop=stop, order=o, _sold=h["mv"],
                     why=f"Closed {r2(close)} under its stop {stop}: full exit." + (" The 5-session wait is over." if w else ""))
            return
        hs = held_setups.get(s)
        if hs and hs.get("kind") == "Rebound":  # its own exits, not the trend rules: target, stop, 7 sessions
            days = sum(1 for x in b if x[0] > hs.get("d", "9999"))
            if days >= 7 and close < hs["tgt"]:
                o, lim = sell_lines(int(h["qty"]), s, b, last)
                h.update(act="Sell", tgt=lim, stop=stop, order=o, _sold=h["mv"], why=f"Rebound gave nothing in {days} sessions: out.")
            else:
                h.update(act="Sell", tgt=hs["tgt"], stop=max(stop or 0, hs["stop"]), order=f"Sell {int(h['qty'])} LIMIT {hs['tgt']} GTC",
                         why=f"Rebound trade: sells all at its 20-day average {hs['tgt']}; close under {max(stop or 0, hs['stop'])} → sell at next open.")
            return
        if hs and hs.get("tgt") and close >= hs["tgt"] and b:
            # A close through the target is a new chart, not an exit (YY, 16 Dec). Test 15 Dec: selling half after a
            # breakout day lost vs holding 10 days (strong close -0.42%, n 1,499; faded close -0.50%, n 225). So re-read it:
            # the stop rises to that day's low (the profit is locked in), the next target is 2 ATR over the close.
            old_t = hs["tgt"]
            hs["stop"] = r2(max(hs["stop"], b[-1][2]))
            hs["tgt"] = r2(close + 2 * a)
            hs.pop("half", None)
            stop = max(stop or 0, hs["stop"])
            h.update(act="Hold", tgt=hs["tgt"], stop=stop,
                     why=f"New high: closed {r2(close)} through its {old_t} target, so the chart is re-read, not sold. "
                         f"Stop raised to a close under {stop} (that day's low); next target {hs['tgt']} (2 ATR). "
                         f"No sale at a target: the stop does the selling.")
            return
        # Under the 200-day is a warning, not a sale (YY, 8 Dec: sells at the bottom on a fixed rule). Tested on 80 past
        # first signals: the stock was still up a median 1.3% 20 days later, so a holding under its 200-day stays and
        # leaves only on a close under its stop.
        # A bought setup keeps its upside target on the Hold row (YY, 15 Dec: "there is no uphill sell target").
        tgt = hs["tgt"] if hs and hs.get("tgt") and not hs.get("half") else None
        up_line = f" Target {tgt}: a close there raises the stop to that day's low and sets the next target (no sale)." if tgt else ""
        if not up:
            h.update(act="Hold", tgt=tgt, stop=stop,
                     why=f"{r2(close)}, under {line}: a warning, not a sale. Leaves only on a close under its stop {stop}." + up_line)
            return
        h.update(act="Hold", tgt=tgt, stop=stop, why=f"In its uptrend: closed {r2(close)} above {line}; stop {stop} (close-based)." + up_line)

    for h in H:
        if h["s"] in CASH_LIKE:
            h.update(act="Hold", tgt=None, stop=None, group="Cash", why=f"Cash parking at {h['last']}; holds until cash is needed for buys.")
        elif h["s"] != "QQQ":  # QQQ is the index core: sized by the regime target below, not by the stock rules
            rule(h, prev_h.get(h["s"]) or {}, held_setups)
    for h in E:
        rule(h, prev_e.get(h["s"]) or prev_h.get(h["s"]) or {}, {})  # the same stock keeps the same stop in both accounts
        if h.get("act") == "Hold":
            h["why"] += " No new buys in this account: when you move it to Webull, sell here and the plan sizes it there."


    # No forced trims of stocks on a downgrade (as in the backtest): they leave by their own stops and trend rules.
    # The QQQ core is what moves with the regime: it fills what the stocks leave, half the gap per night, and is sold
    # outright when the market turns Down.
    stocks_ex = lambda: sum(h["mv"] - h.get("_sold", 0) for h in H + E if h["s"] not in CASH_LIKE and not (h["s"] == "QQQ" and h in H))
    qh = next((h for h in H if h["s"] == "QQQ"), None)
    qv = qh["mv"] if qh else 0.0
    no_core = GOAL == "careful"
    want_q = 0.0 if size_state == "down" or no_core else max(0.0, min(target - stocks_ex(), 0.25 * net if size_state == "base" else target))
    if qh and _dt.date.today().isoformat() <= KEEP_CORE_UNTIL:
        qh.update(act="Hold", tgt=None, stop=None, why="Kept in the two-week trial: its sale would be market timing, not a stop.")
    elif qh and qv > want_q + 0.02 * net:
        n = int(qh["qty"]) if want_q == 0 else int(min(qh["qty"], math.ceil((qv - want_q) / 2 / qh["last"])))
        if STEP_CORE and want_q == 0 and qv > 0.03 * net:
            n = max(1, math.ceil(qh["qty"] / 2))  # Risk-taker: half tonight, the rest on the next night that still says Down
        o, lim = sell_lines(n, "QQQ", q, qh["last"])
        qh.update(act="Sell" if n == qh["qty"] else "Trim", tgt=lim, stop=None, order=o, _sold=n * qh["last"],
                  why="Careful goal: no QQQ core, the cash waits for stock setups." if no_core else f"Index core above its {TARGET[size_state]}% share: {('all out in a Down market' if size_state == 'down' else f'all out: your other stocks already fill the {TARGET[size_state]}% {size_state.title()} cap') if want_q == 0 else f'sell {n}, half the excess'}." + (" Risk-taker: half per night." if STEP_CORE and want_q == 0 and n < qh["qty"] else ""))
    elif qh:
        qh.update(act="Hold", tgt=None, stop=None, why=f"Index core, sized by the {size_state.title()} market target.")

    # Daily layer: setups from the hunter, then QQQ in Base/Up.
    held = {h["s"] for h in H}
    sbars = SU.load_bars(os.path.join(src, "sbars"))
    buys = []
    if qmove > -1.5:
        # Same limit as the backtest: new setups only fit in the room the regime target leaves after tonight's sales.
        buys = SU.find(market, sbars, snaps, net, size_state, held | set(pst.get("noRebuy") or []), list(ipo.values()),
                       room=max(0.0, target - stocks_ex()))
    else:
        buys = []
    setups_val = sum(b["qty"] * b["price"] for b in buys)
    want_q = 0.0 if size_state == "down" or no_core else max(0.0, min(target - stocks_ex() - setups_val, 0.25 * net if size_state == "base" else target))
    room = (want_q - (qv - (qh or {}).get("_sold", 0) if qh else 0.0))
    if size_state in ("base", "up") and room > 0.02 * net:
        qa = atr(q) or qpre * 0.02
        stop = r2(min(x[2] for x in q[-20:]) - 0.5 * qa)
        amt = room / 2
        n = int(amt / qpre)
        if n >= 2:
            dip = r2(qc[-1] - 0.5 * qa)
            buys.insert(0, {"s": "QQQ", "kind": "Index", "qty": n, "price": r2(qpre),
                            "order": f"Buy {n - n // 2} MARKET now (fills at the 22:30 open) + Buy {n // 2} LIMIT {dip} DAY",
                            "stop": stop, "tgt": None, "risk": round(n * (qpre - stop)),
                            "why": f"{state.title()} market: QQQ toward the {TARGET[state]}% target, half the gap tonight.",
                            "check": f"QQQ {r2(qpre)} before the open; regime {state}; stop {stop} close-based"})
    spend = sum(b["qty"] * b["price"] for b in buys)
    raised = sum(h.get("_sold", 0) for h in H if h.get("act") in ("Sell", "Trim"))
    short = spend - cash - raised * 0.5   # count on only half of tonight's sales (limits may not fill)
    sg = next((h for h in H if h["s"] == "SGOV"), None)
    if short > 0 and sg:
        n = int(min(sg["qty"], math.ceil(short / sg["last"])))
        sg.update(act="Sell", tgt=None, order=f"Sell {n} MARKET now (fills at the 22:30 open)", why=f"Cash parking: sell {n} to pay for tonight's buys.")

    # The Card's fields.
    for h in H:
        h.pop("_sold", None)
        if h.get("nowQty") is None:
            h.pop("nowQty", None)
    H.sort(key=lambda h: -h["mv"])
    lvl_lab, n_ = NEXT.get(state, ("200-day", 200))
    lvl = rg["next"]["level"] if "next" in rg else rg["ma200"]
    goal = {"sym": "QQQ", "title": {"down": "To Base", "base": "To Up", "up": "Up: stays above"}[state], "label": lvl_lab,
            "level": lvl, "need": 1 if EARLY and state != "up" else 2, "from": r2(min(x[2] for x in q[-20:])), "closes": [[x[0], r2(x[3])] for x in q[-10:]]}
    changes = []
    for h in H:
        o, p = h.get("order") or h["act"], (prev_h.get(h["s"]) or {})
        po = p.get("order") or p.get("act")
        if po != o:
            changes.append({"s": h["s"], "t": f"{po or 'none'} → {o}"})
        elif p and p.get("tgt") != h.get("tgt"):
            changes.append({"s": h["s"], "t": f"{o}: target {p.get('tgt') or 'none'} → {h.get('tgt') or 'none'}"})
    prev_b = {b["s"] for b in pst.get("buys") or []}
    for b in buys:
        if b["s"] not in prev_b:
            changes.append({"s": b["s"], "t": f"New {b['kind'].lower()} buy: {b['why']}"})
    for s in prev_b - {b["s"] for b in buys} - held:
        changes.append({"s": s, "t": "Buy dropped: its setup no longer holds tonight"})
    for b in buys:
        if b.get("tgt"):
            held_setups.setdefault(b["s"], {"tgt": b["tgt"], "stop": b["stop"], "kind": b["kind"], "d": q[-1][0]})
    ranked = [m["s"] for m in SU.strong(market)[:4]]
    by = {m["s"]: m for m in market}
    rebuy = [{"s": "QQQ", "level": lvl, "from": goal["from"], "price": r2(qpre), "note": "first", "first": True}] + [
        {"s": s, "level": r2(by[s].get("hi52")), "from": r2(by[s].get("s50")), "price": r2(by[s].get("p"))} for s in ranked]
    # YY's watch list (3 Dec: "add MU"): checked every night by the same setup rules, no exceptions. The line on the
    # Desk is where a Breakout becomes possible: a close above both its 50-day and its 200-day.
    watch = list(dict.fromkeys(pst.get("watch") or []))
    for s in watch:
        m, b = by.get(s) or {}, sbars.get(s) or []
        line = max(x for x in (m.get("s50"), m.get("s200")) if x) if (m.get("s50") or m.get("s200")) else None
        low = min((float(x["low"]) for x in b[-20:]), default=None)
        if line and s not in ranked:
            rebuy.append({"s": s, "level": r2(line), "from": r2(low or m.get("lo52") or line * 0.8), "price": r2(m.get("p") or line), "note": "watch"})
    sells = [h for h in H if h.get("act") in ("Sell", "Trim")]
    parts = []
    if sells:
        parts.append("sell " + ", ".join(h["s"] for h in sells[:2]))
    if buys:
        parts.append("buy " + ", ".join(b["s"] for b in buys[:2]))
    headline = f"{state.title()} market: " + ("; ".join(parts) if parts else "hold, no new trades")
    stocks_now = sum(h["mv"] for h in H + E if h["s"] not in CASH_LIKE)
    for h in E:
        h.pop("_sold", None)
    E.sort(key=lambda h: -h["mv"])
    import datetime, zoneinfo
    today = datetime.datetime.now(zoneinfo.ZoneInfo("America/New_York"))
    acc = dict(asof=today.strftime("%-d %b %Y, %H:%M ET") + " pre-market (Webull live)", planName=today.strftime("%a %-d %b"), planDay=q[-1][0], net=round(wb_net, 2), mv=round(wb_net - cash, 2), cash=round(cash, 2),
               pnl=round(sum(h["pnl"] for h in H), 2), pnlPct=0, missing="", market=f"QQQ {r2(qpre)} ({qmove:+.1f}% vs close)",
               accuracy=prev.get("accuracy", {}), holdings=H, base=None,
               strategy=dict(asof=today.strftime("%-d %b"), ver=1, peak=round(peak, 2), guard=guard, headline=headline[:90], regime={"state": state, "target": TARGET[state], "ma20": rg["ma20"], "ma200": rg["ma200"]},
                             goal=goal, turn=f"QQQ closes above {lvl:.1f}" + ("" if EARLY and state != "up" else " two days in a row"), reasons=[], risk="",
                             buys=buys, ipo=list(ipo.values()), held_setups={k: v for k, v in held_setups.items() if k in held or k in {b['s'] for b in buys}},
                             changes=changes, rebuy=rebuy, watch=watch, noRebuy=pst.get("noRebuy", ["BULL", "ORBS", "OPEN", "LIDR", "CHA"]),
                             exposure={"now": round(stocks_now / net * 100, 1), "target": TARGET[state], "whole": round(net, 2)},
                             other={"acct": "E*Trade", "asof": et.get("asof"), "cash": e_cash, "holdings": E} if E else None))
    return acc


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    if "--risk" in sys.argv:  # e.g. --risk 0.5 while the hunter's backtest is not in yet (YY, 1 Dec)
        k = float(sys.argv[sys.argv.index("--risk") + 1])
        SU.RISK = {r: v * k for r, v in SU.RISK.items()}
    global GOAL
    if "--goal" in sys.argv:
        GOAL = sys.argv[sys.argv.index("--goal") + 1]
        assert GOAL in GOALS, f"goal must be one of {list(GOALS)}"
        if GOAL in ("bold", "risk"):
            SU.RISK, SU.CAP = {"down": 0.01, "base": 0.03, "up": 0.03}, 0.20
            TARGET["base"] = 65
        if GOAL == "risk":
            global EARLY, STEP_CORE
            SU.WIDE, EARLY, STEP_CORE = 2.5, True, True
    acc = plan(sys.argv[1])
    g = GOALS[GOAL]
    try:
        bt = json.load(open(os.path.join(HERE, "..", "data", "backtest_setups.json")))[g["bt"]]
        res = dict(ret=bt["return_pct"], drop=bt["max_drop_pct"], qqq=bt["qqq_pct"])
    except (OSError, KeyError, ValueError):
        res = {}
    acc["strategy"]["style"] = dict(id=GOAL, name=g["name"], desc=g["desc"], **res)
    json.dump(acc, open(sys.argv[2], "w"))
    st = acc["strategy"]
    print(st["headline"])
    for h in acc["holdings"] + ((st.get("other") or {}).get("holdings") or []):
        print(f"  {h['s']:6} {h['act']:5} {h.get('order') or ''}{'  [' + h['acct'] + ']' if h.get('acct') else ''}")
    for b in st["buys"]:
        print(f"  BUY {b['s']:6} {b['order']}  stop {b['stop']}")
    for c in st["changes"]:
        print(f"  changed {c['s']}: {c['t']}")


if __name__ == "__main__":
    main()
