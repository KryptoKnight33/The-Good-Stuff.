"""
trading_backtest.py — stand-in for the original sibling of a1_master_matrix.py.

The original file was lost, so this provides the one piece the matrix imports:
make_synthetic_ohlcv(). It makes random-walk hourly candles with no built-in
pattern. That is the point: it is a control market where no strategy should
have an edge, so any "edge" found on it is luck or a bug.
"""
import numpy as np
import pandas as pd


def make_synthetic_ohlcv(n_bars: int = 3000, seed: int = 0, start_price: float = 100.0,
                         vol_per_bar: float = 0.006, freq: str = "h") -> pd.DataFrame:
    """Random-walk OHLCV candles (synthetic: for control tests only, never for signals)."""
    rng = np.random.default_rng(seed)
    rets = rng.normal(0.0, vol_per_bar, n_bars)
    close = start_price * np.exp(np.cumsum(rets))
    open_ = np.r_[start_price, close[:-1]]
    wick = np.abs(rng.normal(0, vol_per_bar / 2, (2, n_bars)))
    high = np.maximum(open_, close) * (1 + wick[0])
    low = np.minimum(open_, close) * (1 - wick[1])
    volume = rng.lognormal(3.0, 0.4, n_bars)
    idx = pd.date_range("2020-01-01", periods=n_bars, freq=freq, tz="UTC")
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close,
                         "volume": volume}, index=idx)
