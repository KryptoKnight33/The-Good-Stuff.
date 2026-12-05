"""Coder consensus: refract, reflect, vote. Pure functions, no network.

Workflow: refract(task) gives N angles; fill each with any generate(brief)
backend; score the proposals; run_coding_round applies critiques and votes.
"""

from swarm_base.scaling import vortex_cycle


def vote(proposals: list) -> tuple:
    """Highest score wins; ties go to the earliest proposal. Returns (winner, ranking)."""
    if not proposals:
        raise ValueError("no proposals to judge")
    order = {id(p): i for i, p in enumerate(proposals)}
    ranking = sorted(proposals, key=lambda p: (-p["score"], order[id(p)]))
    return ranking[0], ranking


def reflect(proposals: list, critiques: list) -> list:
    """Apply critique deltas: {"author", "criterion", "delta"}."""
    deltas = {}
    for c in critiques:
        deltas[c["author"]] = deltas.get(c["author"], 0.0) + c["delta"]
    return [dict(p, score=p["score"] + deltas.get(p["author"], 0.0), reflected=True) for p in proposals]


def refract(task: str, angles: int = 3) -> list:
    """Split one task into 3, 6 or 9 angles."""
    if angles not in (3, 6, 9):
        raise ValueError("refraction fan-out must be 3, 6, or 9")
    weights = vortex_cycle(angles)
    return [
        {"angle": i + 1, "of": angles, "share": weights[i],
         "brief": f"{task} :: refraction angle {i + 1}/{angles}"}
        for i in range(angles)
    ]


def run_coding_round(task: str, proposals: list, critiques: list = None) -> dict:
    """One round: reflect critiques, vote, report."""
    critiques = critiques or []
    winner, ranking = vote(reflect(proposals, critiques))
    return {
        "task": task,
        "winner": winner,
        "ranking": [(p["author"], p["score"]) for p in ranking],
        "report": f"Round on '{task}': {len(proposals)} proposals, "
                  f"{len(critiques)} critiques, winner {winner['author']} @ {winner['score']}.",
    }
