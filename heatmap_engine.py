"""
heatmap_engine.py — Lionswarm heat map engine (research / paper only)

Reads Kraken OHLCVT history (the downloadable CSVs: <PAIR>_<minutes>.csv with
columns time, open, high, low, close, volume, trades, no header) and builds a
heat map per timeframe:

    rows    = rate of change bucket   (how hard price moved over the last N bars)
    columns = relative volume bucket  (volume vs its recent median)
    cell    = what happened next in history: how often price was higher after
              `horizon` bars, the average move, and how far it ran for/against.

Honesty rules built in:
  * Bucket edges and cell stats are learned on the first part of history only
    (train), then checked on the later part it never saw (test). A cell's edge
    only counts if it survives out of sample.
  * Features use only data up to and including the current closed bar.
  * Nothing here places orders.

Run on the machine that holds the data:
    python3 heatmap_engine.py --data ~/kraken --pair XBTUSD --tf 60 240 1440
"""

import argparse
import math
import os
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd

FILE_RE = re.compile(r"^([A-Za-z0-9]+)_(\d+)\.csv$")
COLUMNS = ["open", "high", "low", "close", "volume", "trades"]


# ─────────────────────────────────────────────────────────────
# DATA: Kraken OHLCVT files
# ─────────────────────────────────────────────────────────────

def find_files(root: str) -> Dict[Tuple[str, int], str]:
    """Map (PAIR, minutes) -> path for every <PAIR>_<minutes>.csv under root."""
    found = {}
    for dirpath, _, files in os.walk(os.path.expanduser(root)):
        for name in files:
            m = FILE_RE.match(name)
            if m:
                found[(m.group(1).upper(), int(m.group(2)))] = os.path.join(dirpath, name)
    return found


def load_ohlcvt(path: str) -> pd.DataFrame:
    """Load one Kraken CSV (header or not, 6 or 7 columns) into a UTC-indexed frame."""
    first = pd.read_csv(path, header=None, nrows=1)
    has_header = not _is_number(first.iloc[0, 0])
    df = pd.read_csv(path, header=0 if has_header else None)
    ncols = df.shape[1]
    if ncols < 6:
        raise ValueError(f"{path}: expected at least 6 columns, got {ncols}")
    df = df.iloc[:, :7]
    df.columns = ["time"] + COLUMNS[: df.shape[1] - 1]
    df = df.apply(pd.to_numeric, errors="coerce").dropna(subset=["time", "close"])
    df.index = pd.to_datetime(df.pop("time").astype("int64"), unit="s", utc=True)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    return df


def _is_number(x) -> bool:
    try:
        float(x)
        return True
    except (TypeError, ValueError):
        return False


# ─────────────────────────────────────────────────────────────
# FEATURES (past only) and OUTCOMES (future, for learning only)
# ─────────────────────────────────────────────────────────────

def add_features(df: pd.DataFrame, roc_len: int = 12, vol_len: int = 48, horizon: int = 12) -> pd.DataFrame:
    out = df.copy()
    c = out["close"]
    out["roc"] = c.pct_change(roc_len)
    med = out["volume"].rolling(vol_len, min_periods=vol_len).median()
    out["relvol"] = out["volume"] / med.replace(0, np.nan)
    # outcomes over the NEXT `horizon` bars (never used as inputs)
    out["fwd_ret"] = c.shift(-horizon) / c - 1
    fut_high = out["high"][::-1].rolling(horizon, min_periods=horizon).max()[::-1].shift(-1)
    fut_low = out["low"][::-1].rolling(horizon, min_periods=horizon).min()[::-1].shift(-1)
    out["run_up"] = fut_high / c - 1      # best move up before horizon
    out["run_down"] = fut_low / c - 1     # worst move down before horizon (<= 0 usually)
    return out


def _edges(values: pd.Series, bins: int) -> np.ndarray:
    v = values.dropna()
    return np.unique(np.quantile(v, np.linspace(0, 1, bins + 1)[1:-1]))


def _bucket(values, edges) -> np.ndarray:
    arr = np.asarray(values, dtype=float)
    idx = np.searchsorted(edges, arr, side="right")
    return np.where(np.isnan(arr), -1, idx)


# ─────────────────────────────────────────────────────────────
# HEAT MAP
# ─────────────────────────────────────────────────────────────

@dataclass
class HeatMap:
    bins: int = 5
    min_samples: int = 30
    roc_edges: np.ndarray = field(default_factory=lambda: np.array([]))
    vol_edges: np.ndarray = field(default_factory=lambda: np.array([]))
    base_up: float = 0.5
    cells: pd.DataFrame = field(default_factory=pd.DataFrame)

    def fit(self, feats: pd.DataFrame) -> "HeatMap":
        d = feats.dropna(subset=["roc", "relvol", "fwd_ret", "run_up", "run_down"])
        if len(d) < self.min_samples:
            raise ValueError(f"only {len(d)} usable bars; need at least {self.min_samples}")
        self.roc_edges = _edges(d["roc"], self.bins)
        self.vol_edges = _edges(d["relvol"], self.bins)
        d = d.assign(rb=_bucket(d["roc"], self.roc_edges), vb=_bucket(d["relvol"], self.vol_edges),
                     up=(d["fwd_ret"] > 0).astype(float))
        self.base_up = float(d["up"].mean())
        g = d.groupby(["rb", "vb"])
        cells = pd.DataFrame({
            "n": g.size(),
            "p_up": g["up"].mean(),
            "mean_ret": g["fwd_ret"].mean(),
            "run_up_med": g["run_up"].median(),
            "run_down_med": g["run_down"].median(),
            "run_up_q80": g["run_up"].quantile(0.8),       # 80% of shorts never saw a worse move up
            "run_down_q20": g["run_down"].quantile(0.2),   # 80% of longs never saw a worse move down
        })
        p0 = self.base_up
        cells["z"] = (cells["p_up"] - p0) / np.sqrt(p0 * (1 - p0) / cells["n"]).replace(0, np.nan)
        self.cells = cells
        return self

    def cell_for(self, roc: float, relvol: float) -> Optional[dict]:
        if np.isnan(roc) or np.isnan(relvol):
            return None
        key = (int(_bucket([roc], self.roc_edges)[0]), int(_bucket([relvol], self.vol_edges)[0]))
        if key not in self.cells.index:
            return None
        row = self.cells.loc[key].to_dict()
        row.update(roc_bucket=key[0], vol_bucket=key[1])
        return row

    def grid(self, value: str = "p_up") -> pd.DataFrame:
        """Rows = ROC bucket (0 = biggest drop), columns = volume bucket (0 = quietest)."""
        g = self.cells[value].unstack("vb")
        g.index.name, g.columns.name = "roc_bucket", "vol_bucket"
        return g

    def signals(self, feats: pd.DataFrame, min_edge: float = 0.05, min_z: float = 2.0) -> pd.Series:
        """+1 long / -1 short / 0 flat per bar, from cells that were strong in training."""
        rb = _bucket(feats["roc"], self.roc_edges)
        vb = _bucket(feats["relvol"], self.vol_edges)
        strong = self.cells[(self.cells["n"] >= self.min_samples)
                            & ((self.cells["p_up"] - self.base_up).abs() >= min_edge)
                            & (self.cells["z"].abs() >= min_z)]
        lookup = {k: (1 if r.p_up > self.base_up else -1) for k, r in strong.iterrows()}
        return pd.Series([lookup.get((int(a), int(b)), 0) for a, b in zip(rb, vb)], index=feats.index)


# ─────────────────────────────────────────────────────────────
# OUT-OF-SAMPLE CHECK
# ─────────────────────────────────────────────────────────────

def walk_forward(feats: pd.DataFrame, train_frac: float = 0.7, bins: int = 5, min_samples: int = 30,
                 min_edge: float = 0.05, min_z: float = 2.0) -> dict:
    """Learn the heat map on the first train_frac of history, test it on the rest."""
    usable = feats.dropna(subset=["roc", "relvol", "fwd_ret", "run_up", "run_down"])
    cut = int(len(usable) * train_frac)
    train, test = usable.iloc[:cut], usable.iloc[cut:]
    hm = HeatMap(bins=bins, min_samples=min_samples).fit(train)
    sig = hm.signals(test, min_edge=min_edge, min_z=min_z)
    test_up = float((test["fwd_ret"] > 0).mean()) if len(test) else float("nan")
    active = test[sig != 0]
    s = sig[sig != 0]
    if len(active) == 0:
        return {"heatmap": hm, "train_bars": len(train), "test_bars": len(test), "signals": 0,
                "verdict": "NO_SIGNALS", "test_base_up": test_up}
    wins = np.where(s > 0, active["fwd_ret"] > 0, active["fwd_ret"] < 0)
    p_null = np.where(s > 0, test_up, 1 - test_up)   # what a coin with the test period's drift would hit
    expected, var = p_null.sum(), (p_null * (1 - p_null)).sum()
    z = (wins.sum() - expected) / math.sqrt(var) if var > 0 else 0.0
    signed = (s * active["fwd_ret"]).mean()
    return {
        "heatmap": hm,
        "train_bars": len(train),
        "test_bars": len(test),
        "signals": int(len(active)),
        "hit_rate": float(wins.mean()),
        "expected_hit_rate": float(p_null.mean()),
        "z": float(z),
        "mean_signed_return": float(signed),
        "test_base_up": test_up,
        # Overlapping bars share future moves, so z overstates certainty; demand more than 2.
        "verdict": "EDGE_HOLDS" if z >= 3.0 and signed > 0 else "NO_EDGE",
    }


# ─────────────────────────────────────────────────────────────
# MULTI-TIMEFRAME READING + TRADE PARAMETERS
# ─────────────────────────────────────────────────────────────

def current_reading(hm: HeatMap, feats: pd.DataFrame) -> Optional[dict]:
    last = feats.dropna(subset=["roc", "relvol"])
    if last.empty:
        return None
    row = last.iloc[-1]
    cell = hm.cell_for(row["roc"], row["relvol"])
    if cell is None:
        return None
    cell.update(time=str(last.index[-1]), close=float(row["close"]), base_up=hm.base_up)
    return cell


def combine(readings: Dict[int, dict], min_samples: int = 30) -> dict:
    """Overlap timeframes: sample-weighted lean away from each timeframe's base rate."""
    used = {tf: r for tf, r in readings.items() if r and r["n"] >= min_samples}
    if not used:
        return {"lean": 0.0, "direction": 0, "agree": 0, "timeframes": 0}
    w = {tf: math.sqrt(r["n"]) for tf, r in used.items()}
    lean = sum(w[tf] * (r["p_up"] - r["base_up"]) for tf, r in used.items()) / sum(w.values())
    direction = 1 if lean > 0 else -1 if lean < 0 else 0
    agree = sum(1 for r in used.values() if np.sign(r["p_up"] - r["base_up"]) == direction)
    return {"lean": lean, "direction": direction, "agree": agree, "timeframes": len(used)}


def trade_parameters(reading: dict, direction: int) -> Optional[dict]:
    """Entry/stop/target from what this cell historically did.

    Stop sits past the adverse move 80% of past cases stayed inside;
    target is the median favourable run. Returns None if the geometry is invalid.
    """
    if direction == 0:
        return None
    entry = reading["close"]
    if direction > 0:
        stop = entry * (1 + min(reading["run_down_q20"], -1e-4))
        target = entry * (1 + max(reading["run_up_med"], 0))
        win = reading["p_up"]
    else:
        stop = entry * (1 + max(reading["run_up_q80"], 1e-4))
        target = entry * (1 + min(reading["run_down_med"], 0))
        win = 1 - reading["p_up"]
    risk, reward = abs(entry - stop), abs(target - entry)
    if risk <= 0 or reward <= 0:
        return None
    return {"direction": "long" if direction > 0 else "short", "entry": entry, "stop": stop,
            "target": target, "reward_to_risk": reward / risk, "historical_win_rate": win}


# ─────────────────────────────────────────────────────────────
# CLI
# ─────────────────────────────────────────────────────────────

def _print_grid(hm: HeatMap):
    g = hm.grid("p_up")
    n = hm.grid("n")
    print("   P(up) by cell — rows: rate of change (0 = biggest drop), cols: volume (0 = quietest)")
    print("        " + "".join(f"vol{c}".ljust(13) for c in g.columns))
    for r in g.index:
        cells = []
        for c in g.columns:
            p, k = g.loc[r, c], n.loc[r, c]
            cells.append("--".ljust(13) if pd.isna(p) else f"{p:.2f} ({int(k)})".ljust(13))
        print(f"  roc{r}  " + "".join(cells))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Lionswarm heat map engine (research / paper)")
    ap.add_argument("--data", required=True, help="folder holding Kraken <PAIR>_<minutes>.csv files")
    ap.add_argument("--pair", default="XBTUSD")
    ap.add_argument("--tf", type=int, nargs="+", default=[60, 240, 1440], help="timeframes in minutes")
    ap.add_argument("--horizon", type=int, default=12, help="bars ahead to measure the outcome")
    ap.add_argument("--roc", type=int, default=12, help="bars for rate of change")
    ap.add_argument("--vol", type=int, default=48, help="bars for the volume median")
    ap.add_argument("--bins", type=int, default=5)
    ap.add_argument("--account", type=float, default=1000.0, help="paper account size")
    ap.add_argument("--risk", type=float, default=10.0, help="paper risk per trade")
    ap.add_argument("--out", default="heatmap_out", help="folder for heat map CSVs")
    args = ap.parse_args(argv)

    files = find_files(args.data)
    pairs = sorted({p for p, _ in files})
    print(f"Found {len(files)} files, pairs: {', '.join(pairs) or 'none'}")
    os.makedirs(args.out, exist_ok=True)

    readings, verdicts = {}, {}
    for tf in args.tf:
        path = files.get((args.pair.upper(), tf))
        if not path:
            print(f"\n[{args.pair} {tf}m] no file, skipped")
            continue
        df = load_ohlcvt(path)
        feats = add_features(df, args.roc, args.vol, args.horizon)
        wf = walk_forward(feats, bins=args.bins)
        hm = wf["heatmap"]
        print(f"\n[{args.pair} {tf}m] {len(df):,} bars, {df.index[0]:%Y-%m-%d} to {df.index[-1]:%Y-%m-%d}")
        _print_grid(hm)
        print(f"   Base rate up after {args.horizon} bars (train): {hm.base_up:.3f}")
        if wf["signals"]:
            print(f"   Out of sample: {wf['signals']:,} signals, hit {wf['hit_rate']:.3f} "
                  f"vs {wf['expected_hit_rate']:.3f} expected, z {wf['z']:.1f}, "
                  f"avg move {wf['mean_signed_return']*100:+.3f}% -> {wf['verdict']}")
        else:
            print("   Out of sample: no strong cells -> NO_SIGNALS")
        hm.cells.to_csv(os.path.join(args.out, f"{args.pair}_{tf}_heatmap.csv"))
        # refit on all history for the live reading
        full = HeatMap(bins=args.bins).fit(feats)
        readings[tf] = current_reading(full, feats)
        verdicts[tf] = wf["verdict"]
        r = readings[tf]
        if r:
            print(f"   Now ({r['time']}): roc{r['roc_bucket']}/vol{r['vol_bucket']}, "
                  f"P(up) {r['p_up']:.3f} vs base {r['base_up']:.3f}, n={int(r['n'])}")

    if not readings:
        return 1
    combo = combine(readings)
    print(f"\nCombined across {combo['timeframes']} timeframes: lean {combo['lean']:+.3f}, "
          f"{combo['agree']}/{combo['timeframes']} agree")
    proven = [tf for tf, v in verdicts.items() if v == "EDGE_HOLDS"]
    if combo["direction"] == 0 or not proven:
        print("Decision: STAND_DOWN (no timeframe showed an out-of-sample edge, or no lean)")
        return 0
    base_tf = min(proven)
    params = trade_parameters(readings[base_tf], combo["direction"])
    if not params:
        print("Decision: STAND_DOWN (stop/target geometry invalid)")
        return 0
    from swarm_base.missions import build_trade_plan
    plan = build_trade_plan(
        alignment=combo["direction"], score=int(round(params["historical_win_rate"] * 100)),
        matched_win_rate=params["historical_win_rate"], entry=params["entry"], stop=params["stop"],
        target=params["target"], account=args.account, base_risk=args.risk)
    print(f"Paper plan ({base_tf}m cell): {plan}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
