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
if __name__ == "__main__":
    unittest.main()