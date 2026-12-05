"""Offline tests for lionswarm_pipeline (no network: the fetch is mocked)."""

import io
import json
import os
import tempfile
import unittest
from unittest import mock

import numpy as np
import pandas as pd

import lionswarm_pipeline as lp


def bars(n=150, drift=0.0, seed=1):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2026-12-01 00:00", periods=n, freq="5min", tz="UTC")
    px = 90000 * np.exp(np.cumsum(rng.normal(drift, 0.002, n)))
    return px, rng.uniform(5, 50, n), idx


class TestWaveCore(unittest.TestCase):
    def test_range(self):
        r = lp.compute_acoustic_wave_core_ratio(np.array([0.0, 50.0, 100.0]))
        np.testing.assert_allclose(r, [528 / 102, 528 / 110.5, 528 / 119])

    def test_monotone_decreasing_in_rsi(self):
        r = lp.compute_acoustic_wave_core_ratio(np.linspace(0, 100, 101))
        self.assertTrue(np.all(np.diff(r) < 0))


class TestTemporalMask(unittest.TestCase):
    def test_hours_7_to_21_utc(self):
        idx = pd.date_range("2026-12-01", periods=24, freq="h", tz="UTC")
        mask = lp.generate_temporal_mask(idx)
        self.assertIsInstance(mask, np.ndarray)
        self.assertEqual([h for h in range(24) if mask[h]], list(range(7, 21)))


class TestIndicators(unittest.TestCase):
    def test_rsi_bounds_and_direction(self):
        up = np.linspace(100, 200, 100)
        _, _, rsi_up, _, _ = lp.compute_engine_beta(up, np.ones(100))
        _, _, rsi_dn, _, _ = lp.compute_engine_beta(up[::-1].copy(), np.ones(100))
        self.assertTrue(np.all((rsi_up >= 0) & (rsi_up <= 100)))
        self.assertGreater(rsi_up[-1], 95)
        self.assertLess(rsi_dn[-1], 5)


class TestMatrix(unittest.TestCase):
    def test_shapes_and_mask(self):
        px, vol, idx = bars()
        out, wave = lp.super_agent_a1_execution_matrix(px, vol, idx)
        self.assertEqual(out.shape, px.shape)
        self.assertEqual(wave.shape, px.shape)
        self.assertTrue(np.all(out[~lp.generate_temporal_mask(idx)] == 0.0))
        self.assertTrue(np.all(np.isfinite(out)))

    def test_current_behavior_sign_is_just_ema_cross(self):
        # Characterization: alpha stays positive (~3-4% of price), so the output's
        # sign always equals the EMA50-vs-EMA200 trend modifier.
        for drift in (0.0008, -0.0008, 0.0):
            px, vol, idx = bars(drift=drift)
            out, _ = lp.super_agent_a1_execution_matrix(px, vol, idx)
            ema50, ema200, *_ = lp.compute_engine_beta(px, vol)
            live = out != 0
            self.assertTrue(np.all(lp.compute_engine_alpha(px) > 0))
            self.assertTrue(np.all(np.sign(out[live]) == np.where(ema50 > ema200, 1, -1)[live]))


class TestFetch(unittest.TestCase):
    def test_parses_klines(self):
        payload = json.dumps([[1764547200000, "1", "2", "0.5", "1.5", "10", 0, "0", 0, "0", "0", "0"]]).encode()
        resp = mock.MagicMock(status=200)
        resp.read.return_value = payload
        resp.__enter__.return_value = resp
        with mock.patch("urllib.request.urlopen", return_value=resp):
            df = lp.PublicDataIngestionEngine().fetch_live_bars(limit=1)
        self.assertEqual(list(df.columns), ["open", "high", "low", "close", "volume"])
        self.assertEqual(df["close"].iloc[0], 1.5)

    def test_network_error_returns_empty(self):
        with mock.patch("urllib.request.urlopen", side_effect=OSError("451")):
            self.assertTrue(lp.PublicDataIngestionEngine().fetch_live_bars().empty)


class TestExport(unittest.TestCase):
    def test_writes_csv(self):
        with tempfile.TemporaryDirectory() as d:
            path = lp.automate_desktop_dump(pd.DataFrame({"close": [1.0, 2.0]}), base_path=d)
            self.assertTrue(os.path.isfile(path))
            self.assertEqual(len(pd.read_csv(path)), 2)

    def test_android_path(self):
        with mock.patch.object(lp.sys, "getandroidapilevel", create=True, new=lambda: 34):
            self.assertIn("/storage/emulated/0/Documents/Kryptonite", lp.export_dir())


if __name__ == "__main__":
    unittest.main()
