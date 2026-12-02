"""Command line: python3 -m swarm_base.run_coders TASK.txt TESTS.py [--angles 3|6|9] [--out solution.py]

Runs the coder swarm with the Claude backend and saves the winning code.
"""

import argparse
from pathlib import Path

from swarm_base.backends.claude import make_generator
from swarm_base.coder_loop import run_swarm_round


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("task_file")
    ap.add_argument("tests_file")
    ap.add_argument("--angles", type=int, default=3, choices=(3, 6, 9))
    ap.add_argument("--repairs", type=int, default=1)
    ap.add_argument("--out", default="solution.py")
    args = ap.parse_args()
    out = run_swarm_round(
        Path(args.task_file).read_text(), Path(args.tests_file).read_text(),
        make_generator(), angles=args.angles, repair_passes=args.repairs, log=print,
    )
    Path(args.out).write_text(out["winner"]["code"])
    print(out["report"], "->", args.out)
    print("ranking:", out["ranking"])


if __name__ == "__main__":
    main()
