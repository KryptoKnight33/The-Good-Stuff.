"""What the 65D punch card can and cannot do (characterization, not a spec)."""
import numpy as np
import pandas as pd

from kryptonite_65d import Kryptonite65DEngine


def test_alpha_complete_match_is_unreachable():
    e = Kryptonite65DEngine()
    card = e.master_65d_card
    best_diurnal = 0
    for h in range(24):
        s = e.diurnal_13_map[h]
        d = {52: s == 12, 53: s == 0, 54: s >= 6, **{i: s > 4 for i in range(56, 65)}}
        best_diurnal = max(best_diurnal, sum(d[i] == card[i] for i in d))
    # 12 hour-driven dims can match at most 6, so the ceiling is 59/65 ~ 0.908 < 1.0
    assert (65 - 12 + best_diurnal) / 65 < 1.0


def test_random_markets_score_like_coin_flips():
    e = Kryptonite65DEngine()
    rng = np.random.default_rng(0)
    confs = []
    for _ in range(2000):
        df = pd.DataFrame(rng.normal(0, 0.6, (60, 3)), columns=["BTC_ret_pct", "ETH_ret_pct", "XRP_ret_pct"])
        p, a = e.compile_65d_live_pins(df, int(rng.integers(0, 24)))
        confs.append(e.verify_clearance(p, a)[1])
    assert 0.45 < np.mean(confs) < 0.55
