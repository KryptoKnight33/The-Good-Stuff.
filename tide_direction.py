"""
tide_direction.py: does any Tide Engine pattern predict Bitcoin's DIRECTION? (research only)

Reads 1-minute BTC candles and tests six pattern families, plus the first 15-minute
candle of each world session, plus model stand-ins for the two "symbiotic" engines:
    analog  = Patternmatch Partner stand-in (what followed the most similar past moments)
    linear / trees = 99D MRI stand-ins (weigh every measurement at once)
    joint   = the engines' average, to see whether they improve one another

Honesty rules:
  * Whether a pattern is followed or faded is decided on the TRAIN years only
    (before --split). The later years only grade that decision.
  * Signals use closed candles. Entry is one minute AFTER the signal candle closes,
    so last-trade bounce cannot be mistaken for a reversal.
  * Accuracy is compared with what the same mix of up/down calls would score from
    market drift alone, not with 50%.
  * z-scores are clustered by week, because overlapping trades share the same moves.
  * Many patterns are tested, so the pass mark is raised to match (Bonferroni).
  * Nothing here places orders.

    python3 tide_direction.py --data hist.csv.gz upd.csv --out tide_out
Files need time,open,high,low,close,volume columns (Kraken <PAIR>_1.csv or Bitstamp).
"""

import argparse
import json
import math
import os
from concurrent.futures import ProcessPoolExecutor
from statistics import NormalDist

import numpy as np
import pandas as pd

HORIZONS = (1, 4, 24)                       # hours
SESSIONS = {                                # local opening time, daylight saving handled by tz
    "Sydney": ("Australia/Sydney", 10, 0),
    "Tokyo": ("Asia/Tokyo", 9, 0),
    "Dubai": ("Asia/Dubai", 10, 0),
    "London": ("Europe/London", 8, 0),
    "New York": ("America/New_York", 9, 30),
}
FEATURES = ["r1", "r4", "r24", "r168", "ema_gap", "rsi", "relvol", "vol_ratio", "vol24",
            "pos24", "pos168", "body", "hsin", "hcos", "weekend"]


# ───────────── data ─────────────

def load_minutes(paths, start="2016-01-01") -> pd.DataFrame:
    """1-minute candles, one row per minute. Missing minutes become flat, zero-volume candles."""
    parts = []
    for p in paths:
        first = pd.read_csv(p, header=None, nrows=1).iloc[0, 0]
        try:
            float(first)
            header = None
        except ValueError:
            header = 0
        d = pd.read_csv(p, header=header).iloc[:, :6]
        d.columns = ["time", "open", "high", "low", "close", "volume"]
        parts.append(d)
    d = pd.concat(parts).drop_duplicates("time", keep="last").sort_values("time")
    d.index = pd.to_datetime(d.pop("time").astype("int64"), unit="s", utc=True).astype("datetime64[ns, UTC]")
    d = d[d.index >= pd.Timestamp(start, tz="UTC")].astype(float)
    d = d.reindex(pd.date_range(d.index[0], d.index[-1], freq="min"))
    d["volume"] = d["volume"].fillna(0)
    d["close"] = d["close"].ffill()
    for c in ("open", "high", "low"):
        d[c] = d[c].fillna(d["close"])
    return d


def to_hours(m: pd.DataFrame) -> pd.DataFrame:
    """Complete hourly candles, indexed by hour OPEN."""
    h = m.resample("1h").agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"})
    return h[m["close"].resample("1h").size() == 60]


def forward_returns(m: pd.DataFrame, when: pd.DatetimeIndex) -> pd.DataFrame:
    """Return from one minute after `when` to each horizon after that. `when` = signal known."""
    c = m["close"]
    # The candle labelled t closes at t+1min, so label `when` closes one minute after the signal.
    entry = c.reindex(when).to_numpy()
    return pd.DataFrame({k: c.reindex(when + pd.Timedelta(hours=k)).to_numpy() / entry - 1 for k in HORIZONS},
                        index=when)


# ───────────── measurements (closed candles only) ─────────────

def rsi(c: pd.Series, n: int = 14) -> pd.Series:
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return (100 * up / (up + dn).replace(0, np.nan)).fillna(50)


def features(h: pd.DataFrame) -> pd.DataFrame:
    c, f = h["close"], pd.DataFrame(index=h.index)
    for k in (1, 4, 24, 168, 720):
        f[f"r{k}"] = np.log(c / c.shift(k))
    f["ema_gap"] = c.ewm(span=20, adjust=False).mean() / c.ewm(span=50, adjust=False).mean() - 1
    f["rsi"] = rsi(c)
    f["relvol"] = np.log1p(h["volume"] / h["volume"].rolling(168).median().replace(0, np.nan))
    f["vol24"] = f["r1"].rolling(24).std()
    f["vol_ratio"] = f["vol24"] / f["r1"].rolling(168).std()
    for k in (24, 168):
        f[f"hi{k}"] = h["high"].rolling(k).max().shift(1)       # excludes the current candle
        f[f"lo{k}"] = h["low"].rolling(k).min().shift(1)
        f[f"pos{k}"] = (c - f[f"lo{k}"]) / (f[f"hi{k}"] - f[f"lo{k}"]).replace(0, np.nan)
    f["body"] = (c - h["open"]) / (h["high"] - h["low"]).replace(0, np.nan)
    f["body"] = f["body"].fillna(0)
    et = h.index.tz_convert("America/New_York")
    f["et_hour"], f["dow"] = et.hour, et.dayofweek
    f["hsin"], f["hcos"] = np.sin(2 * np.pi * et.hour / 24), np.cos(2 * np.pi * et.hour / 24)
    f["weekend"] = (et.dayofweek >= 5).astype(float)
    return f


def hourly_rules(h: pd.DataFrame, f: pd.DataFrame, train: np.ndarray) -> dict:
    """(family, name) -> +1/-1/0 per hour, written as 'follow'. Train decides follow or fade."""
    s, c = np.sign, h["close"]
    q = lambda col, p: f.loc[train, col].quantile(p)            # thresholds from train only
    zero = pd.Series(0.0, index=f.index)
    R = {}
    for k, label in ((1, "last hour"), (4, "last 4 hours"), (24, "last day"), (168, "last week"), (720, "last month")):
        R["Momentum", f"Direction of {label}"] = s(f[f"r{k}"])
    R["Momentum", "EMA20 vs EMA50"] = s(f["ema_gap"])
    R["Momentum", "RSI above/below 50"] = s(f["rsi"] - 50)
    R["Momentum", "RSI extreme (over 70 / under 30)"] = zero.mask(f["rsi"] > 70, 1).mask(f["rsi"] < 30, -1)
    for k, label in ((24, "24-hour"), (168, "7-day")):
        hi, lo = f[f"hi{k}"], f[f"lo{k}"]
        up, dn = (h["high"] > hi) & (c <= hi), (h["low"] < lo) & (c >= lo)
        R["Liquidity sweep", f"{label} high/low swept, closed back inside"] = zero.mask(up & ~dn, 1).mask(dn & ~up, -1)
        R["Breakout", f"Close beyond {label} high/low"] = zero.mask(c > hi, 1).mask(c < lo, -1)
    squeeze, expand = f["vol_ratio"] <= q("vol_ratio", .2), f["vol_ratio"] >= q("vol_ratio", .8)
    R["Volatility cycle", "Quiet market, last hour's direction"] = s(f["r1"]).where(squeeze, 0)
    R["Volatility cycle", "Quiet market, 24-hour breakout"] = R["Breakout", "Close beyond 24-hour high/low"].where(squeeze, 0)
    R["Volatility cycle", "Expanding market, last 4 hours' direction"] = s(f["r4"]).where(expand, 0)
    busy = f["relvol"] >= q("relvol", .9)
    R["Volume", "Heavy-volume candle direction"] = s(f["r1"]).where(busy, 0)
    big = f["r1"].abs() >= f.loc[train, "r1"].abs().quantile(.9)
    R["Volume", "Big move on ordinary volume"] = s(f["r1"]).where(big & ~busy, 0)
    a, b, d, w = (s(f[x]) for x in ("r1", "r4", "r24", "r168"))
    R["Timeframe alignment", "Hour, 4h, day and week agree"] = a.where((a == b) & (b == d) & (d == w), 0)
    R["Timeframe alignment", "Pullback inside day + week trend"] = w.where((w == d) & (b == -w), 0)
    wk = f["dow"] < 5
    for label, lo_, hi_ in (("Asia evening ET", 19, 24), ("London morning", 3, 8), ("New York morning", 9, 12)):
        inside = wk & (f["et_hour"] >= lo_) & (f["et_hour"] < hi_)
        R["Session + momentum + expansion", label] = b.where(inside & expand, 0)
    return {k: v.fillna(0) for k, v in R.items()}


def session_events(m: pd.DataFrame, minutes: int = 15) -> dict:
    """First 15-minute candle of each weekday session: move, and when it is known."""
    out = {}
    for name, (tz, hh, mm) in SESSIONS.items():
        days = pd.date_range(m.index[0].tz_convert(tz).normalize().tz_localize(None),
                             m.index[-1].tz_convert(tz).normalize().tz_localize(None), freq="D")
        days = days[days.dayofweek < 5]
        t0 = (days + pd.Timedelta(hours=hh, minutes=mm)).tz_localize(tz).tz_convert("UTC")
        done = t0 + pd.Timedelta(minutes=minutes)
        o = m["open"].reindex(t0).to_numpy()
        c = m["close"].reindex(done - pd.Timedelta(minutes=1)).to_numpy()
        ev = pd.DataFrame({"move": c / o - 1, "open": t0}, index=done).dropna()
        out[name] = ev
    return out


# ───────────── grading ─────────────

def grade(sig, ret, weeks) -> dict:
    """Accuracy, drift-matched expectation and week-clustered z for +1/-1 calls."""
    sig, ret, weeks = np.asarray(sig, float), np.asarray(ret, float), np.asarray(weeks)
    known = np.isfinite(ret) & (ret != 0)
    p_up = (ret[known] > 0).mean() if known.any() else np.nan
    on = known & np.isfinite(sig) & (sig != 0)
    n = int(on.sum())
    if n < 50:
        return dict(n=n, acc=np.nan, exp=np.nan, z=0.0, gross=np.nan)
    s, r, w = sig[on], ret[on], weeks[on]
    win = (np.sign(r) == s).astype(float)
    exp = np.where(s > 0, p_up, 1 - p_up)
    by_week = pd.Series(win - exp).groupby(w).sum().to_numpy()
    sd = math.sqrt((by_week ** 2).sum())
    return dict(n=n, acc=float(win.mean()), exp=float(exp.mean()),
                z=float(by_week.sum() / sd) if sd else 0.0, gross=float((s * r).mean()))


def week_id(idx) -> np.ndarray:
    return (idx.as_unit("ns").asi8 // (7 * 86400 * 10 ** 9))


def test_rule(family, name, sig, fwd, split) -> list:
    rows, idx = [], fwd.index
    w = week_id(idx)
    for k in HORIZONS:
        # A train trade must also FINISH before the split.
        tr = np.asarray(idx + pd.Timedelta(hours=k) < split)
        te = np.asarray(idx >= split)
        sg, r = np.asarray(sig, float), fwd[k].to_numpy()
        a = grade(sg[tr], r[tr], w[tr])
        side = 1 if a["z"] >= 0 else -1
        if side < 0:
            a = grade(-sg[tr], r[tr], w[tr])
        b = grade(side * sg[te], r[te], w[te])
        rows.append(dict(family=family, pattern=name, hours=k, use="follow" if side > 0 else "fade",
                         **{f"train_{x}": v for x, v in a.items()}, **{f"test_{x}": v for x, v in b.items()}))
    return rows


def calendar_signal(f, r, train) -> pd.Series:
    """Each hour of the week leans the way it leaned in train, relative to train drift."""
    key = f["dow"] * 24 + f["et_hour"]
    up = pd.Series(np.where(r == 0, np.nan, r > 0), index=f.index, dtype=float)
    lean = up[train].groupby(key[train]).mean() - up[train].mean()
    return np.sign(key.map(lean)).fillna(0)


# ───────────── models ─────────────

def _analog(Xtr, ytr, Xte, k=300):
    from sklearn.neighbors import NearestNeighbors
    nn = NearestNeighbors(n_neighbors=k, algorithm="brute").fit(Xtr)
    return ytr[nn.kneighbors(Xte, return_distance=False)].mean(axis=1)


def model_year(args):
    """Train on everything before `year`, predict `year`. target: 'up' or 'big'."""
    X, y, idx, year, k, target = args
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    start = pd.Timestamp(f"{year}-01-01", tz="UTC")
    ok = np.isfinite(X).all(1) & np.isfinite(y)
    tr = ok & np.asarray(idx + pd.Timedelta(hours=k) < start)
    te = ok & np.asarray(idx.year == year)
    lo, hi = np.quantile(X[tr], [.005, .995], axis=0)
    C = np.clip(X, lo, hi)
    mu, sd = C[tr].mean(0), C[tr].std(0) + 1e-12
    Z = ((C - mu) / sd).astype(np.float32)
    Y = y[tr].astype(int)
    base = Y.mean()
    p = {"linear": LogisticRegression(max_iter=500).fit(Z[tr], Y).predict_proba(Z[te])[:, 1],
         "trees": HistGradientBoostingClassifier(max_iter=120, learning_rate=.04, max_leaf_nodes=12,
                                                 min_samples_leaf=400, l2_regularization=5,
                                                 random_state=0).fit(Z[tr], Y).predict_proba(Z[te])[:, 1],
         "analog": _analog(Z[tr], y[tr], Z[te])}
    out = pd.DataFrame(p, index=idx[te])
    out["joint"] = (out["linear"] + out["trees"]) / 4 + out["analog"] / 2
    out["base"], out["y"], out["hours"], out["target"] = base, y[te], k, target
    return out


def big_move_target(m, h, k) -> np.ndarray:
    """1 if the next k hours' high-low range beats the median such range of the last 30 days."""
    hi = h["high"][::-1].rolling(k).max()[::-1].shift(-1)
    lo = h["low"][::-1].rolling(k).min()[::-1].shift(-1)
    rng = (hi - lo) / h["close"]
    typical = rng.shift(k).rolling(720).median()                # only ranges already finished
    return np.where(rng.notna() & typical.notna(), (rng > typical).astype(float), np.nan)


def run_models(m, h, f, fwd, first_test_year, workers):
    X, idx = f[FEATURES].to_numpy(float), h.index + pd.Timedelta(hours=1)
    jobs = []
    for k in HORIZONS:
        r = fwd[k].to_numpy()
        up = np.where(np.isfinite(r) & (r != 0), (r > 0).astype(float), np.nan)
        big = big_move_target(m, h, k)
        for yr in range(first_test_year, idx[-1].year + 1):
            jobs += [(X, up, idx, yr, k, "up"), (X, big, idx, yr, k, "big")]
    with ProcessPoolExecutor(workers) as ex:
        return pd.concat(ex.map(model_year, jobs))


def grade_models(P, fwd):
    rows = []
    for (target, k), g in P.groupby(["target", "hours"]):
        w = week_id(g.index)
        for name in ("analog", "linear", "trees", "joint", "agree"):
            if name == "agree":                                  # all three engines on the same side
                v = np.sign(g[["analog", "linear", "trees"]].sub(g["base"], axis=0)).sum(axis=1)
                sig, conf = np.where(v.abs() == 3, np.sign(v), 0), None
            else:
                edge = (g[name] - g["base"]).to_numpy()
                sig, conf = np.sign(edge), np.abs(edge)
            r = fwd[k].reindex(g.index).to_numpy() if target == "up" else g["y"].to_numpy() * 2 - 1
            rows.append(dict(target=target, hours=k, model=name, slice="all calls", **grade(sig, r, w)))
            if conf is not None:
                top = conf >= np.quantile(conf, .9)
                rows.append(dict(target=target, hours=k, model=name, slice="most confident 10%",
                                 **grade(np.where(top, sig, 0), r, w)))
    return pd.DataFrame(rows)


# ───────────── activity: when the tide comes in ─────────────

def activity(m, h, split) -> dict:
    et = h.index.tz_convert("America/New_York")
    d = pd.DataFrame({"vol": h["volume"], "rng": (h["high"] - h["low"]) / h["open"] * 100,
                      "usd": h["high"] - h["low"], "dow": et.dayofweek, "hour": et.hour,
                      "week": et.tz_localize(None).to_period("W-SUN").astype(str)}, index=h.index)
    for c in ("vol", "rng"):
        d[c + "_rel"] = d[c] / d.groupby("week")[c].transform("mean")
    test = d.index >= split
    grids = {}
    for era, mask in (("train", ~test), ("test", test)):
        for c in ("vol_rel", "rng_rel", "rng", "usd"):
            grids[f"{era}_{c}"] = d[mask].groupby(["dow", "hour"])[c].mean().unstack().round(3).values.tolist()
    # How often does the activity call itself come true, day by day / week by week?
    t = d[test]
    us = (t["dow"] < 5) & t["hour"].between(9, 11)
    day = t.groupby(t.index.tz_convert("America/New_York").date)
    wk = t[t["dow"] < 5].assign(us=us)
    a = wk.groupby([wk.index.tz_convert("America/New_York").date, "us"])["vol"].mean().unstack().dropna()
    b = t.assign(us=us).groupby(["week", "us"])["vol"].mean().unstack().dropna()
    we = t.assign(we=t["dow"] >= 5).groupby(["week", "we"])["vol"].mean().unstack().dropna()
    # Minute-of-day profile, weekdays only, test era
    mt = m[m.index >= split]
    e = mt.index.tz_convert("America/New_York")
    keep = e.dayofweek < 5
    mv = pd.DataFrame({"tod": (e.hour * 60 + e.minute)[keep], "v": mt["volume"].to_numpy()[keep],
                       "r": ((mt["high"] - mt["low"]) / mt["open"] * 1e4).to_numpy()[keep]})
    pm = mv.groupby("tod").mean()
    pm = pm / pm.mean()
    top = pm.sort_values("r", ascending=False).head(10)
    return {"grids": grids,
            "claims": {"weekday 9am-noon ET busier than rest of that day": [float((a[True] > a[False]).mean()), len(a)],
                       "weekday 9am-noon ET busier than rest of that week": [float((b[True] > b[False]).mean()), len(b)],
                       "weekdays busier than weekend, that week": [float((we[False] > we[True]).mean()), len(we)]},
            "top_minutes": [[f"{int(i) // 60:02d}:{int(i) % 60:02d}", float(x.r), float(x.v)] for i, x in top.iterrows()],
            "minute_range": pm["r"].round(3).tolist(), "days": int(day.ngroups)}


# ───────────── run ─────────────

def pass_mark(tests: int, alpha=.05) -> float:
    return NormalDist().inv_cdf(1 - alpha / (2 * tests))


def judge(T: pd.DataFrame, mark: float, cost: float):
    """Separate 'calls the direction better than drift' from 'earns more than it costs'."""
    passed = T["train_z"] >= mark
    exam_mark = pass_mark(max(1, int(passed.sum())))
    predicts = passed & (T["test_z"] >= exam_mark)
    pays = predicts & (T["test_gross"] > cost) & (T["train_gross"] > cost)
    T = T.assign(verdict=np.select([pays, predicts, passed], ["PREDICTS AND PAYS", "PREDICTS, TOO SMALL TO TRADE", "FAILED EXAM"],
                                   "NO EDGE IN TRAIN"))
    return T, exam_mark


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", nargs="+", required=True)
    ap.add_argument("--split", default="2023-01-01")
    ap.add_argument("--out", default="tide_out")
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    ap.add_argument("--cost", type=float, default=.001, help="round-trip trading cost as a fraction (default 0.10%%)")
    ap.add_argument("--no-models", action="store_true", help="skip the parts that need scikit-learn")
    a = ap.parse_args(argv)
    split = pd.Timestamp(a.split, tz="UTC")
    os.makedirs(a.out, exist_ok=True)

    m = load_minutes(a.data)
    h = to_hours(m)
    f = features(h)
    known = h.index + pd.Timedelta(hours=1)                      # hourly candle is closed
    fwd = forward_returns(m, known)
    train = np.asarray(known + pd.Timedelta(hours=max(HORIZONS)) < split)
    print(f"{len(m):,} minutes, {len(h):,} hours, {m.index[0]:%Y-%m-%d} to {m.index[-1]:%Y-%m-%d}; exam from {a.split}")

    rows = []
    for (fam, name), sig in hourly_rules(h, f, train).items():
        rows += test_rule(fam, name, sig, fwd, split)
    for k in HORIZONS:
        r = pd.Series(fwd[k].to_numpy(), index=f.index)
        rows += [x for x in test_rule("Calendar", "Hour-of-week lean", calendar_signal(f, r, train), fwd, split)
                 if x["hours"] == k]
    events = session_events(m)
    for name, ev in events.items():
        ef = forward_returns(m, ev.index)
        strong = ev["move"].abs() >= ev.loc[ev.index < split, "move"].abs().quantile(2 / 3)
        rows += test_rule("First 15-minute candle", f"{name}, every day", np.sign(ev["move"]), ef, split)
        rows += test_rule("First 15-minute candle", f"{name}, strongest third", np.sign(ev["move"]).where(strong, 0), ef, split)
    # Session hand-offs: direction from one open to the next, held into the next session
    for prev, nxt in (("Tokyo", "London"), ("London", "New York"), ("New York", "Tokyo")):
        t = events[nxt]["open"]
        length = {"London": 7, "New York": 5, "Tokyo": 10}[nxt]
        t = pd.DatetimeIndex(t)
        mv = m["open"].reindex(t).to_numpy() / m["open"].reindex(t - pd.Timedelta(hours=length)).to_numpy() - 1
        rows += test_rule("Session hand-off", f"{prev} direction into {nxt}", np.sign(mv), forward_returns(m, t), split)
    T = pd.DataFrame(rows)
    mark = pass_mark(len(T))
    T, exam_mark = judge(T, mark, a.cost)
    T.to_csv(os.path.join(a.out, "patterns.csv"), index=False)
    print(f"\n{len(T)} tests, pass mark z >= {mark:.2f} in train, then z >= {exam_mark:.2f} in the exam")
    print(T.verdict.value_counts().to_string())
    cols = ["family", "pattern", "hours", "use", "train_acc", "train_z", "test_n", "test_acc", "test_exp", "test_z", "test_gross", "verdict"]
    with pd.option_context("display.width", 250, "display.max_rows", 300, "display.max_colwidth", 50):
        print(T.sort_values("test_z", ascending=False)[cols].round(4).to_string(index=False))

    act = activity(m, h, split)
    print("\nActivity claims:", json.dumps(act["claims"], indent=1))
    print("Most active minutes (ET, weekdays):", act["top_minutes"])
    result = {"tests": len(T), "pass_mark": mark, "exam_mark": exam_mark, "cost": a.cost, "activity": act, "first": str(m.index[0]), "last": str(m.index[-1]), "hours": len(h)}
    if not a.no_models:
        P = run_models(m, h, f, fwd, split.year, a.workers)
        P.to_csv(os.path.join(a.out, "predictions.csv.gz"), index_label="time", float_format="%.5f")
        G = grade_models(P, fwd)
        G.to_csv(os.path.join(a.out, "models.csv"), index=False)
        with pd.option_context("display.width", 200, "display.max_rows", 200):
            print("\nModels, retrained each January, graded on the unseen year")
            print(G.round(4).to_string(index=False))
    with open(os.path.join(a.out, "summary.json"), "w") as fh:
        json.dump(result, fh)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
