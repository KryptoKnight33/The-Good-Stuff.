"""
Contradiction Mapping Matrix (Delta-T vs Echo-S)
Synthesizes internal Delta-T directional signals against standard retail tech indicators.
"""

from __future__ import annotations

import logging
import numpy as np
from pydantic import BaseModel


# ---------------------------------------------------------------------------
# Signal Classification Topologies
# ---------------------------------------------------------------------------
class ContradictionState(BaseModel):
    state_id: str                # RESONANCE | GHOST_SIGNAL | CRITICAL_CONTRADICTION | DEAD_ZONE
    delta_t_directive: str       # Internal engine instruction
    echo_s_consensus: str        # Standard retail consensus (70/30 RSI + MACD)
    macro_alignment_score: float # -1.0 to 1.0 (Macro anchor alignment)
    synthesis_action: str        # Final A1 routing decision


class ContradictionMatrix:
    """Evaluates the friction between internal Delta-T reality and retail Echo-S illusion."""

    def __init__(
        self,
        macro_ema_length: int = 5256000,
        macro_gate_threshold: float = -0.35,
    ) -> None:
        # 520 weeks represented in 1-minute intervals (~10 years of trading minutes)
        self.macro_ema_length = macro_ema_length
        self.macro_gate_threshold = macro_gate_threshold
        self.logger = logging.getLogger("LEX-ENGINE.Contradiction")

    # ------------------------------------------------------------------
    # Echo-S (Standard Retail Indicators — 70/30 Herd Model)
    # ------------------------------------------------------------------
    @staticmethod
    def generate_echo_s_consensus(
        rsi_standard: float,
        macd_hist: float,
        macd_eps: float = 1e-8,
    ) -> str:
        """Models retail market perception using standard 70/30 RSI and MACD histogram."""
        if np.isnan(rsi_standard) or np.isnan(macd_hist):
            return "RETAIL_DATA_INVALID"

        if rsi_standard > 70.0 and macd_hist > macd_eps:
            return "RETAIL_OVERBOUGHT_BULL"
        if rsi_standard < 30.0 and macd_hist < -macd_eps:
            return "RETAIL_OVERSOLD_BEAR"
        if 45.0 <= rsi_standard <= 55.0 and abs(macd_hist) <= macd_eps:
            return "RETAIL_NEUTRAL_BLIND"
        if 45.0 <= rsi_standard <= 55.0:
            return "RETAIL_NEUTRAL_BLIND"
        if macd_hist > macd_eps:
            return "RETAIL_TRENDING_UP"
        if macd_hist < -macd_eps:
            return "RETAIL_TRENDING_DOWN"
        return "RETAIL_NEUTRAL_BLIND"

    # ------------------------------------------------------------------
    # Macro Baseline Audit (Vectorized Micro vs Macro Anchor)
    # ------------------------------------------------------------------
    def audit_macro_baseline(
        self,
        micro_prices: np.ndarray,
        macro_ema: np.ndarray,
    ) -> float:
        """
        Computes vectorized alignment (-1.0 to 1.0) combining micro return correlation
        with price-vs-macro-anchor directional posture.
        """
        micro = np.asarray(micro_prices, dtype=np.float64)
        macro = np.asarray(macro_ema, dtype=np.float64)

        if micro.size < 3 or macro.size < 3 or micro.size != macro.size:
            return 0.0
        if np.isnan(micro).any() or np.isnan(macro).any():
            return 0.0

        # 1. Directional posture of micro price relative to macro anchor (-1 to +1)
        spread_pct = (micro[-1] - macro[-1]) / max(abs(macro[-1]), 1e-12)
        posture = float(np.tanh(spread_pct * 50.0))

        # 2. First-difference (slope) correlation to avoid flat-EMA variance collapse
        d_micro = np.diff(micro)
        d_macro = np.diff(macro)
        std_micro = float(np.std(d_micro))
        std_macro = float(np.std(d_macro))

        if std_micro < 1e-12 or std_macro < 1e-12:
            return round(posture, 4)

        slope_corr = float(np.corrcoef(d_micro, d_macro)[0, 1])
        if np.isnan(slope_corr):
            slope_corr = 0.0

        blended = 0.5 * posture + 0.5 * slope_corr
        return float(np.clip(blended, -1.0, 1.0))

    # ------------------------------------------------------------------
    # Super Agent A1 Telemetry Synthesis
    # ------------------------------------------------------------------
    def map_contradiction(
        self,
        delta_t_signal: str,
        delta_t_direction: str,
        standard_rsi: float,
        standard_macd_hist: float,
        micro_prices: np.ndarray,
        macro_anchor_prices: np.ndarray,
    ) -> ContradictionState:
        """
        Core Matrix: Maps Delta-T execution signals against retail Echo-S consensus
        and macro anchor alignment.
        """
        signal = delta_t_signal.upper().strip()
        direction = delta_t_direction.upper().strip()

        echo_s = self.generate_echo_s_consensus(standard_rsi, standard_macd_hist)
        alignment_score = self.audit_macro_baseline(micro_prices, macro_anchor_prices)

        state_id = "DEAD_ZONE"
        action = "HOLD_AND_OBSERVE"

        if signal != "ACTION" or direction not in ("UPWARD", "DOWNWARD") or echo_s == "RETAIL_DATA_INVALID":
            return ContradictionState(
                state_id=state_id,
                delta_t_directive=f"{signal}_{direction}",
                echo_s_consensus=echo_s,
                macro_alignment_score=round(alignment_score, 4),
                synthesis_action=action,
            )

        # Directional macro-alignment check: positive means macro agrees with Delta-T direction
        directional_macro = alignment_score if direction == "UPWARD" else -alignment_score
        macro_veto = directional_macro < self.macro_gate_threshold

        # 1. GHOST SIGNAL: Delta-T sees a move while retail is neutral/blind
        if echo_s == "RETAIL_NEUTRAL_BLIND":
            state_id = "GHOST_SIGNAL"
            action = (
                f"HOLD_MACRO_VETO_{direction}"
                if macro_veto
                else f"EXECUTE_STEALTH_{direction}"
            )

        # 2. CRITICAL CONTRADICTION: Delta-T opposes retail extremes OR late trend-chasing
        elif direction == "DOWNWARD" and echo_s in ("RETAIL_OVERBOUGHT_BULL", "RETAIL_TRENDING_UP"):
            state_id = "CRITICAL_CONTRADICTION"
            action = (
                "EXECUTE_TRAP_SHORT"
                if echo_s == "RETAIL_OVERBOUGHT_BULL"
                else "EXECUTE_DIVERGENCE_SHORT"
            )

        elif direction == "UPWARD" and echo_s in ("RETAIL_OVERSOLD_BEAR", "RETAIL_TRENDING_DOWN"):
            state_id = "CRITICAL_CONTRADICTION"
            action = (
                "EXECUTE_TRAP_LONG"
                if echo_s == "RETAIL_OVERSOLD_BEAR"
                else "EXECUTE_DIVERGENCE_LONG"
            )

        # 3. RESONANCE: Delta-T aligns with non-exhausted retail trend
        elif (direction == "UPWARD" and echo_s == "RETAIL_TRENDING_UP") or (
            direction == "DOWNWARD" and echo_s == "RETAIL_TRENDING_DOWN"
        ):
            state_id = "RESONANCE"
            action = (
                f"HOLD_MACRO_VETO_{direction}"
                if macro_veto
                else f"SCALE_INTO_{direction}"
            )

        # 4. EXHAUSTION WARNING: Retail is already extreme in the same direction (do not chase)
        elif (direction == "UPWARD" and echo_s == "RETAIL_OVERBOUGHT_BULL") or (
            direction == "DOWNWARD" and echo_s == "RETAIL_OVERSOLD_BEAR"
        ):
            state_id = "DEAD_ZONE"
            action = f"BLOCK_LATE_CHASE_{direction}"

        self.logger.debug(
            "Matrix Output: %s | Echo-S: %s | Macro: %.4f | A1 Action: %s",
            state_id,
            echo_s,
            alignment_score,
            action,
        )

        return ContradictionState(
            state_id=state_id,
            delta_t_directive=f"{signal}_{direction}",
            echo_s_consensus=echo_s,
            macro_alignment_score=round(alignment_score, 4),
            synthesis_action=action,
        )
