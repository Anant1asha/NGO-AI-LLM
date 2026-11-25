import unittest

from src.aasha.orchestrator.g112_voice_pronunciation_score import (
    score_student_voice_phoneme_attempt,
    verify_voice_attempt_receipt,
)


class TestG112VoicePronunciationScore(unittest.TestCase):
    def test_score_and_verify_pronunciation_attempt(self) -> None:
        r = score_student_voice_phoneme_attempt(
            student_id="STU-G112-01",
            quiz_id="VQZ-CH07-N4",
            expected_tokens=["समान", "हर", "वाले", "भिन्नों"],
            spoken_tokens=["समान", "हर", "वाले", "भिन्नों"],
        )
        self.assertTrue(r["ok"])
        self.assertEqual(r["pronunciation_score_pct"], 100.0)
        self.assertTrue(r["mastery_cleared"])
        self.assertEqual(r["xp_earned"], 30)
        self.assertTrue(r["offline_only"])
        self.assertTrue(r["zero_external_urls"])
        self.assertTrue(verify_voice_attempt_receipt(r))

        tampered = dict(r, xp_earned=999)
        self.assertFalse(verify_voice_attempt_receipt(tampered))

    def test_partial_match_and_missing_inputs(self) -> None:
        partial = score_student_voice_phoneme_attempt("S1", "Q1", ["a", "b", "c", "d"], ["a", "b"])
        self.assertEqual(partial["pronunciation_score_pct"], 50.0)
        self.assertFalse(partial["mastery_cleared"])
        self.assertEqual(partial["missed_tokens"], ["c", "d"])
        self.assertEqual(
            score_student_voice_phoneme_attempt("S1", "Q1", [], ["a"])["error"],
            "STUDENT_QUIZ_AND_EXPECTED_TOKENS_REQUIRED",
        )


if __name__ == "__main__":
    unittest.main()
