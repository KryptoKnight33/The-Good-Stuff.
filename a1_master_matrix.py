"""
A1 Master Matrix — ported from Pine Script v5 to Python
==========================================================

Port of the uploaded strategy's logic:

- Triple EMA "axis" (fast/medium/slow), lengths scaled by freqWeight
- ATR volatility bands (inner/mid/outer) around the axis
- RSI-gated entries in two modes: "Late Breakout (Trend)" or
  "Catch the Bottom (Oversold)"
- ATR-multiple stop/target exits
- Edge-triggered entries (signal true THIS bar, false LAST bar) — the
  exact fix the uploaded script made for the re-trigger bug

WHAT THE "Hz SPECTRUM" ACTUALLY DOES, MECHANICALLY
spectrum -> freqWeight -> multiplies directly into the three EMA lengths
(lenFast/lenMedium/lenSlow) and nowhere else. It is a moving-average-speed
scalar wearing a frequency label.

THE TEST
Does the "resonant" Hz-derived set (1.02, 1.08, 1.10, 1.12, 1.19) perform any
differently, across many market histories, than an arbitrary control set
spanning the same range (1.03, 1.06, 1.11, 1.14, 1.17)?

Run:
    python3 a1_master_matrix.py                         # 25 synthetic (random) markets
    python3 a1_master_matrix.py --kraken ~/kraken/XBTUSD_60.csv --chunks 10
                                                        # real history, split into 10 pieces
"""
import argparse

import numpy as np
import pandas as pd
from scipy import stats

from trading_backtest import make_synthetic_ohlcv  # reuse the same market generator

# ---------------------------------------------------------------------------
# Exact port of the Pine Script's spectrum -> freqWeight mapping
# ---------------------------------------------------------------------------
OFFICIAL_SPECTRUM = {
    "102 Hz": 1.02,
    "108 Hz (Resonance)": 1.08,
    "110 Hz (Equilibrium)": 1.10,
    "112 Hz (Coherence)": 1.12,
    "119 Hz": 1.19,
}
CONTROL_SPECTRUM = {
    # same spread, same count, no Hz/resonance framing at all
    "ctrl_A": 1.03,
    "ctrl_B": 1.06,
    "ctrl_C": 1.11,
    "ctrl_D": 1.14,
    "ctrl_E": 1.17,
}
MODES = ["Late Breakout (Trend)", "Catch the Bottom (Oversold)"]

# ---------------------------------------------------------------------------
# Signal engine — port of the Pine Script
# ---------------------------------------------------------------------------
def build_a1_matrix_signals(
    df,
    freq_weight,
    mode="Catch the Bottom (Oversold)",
    base_len=21,
    use_consensus=True,
    rsi_length=14,
    rsi_long_threshold=45,
    rsi_oversold_floor=30,
    rsi_short_threshold=55,
    atr_length=14,
    vortex_multiplier=2.0,
):
    d = df.copy()
    len_fast = max(2, round(base_len * freq_weight))
    len_medium = max(2, round(base_len * 1.5 * freq_weight))
    len_slow = max(2, round(base_len * 2.25 * freq_weight))

    d["ma_fast"] = d["close"].ewm(span=len_fast, adjust=False).mean()
    d["ma_medium"] = d["close"].ewm(span=len_medium, adjust=False).mean()
    d["ma_slow"] = d["close"].ewm(span=len_slow, adjust=False).mean()
    d["axis"] = (d["ma_fast"] + d["ma_medium"] + d["ma_slow"]) / 3

    hl = d["high"] - d["low"]
    hc = (d["high"] - d["close"].shift()).abs()
    lc = (d["low"] - d["close"].shift()).abs()
    tr = pd.concat([hl, hc, lc], axis=1).max(axis=1)
    d["atr"] = tr.rolling(atr_length).mean()

    outer_band = d["atr"] * vortex_multiplier
    d["upper"] = d["axis"] + outer_band
    d["lower"] = d["axis"] - outer_band

    delta = d["close"].diff()
    gain = delta.clip(lower=0).rolling(rsi_length).mean()
    loss = (-delta.clip(upper=0)).rolling(rsi_length).mean()
    rs = gain / loss.replace(0, np.nan)
    d["rsi"] = 100 - (100 / (1 + rs))

    bull_trend = (
        (d["ma_fast"] > d["ma_medium"])
        & (d["ma_medium"] > d["ma_slow"])
        & (d["close"] > d["axis"])
        & (d["ma_fast"] > d["ma_fast"].shift())
        & (d["ma_medium"] > d["ma_medium"].shift())
        & (d["ma_slow"] > d["ma_slow"].shift())
    )
    bear_trend = (
        (d["ma_fast"] < d["ma_medium"])
        & (d["ma_medium"] < d["ma_slow"])
        & (d["close"] < d["axis"])
        & (d["ma_fast"] < d["ma_fast"].shift())
        & (d["ma_medium"] < d["ma_medium"].shift())
        & (d["ma_slow"] < d["ma_slow"].shift())
    )

    is_bottomed_out = (d["close"] <= d["lower"]) & (d["rsi"] < rsi_oversold_floor)
    is_topped_out = (d["close"] >= d["upper"]) & (d["rsi"] > (100 - rsi_oversold_floor))

    if mode == "Late Breakout (Trend)":
        bull_signal = (bull_trend & (d["rsi"] > rsi_long_threshold)) if use_consensus else bull_trend
        bear_signal = (bear_trend & (d["rsi"] < rsi_short_threshold)) if use_consensus else bear_trend
    else:
        bull_signal = is_bottomed_out
        bear_signal = is_topped_out

    d["buy"] = bull_signal & ~bull_signal.shift(fill_value=False)
    d["sell"] = bear_signal & ~bear_signal.shift(fill_value=False)
    return d


# ---------------------------------------------------------------------------
# Backtest engine — pyramiding=0, ATR stop/target exits, 0.01% commission
# per side. Position size is 1 unit of the asset.
# ---------------------------------------------------------------------------
def backtest_a1_matrix(
    df,
    freq_weight,
    mode,
    stop_atr=2.0,
    target_atr=4.0,
    starting_capital=100_000,
    commission_pct=0.0001,
    bars_per_year=24 * 365,
):
    d = build_a1_matrix_signals(df, freq_weight, mode=mode).dropna()

    equity = starting_capital
    position = 0
    entry_price = stop_price = target_price = None
    trades = []
    equity_curve = []

    for row in d.itertuples():
        price = row.close
        cur_atr = row.atr

        if position != 0:
            hit_stop = (position == 1 and row.low <= stop_price) or (
                position == -1 and row.high >= stop_price
            )
            hit_target = (position == 1 and row.high >= target_price) or (
                position == -1 and row.low <= target_price
            )
            if hit_stop or hit_target:
                exit_price = stop_price if hit_stop else target_price
                pnl = (exit_price - entry_price) * position
                pnl -= exit_price * commission_pct  # exit commission
                equity += pnl
                trades.append(pnl)
                position = 0

        if position == 0 and cur_atr > 0:
            if row.buy:
                position = 1
                entry_price = price
                stop_price = entry_price - atr_stop_dist(cur_atr, stop_atr)
                target_price = entry_price + atr_stop_dist(cur_atr, target_atr)
                equity -= price * commission_pct
            elif row.sell:
                position = -1
                entry_price = price
                stop_price = entry_price + atr_stop_dist(cur_atr, stop_atr)
                target_price = entry_price - atr_stop_dist(cur_atr, target_atr)
                equity -= price * commission_pct

        unrealized = (price - entry_price) * position if position != 0 else 0
        equity_curve.append(equity + unrealized)

    equity_curve = pd.Series(equity_curve, index=d.index, dtype=float)
    if equity_curve.empty:
        return {"total_return_pct": 0.0, "sharpe": 0.0, "max_drawdown_pct": 0.0,
                "n_trades": 0, "win_rate_pct": 0.0}
    returns = equity_curve.pct_change().dropna()
    total_return = (equity_curve.iloc[-1] / starting_capital) - 1
    sharpe = (returns.mean() / returns.std() * np.sqrt(bars_per_year)) if returns.std() > 0 else 0.0
    running_max = equity_curve.cummax()
    max_dd = ((equity_curve - running_max) / running_max).min()
    win_rate = (np.array(trades) > 0).mean() if trades else 0.0

    return {
        "total_return_pct": total_return * 100,
        "sharpe": sharpe,
        "max_drawdown_pct": max_dd * 100,
        "n_trades": len(trades),
        "win_rate_pct": win_rate * 100,
    }


def atr_stop_dist(cur_atr, mult):
    return cur_atr * mult


# ---------------------------------------------------------------------------
# Ablation: official Hz spectrum vs arbitrary control, both modes
# ---------------------------------------------------------------------------
def run_ablation_on(histories, bars_per_year=24 * 365):
    """histories: list of OHLC frames. Every weight runs on every history."""
    rows = []
    for seed, df in enumerate(histories):
        for mode in MODES:
            for label, weight in {**OFFICIAL_SPECTRUM, **CONTROL_SPECTRUM}.items():
                group = "official_hz" if label in OFFICIAL_SPECTRUM else "control"
                res = backtest_a1_matrix(df, freq_weight=weight, mode=mode, bars_per_year=bars_per_year)
                res.update({"seed": seed, "mode": mode, "label": label,
                            "group": group, "freq_weight": weight})
                rows.append(res)
    return pd.DataFrame(rows)


def run_ablation(n_seeds=25, n_bars=3000):
    return run_ablation_on([make_synthetic_ohlcv(n_bars=n_bars, seed=s) for s in range(n_seeds)])


def split_history(df, chunks):
    """Cut one real history into `chunks` non-overlapping pieces."""
    size = len(df) // chunks
    return [df.iloc[i * size:(i + 1) * size] for i in range(chunks)]


def report(results):
    for mode in results["mode"].unique():
        sub = results[results["mode"] == mode]
        print("=" * 100)
        print(f"MODE: {mode}")
        print("=" * 100)

        summary = sub.groupby(["group", "label"]).agg(
            mean_return_pct=("total_return_pct", "mean"),
            mean_sharpe=("sharpe", "mean"),
            mean_max_dd_pct=("max_drawdown_pct", "mean"),
            mean_trades=("n_trades", "mean"),
            mean_win_rate_pct=("win_rate_pct", "mean"),
        ).round(3)
        print(summary.to_string())

        official_returns = sub[sub["group"] == "official_hz"]["total_return_pct"].values
        control_returns = sub[sub["group"] == "control"]["total_return_pct"].values
        t, p = stats.ttest_ind(official_returns, control_returns, equal_var=False)
        sig = "significant (p<0.05)" if p < 0.05 else "not significant"

        print(f"\nOfficial Hz spectrum vs control scalars: t={t:+.3f} p={p:.3f} -> {sig}")
        print(f"Official mean return: {official_returns.mean():.2f}% "
              f"Control mean return: {control_returns.mean():.2f}%\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="A1 Master Matrix: Hz spectrum vs control scalars")
    ap.add_argument("--kraken", help="a Kraken <PAIR>_<minutes>.csv file to test on real history")
    ap.add_argument("--chunks", type=int, default=10, help="pieces to cut the real history into")
    ap.add_argument("--seeds", type=int, default=25, help="synthetic markets when --kraken is not given")
    args = ap.parse_args()

    if args.kraken:
        from heatmap_engine import load_ohlcvt
        import re
        df = load_ohlcvt(args.kraken)
        m = re.search(r"_(\d+)\.csv$", args.kraken)
        minutes = int(m.group(1)) if m else 60
        bars_per_year = 365 * 24 * 60 / minutes
        print(f"Real history: {args.kraken}, {len(df):,} bars "
              f"({df.index[0]:%Y-%m-%d} to {df.index[-1]:%Y-%m-%d}), {args.chunks} pieces\n")
        results = run_ablation_on(split_history(df, args.chunks), bars_per_year=bars_per_year)
    else:
        print(f"Synthetic control: {args.seeds} random markets (no pattern exists in them)\n")
        results = run_ablation(n_seeds=args.seeds)
    report(results)
    print("""Reading it: the strategy's results come from the EMA/ATR/RSI mechanics. If the
official-vs-control line says 'not significant', the Hz labels add nothing that any
similar set of numbers wouldn't. Look at mean_return_pct and win rate to judge the
strategy itself, and remember each trade is 1 unit of the asset.""")
