import unittest

from src.aasha.orchestrator.g111_voice_phoneme_remediation_quiz import (
    build_voice_phoneme_remediation_quiz,
    verify_voice_phoneme_remediation_quiz,
)


class TestG111VoicePhonemeRemediationQuiz(unittest.TestCase):
    def test_build_and_verify_bilingual_voice_quiz(self) -> None:
        pack = build_voice_phoneme_remediation_quiz(
            chapter_id="NCERT-G06-MATH-CH07",
            node_id="G6_CH07_N4_LIKE_UNLIKE_ADD",
            prompt_hi="समान हर वाले भिन्नों को जोड़ें",
            prompt_en="Add fractions with like denominators",
        )
        self.assertTrue(pack["ok"])
        self.assertGreaterEqual(pack["cue_count"], 4)
        self.assertEqual(len(pack["zero_spoiler_hints"]), 3)
        self.assertTrue(pack["offline_only"])
        self.assertTrue(pack["zero_external_urls"])
        self.assertTrue(verify_voice_phoneme_remediation_quiz(pack))

        tampered = dict(pack, cue_count=999)
        self.assertFalse(verify_voice_phoneme_remediation_quiz(tampered))

    def test_rejects_missing_prompt_or_ids(self) -> None:
        self.assertEqual(
            build_voice_phoneme_remediation_quiz("CH07", "N4", "")["error"],
            "CHAPTER_NODE_AND_PROMPT_REQUIRED",
        )


if __name__ == "__main__":
    unittest.main()
