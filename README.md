# The Good Stuff

## swarm_base — agent / swarm / legion base (Python stdlib only)

- `swarm_base/charter.py` — 528 ground state, 3-6-9 vortex, Circle of Fifths, 102–119 spectrum (primaries 108/110/112), roles, A1
- `swarm_base/scaling.py` — vortex cycles and weights, ring sizes, fifths walk, three-length scaling
- `swarm_base/spectrum.py` — channel to weight map (N Hz -> N/100), with a range check
- `swarm_base/agents.py` — AgentSpec / Swarm / Legion; members -> overseer -> A1 -> command center
- `swarm_base/consensus.py` — refract (3/6/9 fan-out), reflect (critique deltas), vote (deterministic tiebreak)
- `swarm_base/missions.py` — trade-plan builder: alignment and score gates, R:R gate, capped risk, or STAND_DOWN

Run the tests (no installs needed, works in Termux on Android):

    python3 -m unittest discover -s swarm_base/tests -t .
