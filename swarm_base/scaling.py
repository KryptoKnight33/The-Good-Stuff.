"""3-6-9 vortex and Circle of Fifths scaling.

These are scheduling and sizing numbers: swarm ring sizes, vote weights and
moving-average length multipliers. Every function is pure and tested.
"""

from swarm_base.charter import VORTEX, CHROMATIC


def vortex_cycle(n: int) -> list:
    """First n steps of the repeating 3-6-9 progression."""
    if n < 0:
        raise ValueError("n must be >= 0")
    return [VORTEX[i % 3] for i in range(n)]


def vortex_weights(n: int) -> list:
    """Vortex cycle normalized to sum to 1.0."""
    cycle = vortex_cycle(n)
    total = float(sum(cycle))
    return [v / total for v in cycle] if total else []


def swarm_rings(base: int = 1) -> list:
    """Agent headcount per ring: 3, 6, 9 times base."""
    return [base * v for v in VORTEX]


def fifths_indices(root: int = 0, n: int = 12) -> list:
    """Circle-of-Fifths walk: +7 semitones mod 12, n steps from root."""
    return [(root + 7 * i) % 12 for i in range(n)]


def fifths_progression(root: int = 0, n: int = 12) -> list:
    """Tone names along the walk (swarm rotation order)."""
    return [CHROMATIC[i] for i in fifths_indices(root, n)]


def scale_lengths(base_len: int, weight: float) -> tuple:
    """Three lengths from one scalar: base, 1.5x, 2.25x, each times weight, min 2."""
    return (
        max(2, round(base_len * weight)),
        max(2, round(base_len * 1.5 * weight)),
        max(2, round(base_len * 2.25 * weight)),
    )
