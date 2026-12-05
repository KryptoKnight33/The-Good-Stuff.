import unittest

from swarm_base.scaling import vortex_cycle, vortex_weights, swarm_rings, fifths_progression, scale_lengths
from swarm_base.spectrum import channel_weight, primary_channels, primary_weights, full_spectrum
from swarm_base.consensus import vote, reflect, refract, run_coding_round
from swarm_base.missions import build_trade_plan, STAND_DOWN
from swarm_base.agents import AgentSpec, Swarm, Legion, build_prompt
from swarm_base.charter import COMMANDER


class TestScaling(unittest.TestCase):
    def test_vortex_cycle(self):
        self.assertEqual(vortex_cycle(4), [3, 6, 9, 3])

    def test_vortex_weights_sum(self):
        self.assertAlmostEqual(sum(vortex_weights(6)), 1.0)

    def test_swarm_rings(self):
        self.assertEqual(swarm_rings(2), [6, 12, 18])

    def test_fifths(self):
        prog = fifths_progression()
        self.assertEqual(len(prog), 12)
        self.assertEqual(prog[:3], ["C", "G", "D"])
        self.assertEqual(len(set(prog)), 12)
        from swarm_base.charter import CIRCLE_OF_FIFTHS
        self.assertEqual(tuple(prog), CIRCLE_OF_FIFTHS)

    def test_scale_lengths(self):
        self.assertEqual(scale_lengths(21, 1.10), (23, 35, 52))


class TestSpectrum(unittest.TestCase):
    def test_primaries(self):
        self.assertEqual(primary_channels(), (108, 110, 112))
        self.assertAlmostEqual(primary_weights()[108], 1.08)

    def test_full_spectrum(self):
        self.assertEqual(len(full_spectrum()), 18)

    def test_range_guard(self):
        with self.assertRaises(ValueError):
            channel_weight(120)


class TestConsensus(unittest.TestCase):
    def props(self):
        return [
            {"author": "c1", "code": "a", "score": 7.0},
            {"author": "c2", "code": "b", "score": 9.0},
            {"author": "c3", "code": "c", "score": 9.0},
        ]

    def test_winner_and_tiebreak(self):
        winner, ranking = vote(self.props())
        self.assertEqual(winner["author"], "c2")
        self.assertEqual([p["author"] for p in ranking], ["c2", "c3", "c1"])

    def test_reflect_rescores(self):
        rescored = reflect(self.props(), [{"author": "c1", "criterion": "safety", "delta": 5.0}])
        self.assertEqual(vote(rescored)[0]["author"], "c1")

    def test_refract_fanout(self):
        self.assertEqual(len(refract("build router", 9)), 9)
        with self.assertRaises(ValueError):
            refract("build router", 4)

    def test_round_report(self):
        out = run_coding_round("build router", self.props())
        self.assertEqual(out["winner"]["author"], "c2")
        self.assertIn("3 proposals", out["report"])


class TestMissions(unittest.TestCase):
    def test_stand_down_low_score(self):
        self.assertEqual(build_trade_plan(1, 40, 0.6, 100, 99, 102, 10000, 200)["direction"], STAND_DOWN)

    def test_stand_down_no_alignment(self):
        self.assertEqual(build_trade_plan(0, 90, 0.6, 100, 99, 102, 10000, 200)["direction"], STAND_DOWN)

    def test_full_and_half_size(self):
        full = build_trade_plan(-1, 90, 0.7, 100, 101, 97, 10000, 200)
        half = build_trade_plan(-1, 70, 0.7, 100, 101, 97, 10000, 200)
        self.assertEqual(full["direction"], "short")
        self.assertEqual(full["size_multiplier"], 1.0)
        self.assertEqual(half["size_multiplier"], 0.5)
        self.assertEqual(full["risk_amount"], 200.0)

    def test_account_cap(self):
        self.assertEqual(build_trade_plan(1, 90, 0.7, 100, 99, 103, 1000, 200)["risk_amount"], 20.0)

    def test_rr_gate(self):
        self.assertEqual(build_trade_plan(1, 90, 0.7, 100, 99, 100.5, 10000, 200)["direction"], STAND_DOWN)

    def test_bad_geometry(self):
        self.assertEqual(build_trade_plan(1, 90, 0.7, 100, 101, 103, 10000, 200)["direction"], STAND_DOWN)


class TestHierarchy(unittest.TestCase):
    def test_chain(self):
        ov = AgentSpec("Sigma-O", "overseer", "trading")
        a1 = AgentSpec("A1", "super", "command")
        sw = Swarm("trading", [AgentSpec("Delta-T", "trader", "trading")], ov)
        brief = Legion([sw], a1).command_brief({"trading": sw.digest({"Delta-T": "short bias, score 88"})})
        self.assertIn("Sigma-O", brief)
        self.assertIn("A1", brief)
        self.assertIn(COMMANDER, brief)

    def test_requires_a1(self):
        with self.assertRaises(ValueError):
            Legion([], AgentSpec("B2", "super", "command")).command_brief({})

    def test_prompt_roles(self):
        for role in ("coder", "reconciler", "ecommerce", "privacy"):
            self.assertIn(role, build_prompt(role, "do work"))
        with self.assertRaises(ValueError):
            build_prompt("nope", "x")
        with self.assertRaises(ValueError):
            AgentSpec("x", "nope", "s")


if __name__ == "__main__":
    unittest.main()
