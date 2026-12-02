import io
import zipfile

import numpy as np
import pandas as pd
import pytest

import data_engine as de


def _csv(n, start=1_699_999_200, step=60, price=100.0):
    t = start + np.arange(n) * step
    p = price + np.arange(n) * 0.01
    rows = np.column_stack([t, p, p + 1, p - 1, p, np.full(n, 5.0), np.full(n, 3)])
    buf = io.StringIO()
    pd.DataFrame(rows).to_csv(buf, header=False, index=False)
    return buf.getvalue()


@pytest.fixture
def kraken_zip(tmp_path):
    path = tmp_path / "Kraken_OHLCVT.zip"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("WBTCUSD_1.csv", _csv(6000, price=50_000))   # listed first on purpose
        z.writestr("XBTUSD_1.csv", _csv(6000, price=90_000))
        z.writestr("ETHUSD_60.csv", _csv(100, step=3600, price=3_000))
        z.writestr("XRPUSD_15.csv", _csv(400, step=900, price=2.0))
    return str(path)


def test_btc_never_loads_wbtc(kraken_zip):
    df = de.load_smart_ohlcvt(de.search_zip_catalog([kraken_zip]), "BTC", 1)
    assert df.attrs["source"]["ticker"] == "XBTUSD"
    assert df["close"].iloc[0] > 80_000


def test_resample_from_finer_timeframe(kraken_zip):
    df = de.load_smart_ohlcvt(de.search_zip_catalog([kraken_zip]), "XRP", 60)
    assert df.attrs["source"]["tf"] == 15
    assert (df.index.to_series().diff().dropna() == pd.Timedelta("1h")).all()


def test_missing_zips_halt():
    with pytest.raises(FileNotFoundError):
        de.search_zip_catalog(["/nope/a.zip"])


def test_master_matrix(kraken_zip):
    m = de.compile_master_matrix([kraken_zip])
    assert {"BTC_ret_pct", "ETH_rel_vol", "XRP_range_pct"} <= set(m.columns)
    assert [s["ticker"] for s in m.attrs["sources"]] == ["XBTUSD", "ETHUSD", "XRPUSD"]


def test_rel_vol_has_no_lookahead_and_neutral_warmup():
    idx = pd.date_range("2026-01-01", periods=30, freq="h", tz="UTC")
    vol = np.ones(30); vol[25] = 10.0
    df = pd.DataFrame({"open": 1, "high": 1, "low": 1, "close": 1, "volume": vol}, index=idx)
    rv = de.compute_metrics(df, "X")["X_rel_vol"].to_numpy()
    assert (rv[:24] == 1.0).all()
    assert rv[25] == 10.0 and rv[24] == 1.0  # spike only seen on its own bar
