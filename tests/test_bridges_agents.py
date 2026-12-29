import io
import json
import math
import os
import random
import tempfile
import unittest
from contextlib import redirect_stdout
from unittest import mock

import bridges_agents as ba
from sovereign_terminal import TraderAgent

T0 = 1_780_272_000_000                      # 2026-06-01 00:00 UTC, a Monday


def make_market(days=5, seed=1, vol=0.002, warm=52):
    """Made-up candles, for tests only. Every timeframe is built from the same 5m candles."""
    rnd, p, five = random.Random(seed), 100.0, []
    for i in range((warm + days) * 288):
        o = p
        p *= math.exp(rnd.gauss(0, vol))
        five.append((T0 - warm * 86_400_000 + (i + 1) * ba.STEP, o, max(o, p) * 1.0005, min(o, p) * .9995, p, rnd.random() + 1))
    frames = {}
    for f, (size, _) in ba.FRAMES.items():
        n = size // ba.STEP
        frames[f] = [(g[-1][0], g[0][1], max(x[2] for x in g), min(x[3] for x in g), g[-1][4], sum(x[5] for x in g))
                     for g in (five[i:i + n] for i in range(0, len(five), n))]
    return ba.Market(frames)


def candle(t, o, h, l, c):
    return (t, o, h, l, c, 1.0)


class Fixed(ba.Strategy):
    key, title, stop, target = "rsi", "t", 0.02, 0.04
    side, exit_now = "long", None
    def measure(self, mk, t): return {}
    def propose(self, m): return self.side, "test"
    def leave(self, m, side): return self.exit_now


class Base(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = d.name

    def bridges(self, name="r", start=T0):
        return ba.Bridges(ba.Vault(os.path.join(self.dir, name)), start=start)

    def one(self, strategy, candles, b=None):
        """Run a single team over hand-made candles."""
        b = b or self.bridges()
        b.state["day_open"], logs = 6000, []
        team = b.state["teams"]["rsi"]
        for c in candles:
            logs.append(b.work(strategy, team, None, c[0] if c else T0, c, b.vault.killed()))
        return b, team, logs


class TestTruth(Base):
    def test_no_agent_can_see_the_future(self):
        """Decisions up to a moment are identical whether or not later candles exist."""
        mk, end = make_market(vol=.004), T0 + 3 * 86_400_000
        cut = ba.Market({f: [c for c in cs if c[0] <= end] for f, cs in mk.frames.items()})
        a, b = self.bridges("a"), self.bridges("b")
        a.run(mk, end)
        b.run(cut, end)
        self.assertEqual(a.state["seal"], b.state["seal"])
        self.assertGreater(sum(t["trades"] for t in a.state["teams"].values()), 0)

    def test_stopping_and_restarting_changes_nothing(self):
        mk, end = make_market(vol=.004), T0 + 2 * 86_400_000
        a = self.bridges("a")
        a.run(mk, end)
        for t in range(T0 + ba.STEP * 100, end + ba.STEP * 100, ba.STEP * 100):
            self.bridges("b").run(ba.Market(mk.frames), min(t, end))
        self.assertEqual(a.state["seal"], self.bridges("b").state["seal"])

    def test_all_54_agents_work_and_say_so(self):
        b = self.bridges()
        b.run(make_market(1), T0 + ba.STEP)
        self.assertIn("Agents working: 54 of 54", b.board(T0 + ba.STEP))

    def test_board_never_claims_a_dead_run_is_working(self):
        b = self.bridges()
        b.run(make_market(1), T0 + ba.STEP)
        text = b.board(T0 + 3_600_000)
        self.assertIn("STALE", text)
        self.assertIn("Agents working: 0 of 54", text)

    def test_missing_candle_is_reported_not_invented(self):
        mk = make_market(1)
        mk.frames["5m"] = [c for c in mk.frames["5m"] if c[0] != T0 + ba.STEP]
        b = self.bridges()
        b.run(ba.Market(mk.frames), T0 + ba.STEP)
        self.assertIsNone(b.state["price"])
        self.assertIn("no candle from the exchange", b.board(T0 + ba.STEP))

    def test_not_enough_history_means_no_trade(self):
        mk = ba.Market({f: cs[-5:] for f, cs in make_market(1).frames.items()})
        b = self.bridges(start=mk.frames["5m"][-1][0] - ba.STEP)
        b.run(mk, mk.frames["5m"][-1][0])
        self.assertIn("needs", b.board(b.state["last"]))
        self.assertTrue(all(t["position"] is None for t in b.state["teams"].values()))

    def test_network_failure_records_nothing(self):
        out = io.StringIO()
        with mock.patch.object(ba.BinanceUS, "now", side_effect=OSError("offline")), redirect_stdout(out):
            self.assertEqual(ba.main(["--folder", os.path.join(self.dir, "n")]), 1)
        self.assertIn("Nothing was traded", out.getvalue())
        self.assertEqual(os.listdir(os.path.join(self.dir, "n")), [])


class TestSafety(Base):
    def test_size_and_stop(self):
        _, team, _ = self.one(Fixed(), [candle(T0, 100, 101, 99, 100)])
        p = team["position"]
        self.assertAlmostEqual(p["qty"] * (p["entry"] - p["stop"]), 10)       # 1% of $1,000
        _, team, logs = self.one(Fixed(), [candle(T0, 100, 101, 99, 100), candle(T0 + 1, 100, 100, 97, 99)])
        self.assertEqual(logs[1]["closed"]["exit"], 98)
        self.assertAlmostEqual(logs[1]["closed"]["net"], -10 - 5 * 1.98 * .05, places=1)

    def test_never_borrows(self):
        s = Fixed()
        s.stop, s.target = .001, .01
        _, team, _ = self.one(s, [candle(T0, 100, 101, 99, 100)])
        self.assertLessEqual(team["position"]["qty"] * 100, 1000)

    def test_stop_wins_when_both_hit_and_gaps_fill_worse(self):
        _, _, logs = self.one(Fixed(), [candle(T0, 100, 101, 99, 100), candle(T0 + 1, 100, 110, 90, 100)])
        self.assertEqual(logs[1]["closed"]["why"], "stop")
        s = Fixed()
        s.side = "short"
        _, _, logs = self.one(s, [candle(T0, 100, 101, 99, 100), candle(T0 + 1, 150, 151, 149, 150)])
        self.assertEqual(logs[1]["closed"]["exit"], 150)

    def test_target(self):
        _, team, _ = self.one(Fixed(), [candle(T0, 100, 101, 99, 100), candle(T0 + 1, 100, 105, 99, 104)])
        self.assertEqual((team["trades"], team["wins"]), (1, 1))
        self.assertAlmostEqual(team["cash"] + team["position"]["paid"], 1000 + 20 - .25 - .26, places=6)

    def test_kill_switch_blocks_entries_but_not_stops(self):
        b, team, _ = self.one(Fixed(), [candle(T0, 100, 101, 99, 100)])
        with redirect_stdout(io.StringIO()):
            ba.main(["--folder", b.vault.folder, "--stop"])
        _, team, logs = self.one(Fixed(), [candle(T0 + 1, 100, 100, 97, 98)], b)
        self.assertEqual(logs[0]["closed"]["why"], "stop")
        self.assertEqual((logs[0]["do"], logs[0]["why"]), ("veto", "kill switch is on"))
        self.assertIsNone(team["position"])

    def test_overseer_says_no(self):
        for stop, target, why in ((None, None, "no stop loss"), (.02, .02, "reward")):
            s = Fixed()
            s.stop, s.target = stop, target
            _, team, logs = self.one(s, [candle(T0, 100, 101, 99, 100)])
            self.assertIn(why, logs[0]["why"])
            self.assertIsNone(team["position"])

    def test_losing_team_is_benched(self):
        cs = []
        for i in range(12):
            cs += [candle(T0 + i, 100, 101, 99, 100), candle(T0 + i, 100, 100, 97, 100)]
        _, team, logs = self.one(Fixed(), cs)
        self.assertIsNotNone(team["benched"])
        self.assertEqual(logs[-1]["why"], "team is benched")
        self.assertGreater(team["cash"], 880)

    def test_daily_loss_limit(self):
        b = self.bridges()
        mk = make_market(2)
        b.run(mk, T0 + ba.STEP)
        for team in b.state["teams"].values():
            team["cash"] -= 25
        b.run(mk, T0 + 2 * ba.STEP)
        self.assertTrue(b.state["day_stopped"])
        self.assertEqual(b.veto(Fixed(), b.state["teams"]["rsi"], False), "daily loss limit reached")
        b.run(mk, T0 + 86_400_000 + ba.STEP)
        self.assertFalse(b.state["day_stopped"])

    def test_bad_candle_rejected(self):
        for c in (candle(T0, 100, 90, 99, 100), candle(T0, 100, 101, 99, float("nan")), candle(T0, 0, 0, 0, 0)):
            _, team, logs = self.one(Fixed(), [c])
            self.assertEqual(logs[0]["why"], "bad candle")
            self.assertIsNone(team["position"])

    def test_no_order_code_or_keys(self):
        src = open(ba.__file__).read().lower()
        for word in ("api_key", "secret", "create_order", "submit_order", "/order", "hmac"):
            self.assertNotIn(word, src)


class TestRecord(Base):
    def test_tampering_is_found(self):
        b = self.bridges()
        b.run(make_market(1), T0 + 20 * ba.STEP)
        self.assertEqual(b.vault.verify(), (True, 20))
        with open(os.path.join(b.vault.folder, "decisions-2026-06.jsonl")) as fh:
            lines = fh.readlines()
        row = json.loads(lines[4])
        row["price"] = 123.0
        lines[4] = json.dumps(row, sort_keys=True) + "\n"
        b.state["logs"]["decisions-2026-06.jsonl"] = sum(map(len, lines))
        with open(os.path.join(b.vault.folder, "decisions-2026-06.jsonl"), "w") as fh:
            fh.writelines(lines)
        with open(b.vault.state_path, "w") as fh:
            json.dump(b.state, fh)
        self.assertEqual(b.vault.verify(), (False, 5))

    def test_interrupted_save_recovers(self):
        mk = make_market(1)
        b = self.bridges()
        b.run(mk, T0 + 5 * ba.STEP)
        with open(os.path.join(b.vault.folder, "decisions-2026-06.jsonl"), "a") as fh:
            fh.write('{"half": ')
        self.bridges().run(mk, T0 + 9 * ba.STEP)
        self.assertEqual(self.bridges().vault.verify(), (True, 9))

    def test_a_new_month_starts_a_new_file_in_the_same_chain(self):
        b = self.bridges(start=T0 - 5 * ba.STEP)
        b.run(make_market(1), T0 + 5 * ba.STEP)
        self.assertEqual(b.vault.logs(), ["decisions-2026-05.jsonl", "decisions-2026-06.jsonl"])
        self.assertEqual(b.vault.verify(), (True, 10))
        os.remove(os.path.join(b.vault.folder, "decisions-2026-05.jsonl"))
        with self.assertRaises(SystemExit):
            b.vault.verify()


class TestRules(unittest.TestCase):
    def test_rsi_matches_the_terminal(self):
        rnd = random.Random(3)
        for _ in range(50):
            p = [100 + rnd.gauss(0, 1) for _ in range(40)]
            self.assertAlmostEqual(ba.rsi(p), TraderAgent().calculate_rsi(p))

    def test_new_york_clock(self):
        try:
            from zoneinfo import ZoneInfo
            z = ZoneInfo("America/New_York")
        except Exception:
            self.skipTest("no time-zone database")
        for h in range(0, 24 * 365 * 5, 1):
            ms = 1_704_067_200_000 + h * 3_600_000
            self.assertEqual(ba.new_york(ms).replace(tzinfo=None), ba.utc(ms).astimezone(z).replace(tzinfo=None))

    def test_tide_scores_one_call_per_weekday_and_never_trades(self):
        with tempfile.TemporaryDirectory() as d:
            b = ba.Bridges(ba.Vault(d), start=T0)
            b.run(make_market(7), T0 + 7 * 86_400_000)
            self.assertEqual((b.state["teams"]["tide"]["calls"], b.state["teams"]["tide"]["trades"]), (5, 0))


if __name__ == "__main__":
    unittest.main()
