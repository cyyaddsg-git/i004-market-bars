#!/usr/bin/env python3
"""Fall map for the Desk (YY, 15 Dec): where QQQ stands between this season's first and second fall.

    python tools/fallmap.py QQQ_BARS_JSON OUT_JSON [ACCOUNT_JSON [STOCK_BARS_JSON]]

STOCK_BARS_JSON (optional, the holdings' daily bars): with it each holding gets its hill-2 sell price (YY, 15 Dec:
"what is the selling target price for each stock based on such QQQ chart?"): its last close moved by its 60-day
beta to QQQ, at QQQ 657 (recovery on) and at the middle's high so far. A stock whose daily moves follow QQQ weakly
(correlation under 0.6) is marked: QQQ does not predict it, so its own target and stop decide.

ACCOUNT_JSON (optional) is the Desk's account.json (tonight's plan); with it the map answers YY's three questions
(15 Dec): what trend is the market in, what stops the loss, what earns money (existing stocks or a new one).
The past seasons' closes come from data/qqq_seasons.json.

QQQ_BARS_JSON is a get_stock_bars answer (daily, count >= 120). Writes the Desk's falls.json: the closes since
1 Sep, the season's phases, the sell zone, the fall-2 line, the buy-back zone and today's call. The past seasons'
falls are fixed below (peak close -> low close). YY's plan: sell everything near the middle's high, buy back in the
second fall. Two past seasons are a hint, not a forecast; the price lines decide, the dates only guide.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
UP_LINE = 657.0                                # the ceiling of the 9-14 Dec bounces: a close above it = recovery on

PAST = [
    {"season": "2024–25", "f1": ["16 Dec", "14 Jan", -6.0], "mid": ["14 Jan", "19 Feb", 6.8], "f2": ["19 Feb", "13 Mar", -13.2]},
    {"season": "2025–26", "f1": ["29 Oct", "20 Nov", -7.9], "mid": ["20 Nov", "28 Jan", 8.3], "f2": ["28 Jan", "30 Mar", -11.7]},
]
F1 = {"peak": ["2026-10-06", 759.66], "low": ["2026-11-20", 608.45]}
MID_HIGH = ["2026-12-03", 672.16]              # highest close since the fall-1 low (updated below)
MID_UP = (6.8, 8.3)                            # past middles rose this much from the fall-1 low
F2_DROP = (11.7, 13.2)                         # past second falls dropped this much from the middle's high
F2_WINDOW = ["2027-01-25", "2027-03-31"]       # both past second falls ran late Jan / mid Feb -> March


def load_closes(path):
    """{symbol: {date: close}} from a get_stock_bars answer (any nesting)."""
    rows = {}

    def walk(o):
        if isinstance(o, dict):
            if o.get("symbol") and isinstance(o.get("result"), list):
                rows.setdefault(o["symbol"], []).extend(o["result"])
                return
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(json.load(open(path)))
    return {k: {r["time"][:10]: float(r["close"]) for r in v} for k, v in rows.items()}


def hill2_targets(q, sc, acc, levels):
    """Each holding's estimated price when QQQ closes at each of `levels` (beta from 60 daily closes)."""
    st = (acc or {}).get("strategy") or {}
    hs = list((acc or {}).get("holdings") or []) + list((st.get("other") or {}).get("holdings") or [])
    qd = sorted(q)
    out, seen = [], {}
    for h in hs:
        s = h.get("s")
        if s in seen:
            seen[s]["qty"] += h.get("qty") or 0
            continue
        d = sc.get(s) or (q if s == "QQQ" else None)
        if not d:
            continue
        days = [x for x in qd[-61:] if x in d]
        if len(days) < 12:
            continue
        a = [d[days[i]] / d[days[i - 1]] - 1 for i in range(1, len(days))]
        b = [q[days[i]] / q[days[i - 1]] - 1 for i in range(1, len(days))]
        ma, mb = sum(a) / len(a), sum(b) / len(b)
        vb = sum((y - mb) ** 2 for y in b)
        va = sum((x - ma) ** 2 for x in a)
        cov = sum((x - ma) * (y - mb) for x, y in zip(a, b))
        beta, corr = cov / vb, cov / (va * vb) ** 0.5 if va else 0
        last, ql = d[days[-1]], q[days[-1]]
        nd = 4 if last < 5 else 2
        r = {"s": s, "qty": h.get("qty") or 0, "avg": h.get("avg"), "last": round(last, nd), "beta": round(beta, 2), "corr": round(corr, 2),
             "at": [round(last * (1 + beta * (lv / ql - 1)), nd) for lv in levels], "follows": corr >= 0.6,
             "own": h.get("tgt"), "stop": h.get("stop")}
        seen[s] = r
        out.append(r)
    out.sort(key=lambda r: (not r["follows"], -r["corr"]))
    return out


def main():
    bars = sorted(load_closes(sys.argv[1])["QQQ"].items())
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
    try:
        out["seasons"] = json.load(open(os.path.join(HERE, "..", "data", "qqq_seasons.json")))["seasons"]
    except (OSError, ValueError):
        out["seasons"] = []
    out["hills"] = hills(closes, F1["low"][0])
    acc = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else None
    out["qa"] = three_questions(out, acc)
    if acc and len(sys.argv) > 4:
        sc = {**load_closes(sys.argv[1]), **load_closes(sys.argv[4])}
        out["hill2"] = {"levels": [UP_LINE, sell[1]], "rows": hill2_targets(dict(bars), sc, acc, [UP_LINE, sell[1]]),
                        "note": ("Estimated price of each holding when QQQ closes at 657 and at the middle's high so far, from its "
                                 "60-day beta to QQQ. Past hill 2s topped 0–1.3% above hill 1. Your plan: sell when QQQ reaches hill 2 "
                                 "in the sell zone; that rule starts after the 26 Dec review (until then only stops sell). Weak followers "
                                 "(QQQ explains little of their moves) go by their own target and stop.")}
    json.dump(out, open(sys.argv[2], "w"), ensure_ascii=False)
    print(call)


MON = ",Jan,Feb,Mar,Apr,May,Jun,Jul,Aug,Sep,Oct,Nov,Dec".split(",")


def hills(closes, start, th=0.03):
    """The hills of the middle (YY, 15 Dec: "the middle has 2 to 4 mountain shapes"): peaks of 3%+ swings on closes."""
    cs = [x for x in closes if x[0] >= start]
    peaks, dips, tr, ext = [], [], 0, cs[0] if cs else None
    for x in cs[1:]:
        if tr == 0:
            tr, ext = (1, x) if x[1] >= cs[0][1] * (1 + th) else (-1, x) if x[1] <= cs[0][1] * (1 - th) else (0, ext)
        elif tr == 1:
            if x[1] > ext[1]:
                ext = x
            elif x[1] <= ext[1] * (1 - th):
                peaks.append(ext); tr, ext = -1, x
        else:
            if x[1] < ext[1]:
                ext = x
            elif x[1] >= ext[1] * (1 + th):
                dips.append(ext); tr, ext = 1, x
    return {"peaks": peaks, "dips": dips, "climbing": tr == 1, "ext": ext}


def pct(a, b):
    return f"{(a / b - 1) * 100:+.1f}%"


def three_questions(o, acc):
    """YY's three daily questions, one short answer each."""
    last, lo1 = o["last"], o["f2line"]
    trend = {"fall2": f"Second fall: QQQ {last} is under {lo1}.",
             "sell": f"Middle, at its high: QQQ {last} is in the sell zone.",
             "middle": f"Middle, stalling: QQQ {last}, under its 20-day {o['s20']}."}[o["phase"]]
    hl = o.get("hills") or {}
    if o["phase"] != "fall2" and hl.get("peaks"):
        n, top = len(hl["peaks"]), hl["peaks"][-1]
        trend += (f" Climbing hill {n + 1} of the middle (hill {n} topped {top[1]})." if hl["climbing"] else
                  f" In the dip after hill {n} ({top[1]}, {int(top[0][8:])} {MON[int(top[0][5:7])]}), {pct(last, top[1])}; past middles had 2–3 hills, "
                  f"each a bit higher, with dips of 3–4%, and the last hill was the top before fall 2.")
    trend += f" Recovery on above {UP_LINE:g} ({pct(UP_LINE, last)}); fall 2 under {lo1} ({pct(lo1, last)})."
    qa = [{"q": "What trend is the market in?", "a": trend}]
    if not acc:
        return qa
    st = acc.get("strategy") or {}
    hs = list(acc.get("holdings") or []) + list((st.get("other") or {}).get("holdings") or [])
    sells = [f"{h['s']}{' (E*Trade)' if h.get('acct') else ''}" for h in hs if h.get("act") in ("Sell", "Trim")]
    near = []
    for h in hs:
        w, stop, px = h.get("wait"), h.get("stop"), h.get("last")
        if w or not stop or not px or h.get("act") != "Hold":
            continue
        if h.get("acct") and any(x["s"] == h["s"] and not x.get("acct") for x in hs):
            continue
        d = px / stop - 1
        near.append((d, f"{h['s']} {stop:g} ({abs(d) * 100:.1f}% {'under' if d < 0 else 'over'})"))
    near.sort()
    waits = sorted({f"{h['s']} sells after day 5 unless it closes back above {h['stop']:g} (hard stop {h['wait']['hard']:g})" for h in hs if h.get("wait")})
    loss = "Sell tonight: " + ", ".join(sells) + ". " if sells else ""
    loss += "Closest stops: " + ", ".join(x[1] for x in near[:3]) + "." if near else ""
    if waits:
        loss += " " + "; ".join(waits) + "."
    qa.append({"q": "What stops the loss?", "a": loss.strip() or "No stop is near."})
    earn = []
    tg = [(h["tgt"] / h["last"] - 1, h) for h in hs if h.get("act") == "Hold" and h.get("tgt") and h.get("last")]
    tg.sort(key=lambda x: x[0])
    if tg:
        earn.append("Existing: " + ", ".join(f"{h['s']} target {h['tgt']:g} ({pct(h['tgt'], h['last'])}; a close there raises its stop)" for _, h in tg[:3]))
    buys = st.get("buys") or []
    if buys:
        earn.append("New: " + ", ".join(f"{b['s']} {b.get('kind', '').lower()} buy, stop {b.get('stop')}" for b in buys[:3]))
    else:
        rb = [r for r in st.get("rebuy") or [] if r.get("first")]
        nxt = f"first buy-back when QQQ closes above {rb[0]['level']:g} ({pct(rb[0]['level'], last)})" if rb else "none"
        earn.append(f"New: no tested buy tonight ({'Down market' if (st.get('regime') or {}).get('state') == 'down' else 'no cash'}); {nxt}")
    # 16 Dec: an inverse fund bought on QQQ's close under the first fall's low lost in 3 of the 4 cases since 2022 (PSQ, held
    # until QQQ closed back over that low: -6.4%, -1.8%, +0.2%, -2.6%); the break came near the bottom each time.
    earn.append("If QQQ closes under the fall-2 line: no inverse fund (bought on that close it lost $640, $180 and $260 per $10,000 "
                "and made $20, Jun 2022 to Nov 2026, as the break came near the bottom); keep the cash from stops for the buy-back zone")
    qa.append({"q": "What earns money?", "a": ". ".join(earn) + "."})
    return qa


if __name__ == "__main__":
    main()
