"""Trade-plan builder: a pure function of numbers the caller measured.

It invents no prices. Measurements go in; a sized, gated plan or STAND_DOWN comes out.
"""

STAND_DOWN = "STAND_DOWN"


def build_trade_plan(alignment: int, score: int, matched_win_rate: float,
                     entry: float, stop: float, target: float,
                     account: float, base_risk: float,
                     max_risk_pct: float = 0.02, rr_min: float = 1.5,
                     score_floor: int = 65, full_size_score: int = 85,
                     itm_otm: str = "ATM") -> dict:
    if alignment not in (-1, 0, 1):
        raise ValueError("alignment must be -1, 0, or 1")
    if alignment == 0 or score < score_floor:
        return {"direction": STAND_DOWN, "reason": "no alignment or score below floor"}
    direction = "long" if alignment > 0 else "short"
    if direction == "long":
        risk_pts, reward_pts = entry - stop, target - entry
    else:
        risk_pts, reward_pts = stop - entry, entry - target
    if risk_pts <= 0 or reward_pts <= 0:
        return {"direction": STAND_DOWN, "reason": "invalid entry/stop/target geometry"}
    rr = reward_pts / risk_pts
    if rr < rr_min:
        return {"direction": STAND_DOWN, "reason": f"R:R {rr:.2f} below minimum {rr_min}"}
    size_mult = 1.0 if score >= full_size_score else 0.5
    risk_amount = min(account * max_risk_pct, base_risk * size_mult)
    return {
        "direction": direction, "entry": entry, "stop": stop, "target": target,
        "risk_reward": round(rr, 3), "risk_amount": round(risk_amount, 2),
        "size_multiplier": size_mult, "itm_otm": itm_otm,
        "score": score, "matched_win_rate": matched_win_rate,
    }
