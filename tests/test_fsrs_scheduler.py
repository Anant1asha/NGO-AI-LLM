import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = str(REPO_ROOT / "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from aasha.orchestrator.fsrs_scheduler import (
    RATING_AGAIN,
    RATING_EASY,
    RATING_GOOD,
    RATING_HARD,
    ReviewCard,
    compute_teas_mastery,
    retrievability,
    to_logical_delta,
    update_card,
)


class TestFsrsScheduler(unittest.TestCase):
    def test_first_review_monotonic_intervals(self):
        base = ReviewCard(card_id="c1", chapter_id="FEGP101", question_id="Q1")
        ts = "2026-12-25T00:00:00+00:00"
        r_again = update_card(base, RATING_AGAIN, elapsed_days=0, now_utc=ts)
        r_hard = update_card(base, RATING_HARD, elapsed_days=0, now_utc=ts)
        r_good = update_card(base, RATING_GOOD, elapsed_days=0, now_utc=ts)
        r_easy = update_card(base, RATING_EASY, elapsed_days=0, now_utc=ts)

        self.assertEqual(r_again["interval_days"], 1)
        self.assertEqual(r_good["interval_days"], 3)
        self.assertEqual(r_easy["interval_days"], 7)
        self.assertLessEqual(r_again["interval_days"], r_hard["interval_days"])
        self.assertLess(r_hard["interval_days"], r_good["interval_days"])
        self.assertLess(r_good["interval_days"], r_easy["interval_days"])
        self.assertEqual(r_again["card"]["lapses"], 1)

    def test_deterministic_idempotency_and_delta_schema(self):
        base = ReviewCard(card_id="c2", chapter_id="CEEV101", question_id="Q4")
        ts = "2026-12-25T00:00:00+00:00"
        u1 = update_card(base, RATING_GOOD, elapsed_days=0, now_utc=ts)
        u2 = update_card(base, RATING_GOOD, elapsed_days=0, now_utc=ts)
        self.assertEqual(u1["idempotency_key"], u2["idempotency_key"])
        delta = to_logical_delta(u1)
        self.assertEqual(delta["schema_version"], "2.0.0")
        self.assertEqual(delta["chapter_id"], "CEEV101")
        self.assertEqual(delta["interval_days"], 3)

    def test_teas_mastery_formula(self):
        self.assertAlmostEqual(compute_teas_mastery(0.8, 0.5), 0.68, places=4)
        self.assertAlmostEqual(compute_teas_mastery(1.0, 0.0), 0.6, places=4)
        self.assertAlmostEqual(compute_teas_mastery(0.0, 1.0), 0.4, places=4)
        self.assertEqual(compute_teas_mastery(1.5, -0.2), 0.6)

    def test_retrievability_decays_with_time(self):
        r0 = retrievability(3.0, 0.0)
        r3 = retrievability(3.0, 3.0)
        r14 = retrievability(3.0, 14.0)
        self.assertEqual(r0, 1.0)
        self.assertGreater(r0, r3)
        self.assertGreater(r3, r14)

    def test_progression_to_7_and_14_day_windows(self):
        card = ReviewCard(card_id="c3", chapter_id="FEGP101", question_id="Q7")
        u1 = update_card(card, RATING_GOOD, elapsed_days=0, now_utc="2026-12-25T00:00:00+00:00")
        c2 = ReviewCard(**u1["card"])
        u2 = update_card(c2, RATING_GOOD, elapsed_days=3, now_utc="2026-12-28T00:00:00+00:00")
        c3 = ReviewCard(**u2["card"])
        u3 = update_card(c3, RATING_GOOD, elapsed_days=7, now_utc="2027-01-04T00:00:00+00:00")
        self.assertEqual(u1["interval_days"], 3)
        self.assertEqual(u2["interval_days"], 7)
        self.assertEqual(u3["interval_days"], 14)


if __name__ == "__main__":
    unittest.main()
