"""Agent, swarm and legion hierarchy.

Chain of report: members -> swarm overseer -> super-agent A1 -> commander.
Text generation is pluggable: any `generate(prompt) -> str` callable.
"""

from dataclasses import dataclass, field

from swarm_base.charter import (
    COMMANDER, GROUND_STATE_HZ, OPERATING_PRINCIPLE,
    GROUNDING_FREQUENCY, HARMONIC_FREQUENCY, SUPER_AGENT, ROLES,
)

ROLE_BRIEFS = {
    "coder": "Write, review, and repair code. Every change ships with a test.",
    "trader": "Analyze positions and liquidity risk. Size by measured edge, never by hope.",
    "overseer": "Verify every subordinate output against the charter before it leaves the swarm.",
    "super": f"Synthesize all swarm digests into one executive brief for {COMMANDER}.",
    "reconciler": "Reconcile financial records across venues: match fills, fees and balances; flag breaks for human review.",
    "ecommerce": "Operate storefront pipelines: listings, orders, fulfillment state and customer messaging.",
    "privacy": "Guard personal data: minimize collection, redact logs and block exfiltration paths.",
}


def build_prompt(role: str, task: str = "") -> str:
    """Charter-grounded system prompt for a role, with the task appended when given."""
    if role not in ROLE_BRIEFS:
        raise ValueError(f"unknown role {role!r}")
    base = (
        f"You are a {role} agent of the swarm. "
        f"Ground state {GROUND_STATE_HZ} Hz. "
        f"Geometry {OPERATING_PRINCIPLE} ({GROUNDING_FREQUENCY} / {HARMONIC_FREQUENCY}). "
        + ROLE_BRIEFS[role]
    )
    return f"{base}\nTask: {task}" if task else base


@dataclass
class AgentSpec:
    name: str
    role: str
    swarm: str

    def __post_init__(self):
        if self.role not in ROLES:
            raise ValueError(f"unknown role {self.role!r}; expected one of {ROLES}")

    @property
    def system_prompt(self) -> str:
        return build_prompt(self.role)


@dataclass
class Swarm:
    name: str
    members: list = field(default_factory=list)
    overseer: AgentSpec = None

    def digest(self, member_outputs: dict) -> dict:
        """Overseer digest of member outputs."""
        if self.overseer is None:
            raise ValueError(f"swarm {self.name} has no overseer")
        return {
            "swarm": self.name,
            "overseer": self.overseer.name,
            "members_reporting": sorted(member_outputs),
            "summary": "; ".join(f"{k}: {v}" for k, v in sorted(member_outputs.items())),
        }


@dataclass
class Legion:
    swarms: list = field(default_factory=list)
    super_agent: AgentSpec = None

    def command_brief(self, digests: dict) -> str:
        """A1 brief for the command center."""
        if self.super_agent is None or self.super_agent.name != SUPER_AGENT:
            raise ValueError("legion requires super-agent A1")
        lines = [
            f"COMMAND CENTER BRIEF for {COMMANDER}",
            f"Compiled by {self.super_agent.name} ({self.super_agent.role})",
        ]
        for swarm in self.swarms:
            d = digests.get(swarm.name, {})
            lines.append(f"- {swarm.name} via {swarm.overseer.name}: {d.get('summary', 'no digest filed')}")
        return "\n".join(lines)
