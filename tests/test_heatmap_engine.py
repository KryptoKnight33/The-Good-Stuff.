import numpy as np
import pandas as pd
import pytest

import heatmap_engine as he


def kraken_frame(n=6000, seed=0, planted=False, start=1_600_000_000, step=3600):
    """Synthetic bars in Kraken OHLCVT shape. planted=True: volume spikes are followed by a rise."""
    rng = np.random.default_rng(seed)
    rets = rng.normal(0, 0.004, n)
    vol = rng.lognormal(3, 0.3, n)
    if planted:
        spikes = np.flatnonzero(rng.random(n) < 0.04)
        vol[spikes] *= 6
        for s in spikes:
            rets[s + 1:s + 13] += 0.0015
    close = 100 * np.exp(np.cumsum(rets))
    open_ = np.r_[100, close[:-1]]
    high = np.maximum(open_, close) * (1 + rng.uniform(0, 0.002, n))
    low = np.minimum(open_, close) * (1 - rng.uniform(0, 0.002, n))
    return pd.DataFrame({"time": start + step * np.arange(n), "open": open_, "high": high,
                         "low": low, "close": close, "volume": vol, "trades": rng.integers(1, 99, n)})


def write(df, path, header=False):
    df.to_csv(path, index=False, header=header)
    return str(path)


def test_find_and_load_kraken_files(tmp_path):
    (tmp_path / "XBTUSD").mkdir()
    write(kraken_frame(100), tmp_path / "XBTUSD" / "XBTUSD_60.csv")
    write(kraken_frame(100), tmp_path / "XRPUSD_1440.csv", header=True)
    (tmp_path / "notes.txt").write_text("x")
    files = he.find_files(str(tmp_path))
    assert set(files) == {("XBTUSD", 60), ("XRPUSD", 1440)}
    a = he.load_ohlcvt(files[("XBTUSD", 60)])
    b = he.load_ohlcvt(files[("XRPUSD", 1440)])
    for df in (a, b):
        assert list(df.columns) == he.COLUMNS and len(df) == 100
        assert str(df.index.tz) == "UTC" and df.index.is_monotonic_increasing


def test_six_column_files_load(tmp_path):
    df = kraken_frame(50).drop(columns="trades")
    out = he.load_ohlcvt(write(df, tmp_path / "ETHUSDT_5.csv"))
    assert list(out.columns) == he.COLUMNS[:5]


def test_features_do_not_look_ahead():
    raw = kraken_frame(500).set_index("time")
    f1 = he.add_features(raw)
    changed = raw.copy()
    changed.iloc[300:, :] *= 3          # rewrite the future
    f2 = he.add_features(changed)
    pd.testing.assert_frame_equal(f1.iloc[:300][["roc", "relvol"]], f2.iloc[:300][["roc", "relvol"]])


def test_finds_planted_pattern_out_of_sample():
    feats = he.add_features(kraken_frame(8000, seed=1, planted=True).set_index("time"))
    wf = he.walk_forward(feats)
    assert wf["verdict"] == "EDGE_HOLDS", wf
    grid = wf["heatmap"].grid("p_up")
    assert grid.iloc[:, -1].mean() > grid.iloc[:, 0].mean()   # loudest volume column leans up


@pytest.mark.parametrize("seed", [2, 3, 4, 5, 6])
def test_rejects_pure_noise(seed):
    feats = he.add_features(kraken_frame(8000, seed=seed).set_index("time"))
    assert he.walk_forward(feats)["verdict"] != "EDGE_HOLDS"


def test_combine_and_trade_parameters():
    r = {"n": 400, "p_up": 0.62, "base_up": 0.5, "close": 100.0,
         "run_up_med": 0.03, "run_up_q80": 0.02, "run_down_med": -0.025, "run_down_q20": -0.015}
    c = he.combine({60: r, 240: dict(r, p_up=0.55), 1440: dict(r, p_up=0.45, n=10)})
    assert c["direction"] == 1 and c["timeframes"] == 2 and c["agree"] == 2   # thin cell ignored
    long = he.trade_parameters(r, 1)
    assert long["stop"] == pytest.approx(98.5) and long["target"] == pytest.approx(103.0)
    assert long["reward_to_risk"] == pytest.approx(2.0)
    short = he.trade_parameters(r, -1)
    assert short["stop"] == pytest.approx(102.0) and short["target"] == pytest.approx(97.5)
    assert short["historical_win_rate"] == pytest.approx(0.38)


def test_cli_end_to_end(tmp_path, capsys):
    for tf, step in ((60, 3600), (240, 14400)):
        write(kraken_frame(6000, seed=tf, planted=True, step=step), tmp_path / f"XBTUSD_{tf}.csv")
    out = tmp_path / "out"
    assert he.main(["--data", str(tmp_path), "--tf", "60", "240", "1440", "--out", str(out)]) == 0
    text = capsys.readouterr().out
    assert "XBTUSD 1440m] no file" in text
    assert ("Decision" in text) or ("Paper plan" in text)
    assert (out / "XBTUSD_60_heatmap.csv").exists()
