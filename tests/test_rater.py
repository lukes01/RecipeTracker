from __future__ import annotations

import math
import unittest
from datetime import date

from recipe_engine.models import CookLog
from recipe_engine.rater import summarizeRatings

class DateBasedRaterTests(unittest.TestCase):
    def test_empty_logs(self) -> None:
        summary = summarizeRatings(recipe_id=1, logs=[], as_of=date.today())

        self.assertIsNotNone(summary)
        self.assertEqual(summary.recipe_id, 1)
        self.assertEqual(summary.cook_count, 0)
        self.assertEqual(summary.rated_count, 0)
        self.assertIsNone(summary.raw_avg)
        self.assertEqual(summary.effective_score, 4.5)
        self.assertIsNone(summary.last_made)
        self.assertIsNone(summary.repeat_ratio)

    def test_same_day_same_weight(self) -> None:
        today = date(2026, 12, 15)
        logs = [
            CookLog(recipe_id=13, rating=4.0, repeat=True, made_on=today, id=1),
            CookLog(recipe_id=13, rating=5.0, repeat=True, made_on=today, id=2),
        ]

        age = 0
        weight = math.exp(-age / max(1, 60))        # ~37% weight in ~2 months (60 days), min of 1 to avoid div by 0
        weighted_sum = (weight * 4.0) + (weight * 5.0)
        weighted_total = weight * 2

        weighted_avg = max(1, min(weighted_sum / weighted_total if weighted_total > 0 else 4.5, 8))
        
        summary = summarizeRatings(recipe_id=13, logs=logs, as_of=today)

        self.assertEqual(summary.rated_count, 2)
        self.assertEqual(summary.cook_count, 2)
        self.assertEqual(summary.raw_avg, 4.5)
        self.assertEqual(summary.last_made, today)
        self.assertEqual(summary.repeat_ratio, 1.0)
        self.assertEqual(summary.effective_score, round(weighted_avg, 2))

    def test_recency_favors_newer(self) -> None:
        #   Newer recipe with rating furthest from avg, affects weighted score more.
        as_of = date(2026, 12, 24)
        logs = [
            CookLog(recipe_id=13, rating=3.0, repeat=True, made_on=date(2026, 6, 14), id=1),
            CookLog(recipe_id=13, rating=6.0, repeat=True, made_on=date(2026, 12, 14), id=2),
        ]

        summary = summarizeRatings(13, logs, as_of=as_of)
        self.assertEqual(summary.raw_avg, 4.5)
        self.assertGreater(summary.effective_score, summary.raw_avg)

    def test_repeat_veto_penalty_with_recency(self) -> None:
        today = date(2026, 12, 15)
        recent_success_logs = [
            CookLog(recipe_id=13, rating=4.0, repeat=False, made_on=today, id=1),
            CookLog(recipe_id=13, rating=5.0, repeat=True, made_on=today, id=2),
        ]

        recent_fail_logs = [
            CookLog(recipe_id=7, rating=4.0, repeat=True, made_on=today, id=1),
            CookLog(recipe_id=7, rating=5.0, repeat=False, made_on=today, id=2),
        ]

        age = 0
        weight = math.exp(-age / max(1, 60))        # ~37% weight in ~2 months (60 days), min of 1 to avoid div by 0
        weighted_sum = (weight * 4.0) + (weight * 5.0)
        weighted_total = weight * 2

        succeed_weighted_avg = max(1, min(weighted_sum / weighted_total if weighted_total > 0 else 4.5, 8))
        fail_weighted_avg = max(1, min(weighted_sum / weighted_total if weighted_total > 0 else 4.5, 8) - 0.75)

        success_summary = summarizeRatings(recipe_id=13, logs=recent_success_logs, as_of=today)
        fail_summary = summarizeRatings(recipe_id=7, logs=recent_fail_logs, as_of=today)

        self.assertEqual(success_summary.rated_count, 2)
        self.assertEqual(success_summary.cook_count, 2)
        self.assertEqual(success_summary.raw_avg, 4.5)
        self.assertEqual(success_summary.last_made, today)
        self.assertEqual(success_summary.repeat_ratio, 0.5)
        self.assertEqual(success_summary.effective_score, round(succeed_weighted_avg, 2))

        self.assertEqual(fail_summary.rated_count, 2)
        self.assertEqual(fail_summary.cook_count, 2)
        self.assertEqual(fail_summary.raw_avg, 4.5)
        self.assertEqual(fail_summary.last_made, today)
        self.assertEqual(fail_summary.repeat_ratio, 0.5)
        self.assertEqual(fail_summary.effective_score, round(fail_weighted_avg, 2))

if __name__ == "__main__":
    unittest.main()