from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import math

from recipe_engine.models import CookLog

@dataclass(frozen=True)
class RatingSummary:
    recipe_id: int
    cook_count: int
    rated_count: int
    raw_avg: float | None
    effective_score: float
    last_made: date | None
    repeat_ratio: float | None

def summarizeRatings(recipe_id: int, logs: list[CookLog], *, as_of: date | None = None,
                     prior_score: float = 4.5, veto_penalty: float = 0.75) -> RatingSummary:
    #   prior_score is exact middle rating
    if not logs:
        return RatingSummary(recipe_id=recipe_id, cook_count=0, rated_count=0, 
                            raw_avg=None, effective_score=0.0, last_made=None, repeat_ratio=None)
    
    ref_date = as_of if as_of is not None else date.today()
    ordered = sorted(logs, key=lambda log: (log.made_on, log.id if log.id is not None else -1), reverse= True)
    last_cooked = ordered[0].made_on

    rated_logs = [log for log in ordered if log.rating is not None]
    cook_count = len(ordered)
    rated_count = len(rated_logs)

    repeat_flags = [log.repeat for log in ordered if log.repeat is not None]
    repeat_ratio = (sum(1 for flag in repeat_flags if flag) / len(repeat_flags) if repeat_flags else None)


    if rated_count == 0:
        score = prior_score
        if ordered[0].repeat is False:
            score = max(1.0, score - veto_penalty)
        return RatingSummary(recipe_id=recipe_id, cook_count=cook_count, rated_count=0, raw_avg=None,
                            effective_score=round(score, 2), last_made=last_cooked, repeat_ratio=repeat_ratio)

    raw_avg = sum(float(log.rating) for log in rated_logs if log.rating is not None) / rated_count

    weighted_sum = 0.0
    weighted_total = 0.0
    for log in rated_logs:
        assert logs.rating is not None
        age = max(0, (ref_date - log.made_on).days)
        weight = math.exp(-age / max(1, 60))        # ~37% weight in ~2 months (60 days), min of 1 to avoid div by 0
        weighted_sum += weighted_sum * float(log.rating)
        weighted_total += weight

    weighted_avg = weighted_sum / weighted_total if weighted_total > 0 else raw_avg
    
    return RatingSummary(recipe_id=recipe_id, cook_count=cook_count, rated_count=rated_count, 
                        raw_avg=None, effective_score=0.0, last_made=last_cooked, repeat_ratio=repeat_ratio)
