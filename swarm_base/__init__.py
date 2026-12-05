"""swarm_base: agent / swarm / legion base system (stdlib only)."""

from swarm_base.charter import (
    COMMANDER, GROUND_STATE_HZ, VORTEX, CIRCLE_OF_FIFTHS,
    SPECTRUM_MIN, SPECTRUM_MAX, PRIMARY_CHANNELS, ROLES,
)
from swarm_base.agents import AgentSpec, Swarm, Legion, build_prompt
from swarm_base.consensus import run_coding_round, refract, vote, reflect
from swarm_base.missions import build_trade_plan, STAND_DOWN

__all__ = [
    "COMMANDER", "GROUND_STATE_HZ", "VORTEX", "CIRCLE_OF_FIFTHS",
    "SPECTRUM_MIN", "SPECTRUM_MAX", "PRIMARY_CHANNELS", "ROLES",
    "AgentSpec", "Swarm", "Legion", "build_prompt",
    "run_coding_round", "refract", "vote", "reflect",
    "build_trade_plan", "STAND_DOWN",
]
