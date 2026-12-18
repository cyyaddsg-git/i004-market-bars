#!/usr/bin/env python3
"""Confidence score on every stock call, and whether it can be trusted (build plan step 1, spec G1).

    python tools/confidence.py bench BARS_CSV OUT_JSON            # history test: is "70% sure" right 70% of the time?
    python tools/confidence.py today BARS_CSV BENCH_JSON OUT_JSON  # today's call + confidence per stock, 1D / 1W / 1M

BARS_CSV: date,s,open,high,low,close,volume (the rule bench's daily bars; QQQ must be in it).

The call is up/down over h sessions (1D = 1, 1W = 5, 1M = 21). The confidence is a probability from a small
logistic model on lookahead-free features (trend vs the 20/50/200-day averages in ATR units, 5- and 21-day moves,
distance from the 20-day high, ATR %, and the same trend read for QQQ). It is fitted on data to end-2024 only
and judged on 2025 onwards (out of sample), the rule bench's split.

What is reported, per horizon, out of sample:
  - range: close +- k x ATR x sqrt(h), with k set in sample to hold 70% / 80% of the time, and how often it held after
  - base: share of windows that simply went up (the number any call has to beat)
  - all calls: hit rate when every day gets a call
  - by confidence bin: stated confidence vs real hit rate (calibration)
  - the GATE: the lowest confidence level whose calls hit >= 70% on >= 100 cases, and the share of
    stock-days that clear it (coverage). No gate = the engine cannot honestly say "70%" at that horizon.
Calls are never shown with a confidence the bench has not earned: `today` caps each call's stated confidence at
the hit rate its bin achieved out of sample.
No account data is read or written.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict

import numpy as np

HORIZONS = [("1D", 1), ("1W", 5), ("1M", 21)]
SPLIT = "2025-01-01"
BINS = [0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 1.01]
TARGET, MIN_N = 0.70, 100
FEATS = ["ma20", "ma50", "ma200", "r5", "r21", "off_hi20", "atr_pct", "q_ma20", "q_ma50", "q_r21"]


def load(path: str) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = defaultdict(list)
    for r in csv.DictReader(open(path)):
        if r.get("s") in (None, "", "s"):
            continue
        try:
            out[r["s"]].append({"date": r["date"], **{k: float(r[k]) for k in ("open", "high", "low", "close")}})
        except (ValueError, KeyError):
            continue
    for s in out:
        out[s].sort(key=lambda b: b["date"])
    return out


def series(bars: list[dict]) -> dict[str, np.ndarray]:
    c = np.array([b["close"] for b in bars])
    h = np.array([b["high"] for b in bars])
    lo = np.array([b["low"] for b in bars])
    pc = np.r_[c[0], c[:-1]]
    tr = np.maximum(h - lo, np.maximum(abs(h - pc), abs(lo - pc)))
    n = len(c)

    def sma(x, k):
        o = np.full(n, np.nan)
        if n >= k:
            cs = np.cumsum(np.r_[0, x])
            o[k - 1:] = (cs[k:] - cs[:-k]) / k
        return o

    def ret(k):
        o = np.full(n, np.nan)
        o[k:] = c[k:] / c[:-k] - 1
        return o

    atr = sma(tr, 14)
    hi20 = np.array([h[max(0, i - 19):i + 1].max() for i in range(n)])
    a = np.where(atr > 0, atr, np.nan)
    return {
        "c": c, "atr_pct": atr / c * 100,
        "ma20": (c - sma(c, 20)) / a, "ma50": (c - sma(c, 50)) / a, "ma200": (c - sma(c, 200)) / a,
        "r5": ret(5) * 100 / (atr / c * 100), "r21": ret(21) * 100 / (atr / c * 100),
        "off_hi20": (c - hi20) / a,
    }


def table(data: dict[str, list[dict]]) -> list[dict]:
    """One row per stock-day: features at the close, forward outcome per horizon (None past the data's end)."""
    q = data["QQQ"]
    qs = series(q)
    qidx = {b["date"]: i for i, b in enumerate(q)}
    rows = []
    for s, bars in data.items():
        if s in ("QQQ", "QQQX") or len(bars) < 230:
            continue
        x = series(bars)
        for i, b in enumerate(bars):
            j = qidx.get(b["date"])
            if j is None or i < 200:
                continue
            f = {k: float(x[k][i]) for k in ("ma20", "ma50", "ma200", "r5", "r21", "off_hi20", "atr_pct")}
            f.update(q_ma20=float(qs["ma20"][j]), q_ma50=float(qs["ma50"][j]), q_r21=float(qs["r21"][j]))
            if any(np.isnan(v) for v in f.values()):
                continue
            up = {lab: (bool(x["c"][i + h] > x["c"][i]) if i + h < len(bars) else None) for lab, h in HORIZONS}
            mv = {lab: (float(abs(x["c"][i + h] / x["c"][i] - 1) * 100 / (f["atr_pct"] * h ** 0.5))
                        if i + h < len(bars) else None) for lab, h in HORIZONS}
            rows.append({"s": s, "date": b["date"], "f": f, "up": up, "mv": mv, "c": float(x["c"][i])})
    return rows


def matrix(rows: list[dict], mu=None, sd=None):
    X = np.array([[np.clip(r["f"][k], -8, 8) if k != "atr_pct" else np.log(max(r["f"][k], 0.1)) for k in FEATS]
                  for r in rows])
    if mu is None:
        mu, sd = X.mean(0), X.std(0) + 1e-9
    return np.c_[np.ones(len(X)), (X - mu) / sd], mu, sd


def fit(X: np.ndarray, y: np.ndarray, l2: float = 1.0, iters: int = 50) -> np.ndarray:
    """Logistic regression by Newton steps with a small ridge penalty (no intercept penalty)."""
    w = np.zeros(X.shape[1])
    P = np.eye(X.shape[1]) * l2
    P[0, 0] = 0
    for _ in range(iters):
        p = 1 / (1 + np.exp(-X @ w))
        g = X.T @ (p - y) + P @ w
        H = (X * (p * (1 - p))[:, None]).T @ X + P
        step = np.linalg.solve(H, g)
        w -= step
        if abs(step).max() < 1e-8:
            break
    return w


def conf_bin(c: float) -> str:
    for lo, hi in zip(BINS, BINS[1:]):
        if lo <= c < hi:
            return f"{int(lo * 100)}+" if hi > 1 else f"{int(lo * 100)}-{int(hi * 100)}"
    return "50-55"


def bench(bars_csv: str, out_json: str) -> dict:
    rows = table(load(bars_csv))
    res = {"split": SPLIT, "target": TARGET, "min_n": MIN_N, "feats": FEATS, "horizons": {}}
    for lab, h in HORIZONS:
        ins = [r for r in rows if r["date"] < SPLIT and r["up"][lab] is not None]
        # out of sample starts h sessions after the split so no training window overlaps a test outcome
        oos = [r for r in rows if r["date"] >= SPLIT and r["up"][lab] is not None]
        Xi, mu, sd = matrix(ins)
        yi = np.array([r["up"][lab] for r in ins], float)
        w = fit(Xi, yi)
        Xo, _, _ = matrix(oos, mu, sd)
        yo = np.array([r["up"][lab] for r in oos], float)
        p = 1 / (1 + np.exp(-Xo @ w))
        call_up = p >= 0.5
        conf = np.where(call_up, p, 1 - p)
        hit = call_up == (yo == 1)
        bins = []
        for lo, hi in zip(BINS, BINS[1:]):
            m = (conf >= lo) & (conf < hi)
            if m.sum():
                bins.append({"bin": conf_bin(lo), "lo": lo, "n": int(m.sum()), "stated": round(float(conf[m].mean()) * 100, 1),
                             "real": round(float(hit[m].mean()) * 100, 1)})
        gate = None
        for lo in np.arange(0.50, 0.90, 0.01):
            m = conf >= lo
            if m.sum() >= MIN_N and hit[m].mean() >= TARGET:
                gate = {"conf": round(float(lo), 2), "n": int(m.sum()), "hit": round(float(hit[m].mean()) * 100, 1),
                        "coverage": round(float(m.mean()) * 100, 1)}
                break
        top = np.argsort(-conf)[: max(MIN_N, len(conf) // 10)]
        # ranges: close +- k * ATR * sqrt(h); smallest k that held 70% / 80% of the time in sample, then judged out of sample
        mi = np.array([r["mv"][lab] for r in ins])
        mo = np.array([r["mv"][lab] for r in oos])
        rng = {}
        for lvl in (70, 80):
            k = float(np.quantile(mi, lvl / 100))
            rng[str(lvl)] = {"k": round(k, 3), "held": round(float((mo <= k).mean()) * 100, 1)}
        res["horizons"][lab] = {
            "range": rng,
            "h": h, "n_in": len(ins), "n_oos": len(oos),
            "base_up": round(float(yo.mean()) * 100, 1),
            "all_hit": round(float(hit.mean()) * 100, 1),
            "top10_hit": round(float(hit[top].mean()) * 100, 1), "top10_conf_from": round(float(conf[top].min()) * 100, 1),
            "bins": bins, "gate": gate,
            "w": [round(float(v), 5) for v in w], "mu": [float(v) for v in mu], "sd": [float(v) for v in sd],
        }
    res["stocks"] = sorted({r["s"] for r in rows})
    res["first"], res["last"] = min(r["date"] for r in rows), max(r["date"] for r in rows)
    json.dump(res, open(out_json, "w"), indent=1)
    return res


def today(bars_csv: str, bench_json: str, out_json: str) -> dict:
    B = json.load(open(bench_json))
    data = load(bars_csv)
    rows = table(data)
    last = {}
    for r in rows:
        if r["s"] not in last or r["date"] > last[r["s"]]["date"]:
            last[r["s"]] = r
    out = {"asof": max((r["date"] for r in last.values()), default=None), "calls": []}
    for s, r in sorted(last.items()):
        c = {"s": s, "date": r["date"]}
        for lab, h in HORIZONS:
            hz = B["horizons"][lab]
            X, _, _ = matrix([r], np.array(hz["mu"]), np.array(hz["sd"]))
            p = float(1 / (1 + np.exp(-X @ np.array(hz["w"])))[0])
            stated = max(p, 1 - p)
            b = next((x for x in hz["bins"] if x["lo"] <= stated < (x["lo"] + 0.05 if x["lo"] < 0.75 else 1.01)), None)
            earned = min(stated * 100, b["real"]) if b and b["n"] >= 30 else 50.0
            g = hz["gate"]
            rk = hz["range"]["80"]
            half = r["c"] * r["f"]["atr_pct"] / 100 * rk["k"] * h ** 0.5
            c[lab] = {"dir": "up" if p >= 0.5 else "down", "conf": round(max(earned, 50.0), 1),
                      "gated": bool(g and stated >= g["conf"]),
                      "lo": round(r["c"] - half, 4), "hi": round(r["c"] + half, 4), "range_held": rk["held"]}
        out["calls"].append(c)
    json.dump(out, open(out_json, "w"), indent=1)
    return out


def show(res: dict) -> None:
    print(f"stocks {len(res['stocks'])} · {res['first']} → {res['last']} · fit to end-2024, judged 2025 on\n")
    for lab, z in res["horizons"].items():
        g = z["gate"]
        gl = f"gate {int(g['conf']*100)}%: hit {g['hit']}% on {g['n']} ({g['coverage']}% of days)" if g else "no 70% gate"
        print(f"{lab}: n {z['n_oos']} · base up {z['base_up']}% · every day {z['all_hit']}% · "
              f"top tenth {z['top10_hit']}% (conf ≥{z['top10_conf_from']}) · {gl}")
        print("   range " + " · ".join(f"{l}%: ±{v['k']} ATR·√h held {v['held']}%" for l, v in z["range"].items()))
        for b in z["bins"]:
            print(f"   stated {b['bin']:>6}  n {b['n']:>5}  stated {b['stated']:>5}  real {b['real']:>5}")


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "bench":
        show(bench(sys.argv[2], sys.argv[3]))
    elif len(sys.argv) >= 5 and sys.argv[1] == "today":
        print(json.dumps(today(sys.argv[2], sys.argv[3], sys.argv[4]), indent=1)[:3000])
    else:
        sys.exit(__doc__)
