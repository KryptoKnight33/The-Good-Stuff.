import unittest

from swarm_base.coder_loop import extract_code, run_swarm_round
from swarm_base.sandbox import run_tests

TESTS = '''
import unittest
from solution import add

class T(unittest.TestCase):
    def test_small(self):
        self.assertEqual(add(2, 3), 5)
    def test_negative(self):
        self.assertEqual(add(-2, -3), -5)
'''

GOOD = "def add(a, b):\n    return a + b\n"
HALF = "def add(a, b):\n    return abs(a) + abs(b)\n"
BROKEN = "def add(a, b) return a\n"


class TestSandbox(unittest.TestCase):
    def test_scores(self):
        self.assertEqual(run_tests(GOOD, TESTS)["score"], 10.0)
        self.assertEqual(run_tests(HALF, TESTS)["score"], 5.0)
        self.assertEqual(run_tests(BROKEN, TESTS)["score"], 0.0)

    def test_feedback_names_failure(self):
        self.assertIn("test_negative", run_tests(HALF, TESTS)["feedback"])

    def test_timeout(self):
        r = run_tests("while True:\n    pass\n", TESTS, timeout=2)
        self.assertEqual(r["score"], 0.0)
        self.assertIn("timed out", r["feedback"])


class TestExtract(unittest.TestCase):
    def test_fenced(self):
        self.assertEqual(extract_code("here:\n```python\nx = 1\n```\n"), "x = 1\n")

    def test_bare(self):
        self.assertEqual(extract_code("x = 1"), "x = 1\n")


class FakeCoders:
    """First answers come back broken/half/good by angle; repairs return GOOD."""

    def __init__(self):
        self.calls = 0

    def __call__(self, prompt):
        self.calls += 1
        if "fails some tests" in prompt:
            return f"```python\n{GOOD}```"
        if "simplest" in prompt:
            return f"```python\n{BROKEN}```"
        if "edge case" in prompt:
            return f"```python\n{HALF}```"
        return f"```python\n{GOOD}```"


class TestSwarmRound(unittest.TestCase):
    def test_repair_and_vote(self):
        gen = FakeCoders()
        out = run_swarm_round("add two numbers", TESTS, gen)
        self.assertTrue(out["all_pass"])
        self.assertEqual(out["winner"]["author"], "coder-1")  # repaired to 10, earliest wins tie
        self.assertEqual(out["winner"]["history"], [0.0, 10.0])
        self.assertEqual(gen.calls, 5)  # 3 first drafts + 2 repairs

    def test_no_repair(self):
        out = run_swarm_round("add two numbers", TESTS, FakeCoders(), repair_passes=0)
        self.assertEqual(out["winner"]["author"], "coder-3")
        self.assertEqual(out["ranking"], [("coder-3", 10.0), ("coder-2", 5.0), ("coder-1", 0.0)])


if __name__ == "__main__":
    unittest.main()
