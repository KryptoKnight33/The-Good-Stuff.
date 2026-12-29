import numpy as np
import pandas as pd

import tide_direction as td


def minutes(n=60 * 24 * 60, seed=0, start="2022-01-01"):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 5e-4, n)))
    o = np.r_[100, c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) * 1.0001, "low": np.minimum(o, c) * .9999, "close": c,
                         "volume": rng.lognormal(0, 1, n)}, index=pd.date_range(start, periods=n, freq="min", tz="UTC"))


def test_loader_fills_missing_minutes_flat(tmp_path):
    p = tmp_path / "XBTUSD_1.csv"
    p.write_text("1640995200,10,12,9,11,5,3\n1640995380,20,21,19,20,1,1\n")        # Kraken shape, 2 minutes missing
    m = td.load_minutes([p])
    assert len(m) == 4
    assert m.iloc[1][["open", "high", "low", "close"]].tolist() == [11] * 4 and m.iloc[1]["volume"] == 0


def test_features_and_rules_do_not_look_ahead():
    h = td.to_hours(minutes())
    cut = 900
    changed = h.copy()
    changed.iloc[cut:] *= 3
    a, b = td.features(h), td.features(changed)
    pd.testing.assert_frame_equal(a.iloc[:cut], b.iloc[:cut])
    train = np.arange(len(h)) < 800
    ra, rb = td.hourly_rules(h, a, train), td.hourly_rules(changed, b, train)
    for k in ra:
        pd.testing.assert_series_equal(ra[k].iloc[:cut], rb[k].iloc[:cut])


def test_entry_is_one_minute_after_signal():
    m = minutes(600)
    when = m.index[[120]]
    r = td.forward_returns(m, when)
    assert np.isclose(r[1].iloc[0], m["close"].iloc[180] / m["close"].iloc[120] - 1)


def test_big_move_baseline_uses_only_finished_ranges():
    h = td.to_hours(minutes())
    k, t = 4, 1000
    base = td.big_move_target(None, h, k)
    changed = h.copy()
    changed.iloc[t + 1:, :] *= 1 + np.linspace(0, 5, len(h) - t - 1)[:, None]      # explosive future
    after = td.big_move_target(None, changed, k)
    np.testing.assert_array_equal(base[:t - k], after[:t - k])
    assert after[t] == 1


def test_sessions_follow_daylight_saving_and_skip_weekends():
    ev = td.session_events(minutes(60 * 24 * 200))["New York"]
    opens = pd.DatetimeIndex(ev["open"])
    assert set(opens[opens.month == 1].hour) == {14} and set(opens[opens.month == 6].hour) == {13}
    assert opens.tz_convert("America/New_York").dayofweek.max() < 5
    assert (ev.index - opens == pd.Timedelta(minutes=15)).all()


def test_grade_does_not_reward_drift():
    rng = np.random.default_rng(1)
    r = rng.normal(.3, 1, 5000)
    g = td.grade(np.ones(5000), r, np.arange(5000) // 100)
    assert g["acc"] > .6 and np.isclose(g["acc"], g["exp"]) and abs(g["z"]) < 1e-6


def test_planted_pattern_is_found_and_noise_is_not():
    rng = np.random.default_rng(2)
    idx = pd.date_range("2020-01-01", periods=20000, freq="h", tz="UTC")
    split = idx[14000]
    sig = np.sign(rng.normal(size=20000))
    planted = pd.DataFrame({k: rng.normal(0, .01, 20000) - .003 * sig for k in td.HORIZONS}, index=idx)
    noise = pd.DataFrame({k: rng.normal(0, .01, 20000) for k in td.HORIZONS}, index=idx)
    T = pd.DataFrame(td.test_rule("a", "planted", sig, planted, split) + td.test_rule("a", "noise", sig, noise, split))
    T, _ = td.judge(T, td.pass_mark(len(T)), cost=.001)
    p = T[T.pattern == "planted"]
    assert (p.use == "fade").all() and (p.verdict == "PREDICTS AND PAYS").all()
    assert (T[T.pattern == "noise"].verdict == "NO EDGE IN TRAIN").all()
    T2, _ = td.judge(T, td.pass_mark(len(T)), cost=.01)
    assert (T2[T2.pattern == "planted"].verdict == "PREDICTS, TOO SMALL TO TRADE").all()
