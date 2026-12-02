"""Top-level swarm configuration.

Charter constants (528 ground state, 3-6-9, Circle of Fifths, 102-119 spectrum)
live in swarm_base.charter and are re-exported here so everything reads one place.
"""

from swarm_base.charter import (  # noqa: F401
    GROUND_STATE_HZ, VORTEX, CIRCLE_OF_FIFTHS, SPECTRUM_MIN, SPECTRUM_MAX, PRIMARY_CHANNELS,
)

# PIPELINE FREQUENCY — added 2026-12-02
# 132 Hz — swarm / inter-node data transfer carrier.
# C/G spine, digital root 6, exact 2 Hz heartbeat multiple,
# harmonically locked to the card ladder and the Kingdom Field (528 = 4 x 132).
PIPELINE_HZ = 132.0
KINGDOM_FIELD_HZ = 528.0
HEARTBEAT_HZ = 2.0
CIRCLE_OF_FIFTHS_RATIO = 1.5
VORTEX_MATRIX = [66, 88, 132, 176, 198, 264, 352, 396, 528]


def digital_root(n: int) -> int:
    """Repeated digit sum (132 -> 6, 528 -> 6)."""
    return 0 if n == 0 else 1 + (n - 1) % 9
