"""Coder swarm loop: refract -> generate -> test -> reflect (repair) -> vote.

`generate(prompt: str) -> str` is any model backend that returns Python
source for solution.py (Claude via backends.claude, Gemini, a local model).
Scores come from running the tests, not from the model grading itself.
"""

import re

from swarm_base.agents import build_prompt
from swarm_base.consensus import refract, reflect, vote
from swarm_base.sandbox import run_tests

ANGLE_STYLES = (
    "the simplest correct solution",
    "a solution that handles every edge case defensively",
    "a solution optimized for speed and memory",
)

_FENCE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.DOTALL)


def extract_code(text: str) -> str:
    """Take the longest fenced code block, or the raw text if there is none."""
    blocks = _FENCE.findall(text)
    return max(blocks, key=len).strip() + "\n" if blocks else text.strip() + "\n"


def _first_prompt(task: str, tests: str, angle: dict) -> str:
    style = ANGLE_STYLES[(angle["angle"] - 1) % len(ANGLE_STYLES)]
    return (
        build_prompt("coder", task)
        + f"\n\nWrite the module solution.py. Aim for {style}."
        + f"\nIt must pass these tests (test_solution.py):\n```python\n{tests}\n```"
        + "\nReply with a single ```python code block containing all of solution.py."
    )


def _repair_prompt(task: str, tests: str, code: str, feedback: str) -> str:
    return (
        build_prompt("coder", task)
        + f"\n\nThis solution.py fails some tests:\n```python\n{code}```"
        + f"\nFailures:\n{feedback}"
        + f"\nTests:\n```python\n{tests}\n```"
        + "\nFix it. Reply with a single ```python code block containing all of solution.py."
    )


def run_swarm_round(task: str, tests: str, generate, angles: int = 3,
                    repair_passes: int = 1, critiques: list = None,
                    timeout: float = 20.0, log=None) -> dict:
    """Full round. Returns the winner, the ranking and every proposal's history."""
    log = log or (lambda msg: None)
    proposals = []
    for a in refract(task, angles):
        author = f"coder-{a['angle']}"
        code = extract_code(generate(_first_prompt(task, tests, a)))
        result = run_tests(code, tests, timeout)
        history = [result["score"]]
        log(f"{author}: {result['passed']}/{result['run']} tests")
        for _ in range(repair_passes):
            if result["score"] >= 10.0:
                break
            fixed = extract_code(generate(_repair_prompt(task, tests, code, result["feedback"])))
            fixed_result = run_tests(fixed, tests, timeout)
            history.append(fixed_result["score"])
            log(f"{author} repair: {fixed_result['passed']}/{fixed_result['run']} tests")
            if fixed_result["score"] >= result["score"]:
                code, result = fixed, fixed_result
        proposals.append({"author": author, "code": code, "score": result["score"],
                          "tests": result, "history": history})
    winner, ranking = vote(reflect(proposals, critiques or []))
    return {
        "task": task,
        "winner": winner,
        "ranking": [(p["author"], p["score"]) for p in ranking],
        "all_pass": winner["tests"]["failed"] == 0 and winner["tests"]["run"] > 0,
        "report": f"{len(proposals)} coders, winner {winner['author']} "
                  f"({winner['tests']['passed']}/{winner['tests']['run']} tests).",
    }
