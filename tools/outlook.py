#!/usr/bin/env python3
"""Six-month QQQ outlook for the Desk's Market tab: what the next six calendar months did in every past year.

    python tools/outlook.py OUT_JSON [--close YYYY-MM-DD PRICE] [--level LABEL PRICE ...]

Reads data/qqq_monthly.json (month-end closes). Each past year since 2011 gives one path: that year's returns for
the same six calendar months, applied to the last month-end close. The outlook is the middle of those paths
(median) and the band where half of them ended (25th-75th percentile). --close adds today's close as the
month-to-date point; --level adds reference lines (e.g. "20-day" 661.9). Market data only, no account data.
"""
import json
import os
import statistics as st
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "data", "qqq_monthly.json")
MON = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def pct(v, q):
    v = sorted(v)
    k = (len(v) - 1) * q
    f = int(k)
    return v[f] + (v[min(f + 1, len(v) - 1)] - v[f]) * (k - f)


def outlook(closes, months=6):
    ym = [c[0] for c in closes]
    px = {c[0]: c[1] for c in closes}
    ret = {ym[i]: px[ym[i]] / px[ym[i - 1]] - 1 for i in range(1, len(ym))}
    last, start = ym[-1], px[ym[-1]]
    y, m = map(int, last.split("-"))
    ahead = []
    for _ in range(months):
        m += 1
        if m > 12:
            y, m = y + 1, 1
        ahead.append((y, m))
    # One path per past year in which all six calendar months exist.
    paths = []
    for y0 in range(2011, ahead[0][0]):
        keys = [f"{y0 + (yy - ahead[0][0])}-{mm:02d}" for yy, mm in ahead]
        if all(k in ret for k in keys):
            p, row = start, []
            for k in keys:
                p *= 1 + ret[k]
                row.append(p)
            paths.append((y0, row))
    out = []
    for i, (yy, mm) in enumerate(ahead):
        vals = [r[i] for _, r in paths]
        mrets = [ret[k] * 100 for k in ret if k.endswith(f"-{mm:02d}") and int(k[:4]) >= 2011]
        out.append({"ym": f"{yy}-{mm:02d}", "label": f"{MON[mm - 1]} {str(yy)[2:]}", "med": round(st.median(vals), 2),
                    "p25": round(pct(vals, 0.25), 2), "p75": round(pct(vals, 0.75), 2), "lo": round(min(vals), 2), "hi": round(max(vals), 2),
                    "m_med": round(st.median(mrets), 1), "m_avg": round(st.mean(mrets), 1), "up": sum(x > 0 for x in mrets), "n": len(mrets)})
    # The most recent years on their own: autumn tops and spring lows (Oct-Apr) showed up in both of the last two.
    recent = paths[-2:]
    for i, mo in enumerate(out):
        mo["recent"] = round(st.mean(r[i] for _, r in recent), 2) if recent else None
    return {"start": {"ym": last, "px": start}, "years": len(paths), "recent_years": [y for y, _ in recent], "months": out}


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        sys.exit(2)
    out_path = a.pop(0)
    o = outlook(json.load(open(SRC))["closes"])
    o["levels"] = []
    while a:
        k = a.pop(0)
        if k == "--close":
            o["now"] = {"d": a.pop(0), "px": float(a.pop(0))}
        elif k == "--level":
            o["levels"].append({"k": a.pop(0), "px": float(a.pop(0))})
    json.dump(o, open(out_path, "w"))
    for m in o["months"]:
        print(m["label"], m["med"], m["p25"], m["p75"], f"month median {m['m_med']}% up {m['up']}/{m['n']}")


if __name__ == "__main__":
    main()
