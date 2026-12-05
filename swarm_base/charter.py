"""Charter constants: the base every swarm in the legion derives from."""

COMMANDER = "Commander"

# Core processing ground state: 528 Hz.
GROUND_STATE_HZ = 528

# 3-6-9 vortex scaling root.
VORTEX = (3, 6, 9)

# Chromatic note names (index = semitone above C).
CHROMATIC = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")

# Circle of Fifths tone progression (+7 semitones per step), C root.
CIRCLE_OF_FIFTHS = ("C", "G", "D", "A", "E", "B", "F#", "C#", "G#", "D#", "A#", "F")

# Bell spectrum, Hz. The primaries get operational focus.
SPECTRUM_MIN = 102
SPECTRUM_MAX = 119
PRIMARY_CHANNELS = (108, 110, 112)

GROUNDING_FREQUENCY = "102-119 Hz (Bell Frequency Blueprint)"
HARMONIC_FREQUENCY = "528 Hz"
OPERATING_PRINCIPLE = "3:6:9"

OVERSEER_ROLE = "overseer"
SUPER_AGENT = "A1"

ROLES = ("coder", "trader", "overseer", "super", "reconciler", "ecommerce", "privacy")
