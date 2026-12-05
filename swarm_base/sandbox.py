"""Run candidate code against a unittest suite in a separate Python process.

Each run gets a fresh temp directory and a time limit. This isolates crashes
and hangs; it is NOT a security sandbox. Only run code from models you trust,
on a machine with nothing sensitive on it.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

_RUNNER = r'''
import json, sys, unittest
sys.path.insert(0, ".")
suite = unittest.defaultTestLoader.loadTestsFromName("test_solution")
result = unittest.TestResult()
suite.run(result)
problems = [f"{t.id()}: {tb.strip().splitlines()[-1]}" for t, tb in result.failures + result.errors]
print("@@RESULT@@" + json.dumps({"run": result.testsRun, "failed": len(problems), "problems": problems}))
'''


def run_tests(code: str, tests: str, timeout: float = 20.0) -> dict:
    """Write code as solution.py and tests as test_solution.py, run them.

    Returns {"run", "passed", "failed", "score" (0-10), "feedback"}.
    """
    with tempfile.TemporaryDirectory() as tmp:
        d = Path(tmp)
        (d / "solution.py").write_text(code)
        (d / "test_solution.py").write_text(tests)
        (d / "_runner.py").write_text(_RUNNER)
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "_runner.py"], cwd=d,
                capture_output=True, text=True, timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return {"run": 0, "passed": 0, "failed": 0, "score": 0.0,
                    "feedback": f"timed out after {timeout}s"}
    marker = [line for line in proc.stdout.splitlines() if line.startswith("@@RESULT@@")]
    if not marker:
        err = (proc.stderr or proc.stdout).strip().splitlines()
        return {"run": 0, "passed": 0, "failed": 0, "score": 0.0,
                "feedback": "could not load tests: " + (err[-1] if err else "no output")}
    r = json.loads(marker[-1][len("@@RESULT@@"):])
    passed = r["run"] - r["failed"]
    score = round(10.0 * passed / r["run"], 3) if r["run"] else 0.0
    return {"run": r["run"], "passed": passed, "failed": r["failed"], "score": score,
            "feedback": "\n".join(r["problems"]) or "all tests passed"}
