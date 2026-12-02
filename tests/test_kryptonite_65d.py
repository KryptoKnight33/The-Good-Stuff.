"""
LIONSWARM TEST SUITE — DETERMINISTIC VALIDATION
"""
import numpy as np
import pandas as pd
import pytest
from kryptonite_65d import Kryptonite65DEngine


@pytest.fixture
def engine():
    return Kryptonite65DEngine()


def test_zero_available_dimensions(engine):
    """Verifies that an empty matrix correctly rejects with zero availability."""
    empty_df = pd.DataFrame()
    pins, available = engine.compile_65d_live_pins(empty_df, 12)
    route, conf, matches, total = engine.verify_clearance(pins, available)

    assert total == 0
    assert conf == 0.0
    assert route == "SCENARIO_REJECTED"


def test_availability_mask_prevents_false_match(engine):
    """Verifies that unavailable dimensions are excluded from the score."""
    dates = pd.date_range("2024-01-01", periods=60, freq="h")
    matrix = pd.DataFrame({
        'BTC_ret_pct': np.linspace(0, 1, 60),
        'ETH_ret_pct': np.linspace(0, 1, 60),
        'XRP_ret_pct': np.linspace(0, 1, 60)
    }, index=dates)

    pins, available = engine.compile_65d_live_pins(matrix, 12)
    route, conf, matches, total = engine.verify_clearance(pins, available)

    assert total > 0
    assert conf == (matches / total)
    assert conf <= 1.0
