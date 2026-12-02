"""
LIONSWARM 65D PUNCH-CARD ENGINE (AVAILABILITY MASK PATCHED)
"""
import numpy as np
import pandas as pd
from typing import Tuple
from legion_config import QA_SCALE


class Kryptonite65DEngine:
    def __init__(self):
        self.qa_scale = QA_SCALE
        self.total_dimensions = 65

        # Symmetrical Diurnal Map (24 hours folded into 13 slots)
        linear_hours = np.arange(24)
        self.diurnal_13_map = 12 - np.abs(12 - linear_hours)

        # Master Punch-Card (Target clearance matrix)
        self.master_65d_card = np.zeros(self.total_dimensions, dtype=bool)
        self.master_65d_card[0:15] = True   # Macro
        self.master_65d_card[26:40] = True  # Venue
        self.master_65d_card[52:60] = True  # Diurnal

    def compile_65d_live_pins(self, matrix_df: pd.DataFrame, current_hour_utc: int) -> Tuple[np.ndarray, np.ndarray]:
        pins = np.zeros(self.total_dimensions, dtype=bool)
        available = np.zeros(self.total_dimensions, dtype=bool)

        if len(matrix_df) < 52:
            return pins, available

        btc = matrix_df['BTC_ret_pct'].to_numpy()
        eth = matrix_df['ETH_ret_pct'].to_numpy()
        xrp = matrix_df['XRP_ret_pct'].to_numpy()

        # Segment 1: Macro Vectors
        pins[0] = bool(btc[-1] > btc[-2]); available[0] = True
        pins[1] = bool(eth[-1] > eth[-2]); available[1] = True
        pins[2] = bool(xrp[-1] > xrp[-2]); available[2] = True
        pins[3] = bool(np.max(btc[-7:]) > np.max(btc[-14:-7])); available[3] = True
        pins[4] = bool(abs(btc[-1] - xrp[-1]) > 0.001); available[4] = True
        pins[5] = bool(np.var(btc[-12:]) > self.qa_scale); available[5] = True
        pins[6] = bool(btc[-1] > np.mean(btc[-52:])); available[6] = True

        pins[7:27] = (btc[-20:] > np.mean(btc[-52:])); available[7:27] = True
        pins[26:52] = (xrp[-26:] > eth[-26:]); available[26:52] = True

        # Segment 2: Diurnal Slots
        active_slot = self.diurnal_13_map[min(max(current_hour_utc, 0), 23)]
        pins[52] = bool(active_slot == 12); available[52] = True
        pins[53] = bool(active_slot == 0); available[53] = True
        pins[54] = bool(active_slot >= 6); available[54] = True
        pins[55] = bool(btc[-1] > np.mean(btc[-12:])); available[55] = True
        pins[56:65] = (active_slot > 4); available[56:65] = True

        return pins, available

    def verify_clearance(self, pins: np.ndarray, available: np.ndarray) -> Tuple[str, float, int, int]:
        matches = int(np.sum((pins == self.master_65d_card) & available))
        total_avail = int(np.sum(available))

        if total_avail == 0:
            return "SCENARIO_REJECTED", 0.0, 0, 0

        confidence = float(matches / total_avail)
        route = "SCENARIO_REJECTED"

        if confidence == 1.0 and total_avail == self.total_dimensions:
            route = "65D_ALPHA_COMPLETE_MATCH"
        elif confidence >= 0.90:
            route = "65D_BETA_HIGH_CONFIDENCE"
        elif pins[52] and confidence >= 0.70:
            route = "65D_SOLAR_APEX_CAPTURE"

        return route, confidence, matches, total_avail
