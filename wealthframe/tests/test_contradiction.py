"""Adversarial suite for the Delta-T vs Echo-S contradiction matrix.

Locks every (direction x retail state x macro) route, the input guards and
the macro score's edge cases. Paper-mode logic only: passing tests prove the
routing does what it says, not that any route makes money.
"""

import math
import unittest

import numpy as np

from wealthframe.contradiction import ContradictionMatrix

M = ContradictionMatrix()
echo = ContradictionMatrix.generate_echo_s_consensus

# 20-bar windows: price above a rising anchor (bull) / below a falling one (bear)
BULL = (np.linspace(100, 110, 20), np.linspace(95, 104, 20))
BEAR = (np.linspace(110, 100, 20), np.linspace(115, 106, 20))

# (rsi, macd_hist) that produce each retail state
RETAIL = {
    "RETAIL_OVERBOUGHT_BULL": (75, 1.0),
    "RETAIL_OVERSOLD_BEAR": (25, -1.0),
    "RETAIL_NEUTRAL_BLIND": (50, 0.0),
    "RETAIL_TRENDING_UP": (62, 1.0),
    "RETAIL_TRENDING_DOWN": (38, -1.0),
}

# direction, retail -> (state, action when macro agrees, action when macro vetoes)
ROUTES = {
    ("UPWARD", "RETAIL_OVERBOUGHT_BULL"): ("DEAD_ZONE", "BLOCK_LATE_CHASE_UPWARD", "BLOCK_LATE_CHASE_UPWARD"),
    ("UPWARD", "RETAIL_OVERSOLD_BEAR"): ("CRITICAL_CONTRADICTION", "EXECUTE_TRAP_LONG", "EXECUTE_TRAP_LONG"),
    ("UPWARD", "RETAIL_NEUTRAL_BLIND"): ("GHOST_SIGNAL", "EXECUTE_STEALTH_UPWARD", "HOLD_MACRO_VETO_UPWARD"),
    ("UPWARD", "RETAIL_TRENDING_UP"): ("RESONANCE", "SCALE_INTO_UPWARD", "HOLD_MACRO_VETO_UPWARD"),
    ("UPWARD", "RETAIL_TRENDING_DOWN"): ("CRITICAL_CONTRADICTION", "EXECUTE_DIVERGENCE_LONG", "EXECUTE_DIVERGENCE_LONG"),
    ("DOWNWARD", "RETAIL_OVERBOUGHT_BULL"): ("CRITICAL_CONTRADICTION", "EXECUTE_TRAP_SHORT", "EXECUTE_TRAP_SHORT"),
    ("DOWNWARD", "RETAIL_OVERSOLD_BEAR"): ("DEAD_ZONE", "BLOCK_LATE_CHASE_DOWNWARD", "BLOCK_LATE_CHASE_DOWNWARD"),
    ("DOWNWARD", "RETAIL_NEUTRAL_BLIND"): ("GHOST_SIGNAL", "EXECUTE_STEALTH_DOWNWARD", "HOLD_MACRO_VETO_DOWNWARD"),
    ("DOWNWARD", "RETAIL_TRENDING_UP"): ("CRITICAL_CONTRADICTION", "EXECUTE_DIVERGENCE_SHORT", "EXECUTE_DIVERGENCE_SHORT"),
    ("DOWNWARD", "RETAIL_TRENDING_DOWN"): ("RESONANCE", "SCALE_INTO_DOWNWARD", "HOLD_MACRO_VETO_DOWNWARD"),
}


def run(direction, retail, macro, signal="ACTION"):
    rsi, hist = RETAIL[retail]
    return M.map_contradiction(signal, direction, rsi, hist, *macro)


class TestEchoS(unittest.TestCase):
    def test_each_state_reachable(self):
        for state, (rsi, hist) in RETAIL.items():
            self.assertEqual(echo(rsi, hist), state)

    def test_nan_inputs_invalid(self):
        self.assertEqual(echo(float("nan"), 1.0), "RETAIL_DATA_INVALID")
        self.assertEqual(echo(50.0, float("nan")), "RETAIL_DATA_INVALID")

    def test_boundaries(self):
        self.assertEqual(echo(70.0, 1.0), "RETAIL_TRENDING_UP")        # needs > 70
        self.assertEqual(echo(70.0001, 1.0), "RETAIL_OVERBOUGHT_BULL")
        self.assertEqual(echo(30.0, -1.0), "RETAIL_TRENDING_DOWN")     # needs < 30
        self.assertEqual(echo(45.0, 5.0), "RETAIL_NEUTRAL_BLIND")      # 45-55 band is neutral regardless of MACD
        self.assertEqual(echo(55.0, -5.0), "RETAIL_NEUTRAL_BLIND")

    def test_macd_eps_dead_band(self):
        self.assertEqual(echo(62, 5e-9), "RETAIL_NEUTRAL_BLIND")
        self.assertEqual(echo(62, 2e-8), "RETAIL_TRENDING_UP")

    def test_extreme_rsi_with_opposing_macd_falls_to_macd(self):
        # RSI says overbought but MACD is negative: classified by MACD
        self.assertEqual(echo(75, -1.0), "RETAIL_TRENDING_DOWN")
        self.assertEqual(echo(25, 1.0), "RETAIL_TRENDING_UP")

    def test_zero_macd_stub_turns_everything_neutral(self):
        # Why the main.py standard_macd_hist=0.0 stub must go: every RSI reads NEUTRAL_BLIND
        for rsi in (5, 25, 38, 50, 62, 75, 95):
            self.assertEqual(echo(rsi, 0.0), "RETAIL_NEUTRAL_BLIND")


class TestMacroBaseline(unittest.TestCase):
    def test_sign(self):
        self.assertGreater(M.audit_macro_baseline(*BULL), 0.9)
        self.assertLess(M.audit_macro_baseline(*BEAR), -0.9)

    def test_bounded(self):
        rng = np.random.default_rng(7)
        for _ in range(200):
            a = rng.normal(100, 30, 20)
            b = rng.normal(100, 30, 20)
            s = M.audit_macro_baseline(a, b)
            self.assertTrue(-1.0 <= s <= 1.0)

    def test_guards_return_zero(self):
        self.assertEqual(M.audit_macro_baseline([1, 2], [1, 2]), 0.0)              # too short
        self.assertEqual(M.audit_macro_baseline([1, 2, 3], [1, 2, 3, 4]), 0.0)     # length mismatch
        self.assertEqual(M.audit_macro_baseline([1, np.nan, 3], [1, 2, 3]), 0.0)   # NaN

    def test_flat_anchor_uses_posture_only(self):
        flat = np.full(20, 100.0)
        above = np.linspace(100, 102, 20)
        self.assertAlmostEqual(M.audit_macro_baseline(above, flat), round(math.tanh(0.02 * 50), 4))

    def test_zero_anchor_no_crash(self):
        s = M.audit_macro_baseline(np.linspace(1, 2, 20), np.zeros(20))
        self.assertTrue(-1.0 <= s <= 1.0)


class TestRoutingTable(unittest.TestCase):
    def test_every_route(self):
        for (direction, retail), (state, agree, veto) in ROUTES.items():
            agree_macro, veto_macro = (BULL, BEAR) if direction == "UPWARD" else (BEAR, BULL)
            with self.subTest(direction=direction, retail=retail, macro="agrees"):
                r = run(direction, retail, agree_macro)
                self.assertEqual((r.state_id, r.synthesis_action), (state, agree))
            with self.subTest(direction=direction, retail=retail, macro="vetoes"):
                r = run(direction, retail, veto_macro)
                self.assertEqual((r.state_id, r.synthesis_action), (state, veto))

    def test_no_action_signal_falls_to_dead_zone(self):
        self.assertEqual(len(ROUTES), 10)  # 2 directions x 5 live retail states: full coverage
        actions = {run(d, r, BULL).synthesis_action for d, r in ROUTES}
        self.assertNotIn("HOLD_AND_OBSERVE", actions)


class TestGuards(unittest.TestCase):
    def test_non_action_signal(self):
        r = run("UPWARD", "RETAIL_TRENDING_UP", BULL, signal="WAIT")
        self.assertEqual((r.state_id, r.synthesis_action), ("DEAD_ZONE", "HOLD_AND_OBSERVE"))

    def test_bad_direction(self):
        r = run("SIDEWAYS", "RETAIL_TRENDING_UP", BULL)
        self.assertEqual(r.synthesis_action, "HOLD_AND_OBSERVE")

    def test_invalid_retail_data(self):
        r = M.map_contradiction("ACTION", "UPWARD", float("nan"), 1.0, *BULL)
        self.assertEqual((r.echo_s_consensus, r.synthesis_action), ("RETAIL_DATA_INVALID", "HOLD_AND_OBSERVE"))

    def test_case_and_whitespace(self):
        r = M.map_contradiction(" action ", " upward ", 62, 1.0, *BULL)
        self.assertEqual(r.synthesis_action, "SCALE_INTO_UPWARD")
        self.assertEqual(r.delta_t_directive, "ACTION_UPWARD")

    def test_threshold_edge(self):
        # Veto only when directional macro is strictly below the gate
        m = ContradictionMatrix(macro_gate_threshold=0.0)
        flat = np.full(20, 100.0)
        r = m.map_contradiction("ACTION", "UPWARD", 62, 1.0, flat, flat)  # score exactly 0
        self.assertEqual(r.synthesis_action, "SCALE_INTO_UPWARD")


class TestOpenDesignQuestions(unittest.TestCase):
    """Current behavior that is risky. Marked expectedFailure until a decision is made."""

    @unittest.expectedFailure
    def test_counter_trend_trades_respect_macro_veto(self):
        # Today a TRAP_LONG fires even with the macro anchor strongly bearish (-0.99)
        r = run("UPWARD", "RETAIL_OVERSOLD_BEAR", BEAR)
        self.assertTrue(r.synthesis_action.startswith("HOLD_MACRO_VETO"))

    @unittest.expectedFailure
    def test_non_neutral_rsi_with_flat_macd_is_not_a_ghost_entry(self):
        # RSI 62 with MACD exactly flat is labeled NEUTRAL_BLIND and fires a stealth entry
        r = M.map_contradiction("ACTION", "UPWARD", 62, 0.0, *BULL)
        self.assertNotEqual(r.synthesis_action, "EXECUTE_STEALTH_UPWARD")


if __name__ == "__main__":
    unittest.main()
