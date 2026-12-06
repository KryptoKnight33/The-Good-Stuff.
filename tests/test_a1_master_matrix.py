import numpy as np
import pandas as pd

import a1_master_matrix as a1
from trading_backtest import make_synthetic_ohlcv


def test_synthetic_market_shape():
    df = make_synthetic_ohlcv(500, seed=1)
    assert list(df.columns) == ["open", "high", "low", "close", "volume"]
    assert (df["high"] >= df[["open", "close"]].max(axis=1)).all()
    assert (df["low"] <= df[["open", "close"]].min(axis=1)).all()
    pd.testing.assert_frame_equal(df, make_synthetic_ohlcv(500, seed=1))   # reproducible


def test_freq_weight_only_changes_ema_lengths():
    df = make_synthetic_ohlcv(800, seed=2)
    a = a1.build_a1_matrix_signals(df, 1.02)
    b = a1.build_a1_matrix_signals(df, 1.19)
    pd.testing.assert_series_equal(a["rsi"], b["rsi"])
    pd.testing.assert_series_equal(a["atr"], b["atr"])
    assert not a["ma_slow"].equals(b["ma_slow"])


def test_entries_are_edge_triggered():
    df = make_synthetic_ohlcv(3000, seed=3)
    for mode in a1.MODES:
        d = a1.build_a1_matrix_signals(df, 1.08, mode=mode)
        assert not (d["buy"] & d["buy"].shift(fill_value=False)).any()
        assert not (d["sell"] & d["sell"].shift(fill_value=False)).any()


def test_backtest_on_trending_market_trend_mode_makes_money():
    n = 2000
    idx = pd.date_range("2021-01-01", periods=n, freq="h", tz="UTC")
    rng = np.random.default_rng(4)
    close = 100 * np.exp(np.cumsum(0.002 + rng.normal(0, 0.003, n)))
    df = pd.DataFrame({"open": close, "high": close * 1.002, "low": close * 0.998,
                       "close": close, "volume": 1.0}, index=idx)
    res = a1.backtest_a1_matrix(df, 1.10, "Late Breakout (Trend)")
    assert res["n_trades"] > 0 and res["total_return_pct"] > 0


def test_ablation_and_real_history_split():
    df = make_synthetic_ohlcv(3000, seed=5)
    pieces = a1.split_history(df, 3)
    assert [len(p) for p in pieces] == [1000, 1000, 1000]
    res = a1.run_ablation_on(pieces)
    assert len(res) == 3 * 2 * 10
    assert set(res["group"]) == {"official_hz", "control"}
