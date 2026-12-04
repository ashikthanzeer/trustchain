from __future__ import annotations

from app.models import CalibrationConfig, WeightDelta


def compute_damped_ewma_penalty(
    source_id: str,
    source_display_name: str,
    current_weight: float,
    config: CalibrationConfig,
) -> WeightDelta:
    """Apply damped EWMA negative update:
    S_{t+1} = max(S_min, S_t - min(alpha * (S_t - y_obs), Delta_max))
    """
    raw_drop = max(0.0, config.alpha * (current_weight - config.y_obs_failure))
    capped = raw_drop > config.delta_max
    applied_drop = min(raw_drop, config.delta_max)
    new_weight = max(config.s_min, current_weight - applied_drop)

    old_r = round(current_weight, 4)
    new_r = round(new_weight, 4)
    delta_r = round(new_r - old_r, 4)

    return WeightDelta(
        source_id=source_id,
        source_display_name=source_display_name,
        old_weight=old_r,
        new_weight=new_r,
        delta=delta_r,
        raw_ewma_drop=round(raw_drop, 4),
        capped=capped,
    )
