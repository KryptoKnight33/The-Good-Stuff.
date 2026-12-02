"""102-119 spectrum channels as tuning weights.

Channel N maps to weight N/100 (102 -> 1.02 ... 119 -> 1.19). It is a
moving-average speed scalar.
"""

from swarm_base.charter import SPECTRUM_MIN, SPECTRUM_MAX, PRIMARY_CHANNELS


def channel_weight(hz: int) -> float:
    if not (SPECTRUM_MIN <= hz <= SPECTRUM_MAX):
        raise ValueError(f"channel {hz} outside {SPECTRUM_MIN}-{SPECTRUM_MAX}")
    return hz / 100.0


def primary_channels() -> tuple:
    return PRIMARY_CHANNELS


def primary_weights() -> dict:
    return {hz: channel_weight(hz) for hz in PRIMARY_CHANNELS}


def full_spectrum() -> dict:
    return {hz: channel_weight(hz) for hz in range(SPECTRUM_MIN, SPECTRUM_MAX + 1)}
