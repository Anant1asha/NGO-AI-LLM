import unittest

from src.aasha.orchestrator.g100_full_ecosystem_e2e_pipeline import (
    run_full_ecosystem_centre_to_parent_e2e,
)


class TestG100FullEcosystemE2EPipeline(unittest.TestCase):
    def test_full_centre_to_parent_e2e_chain(self) -> None:
        res = run_full_ecosystem_centre_to_parent_e2e(
            center_id="CTR-GN-01",
            chapter_id="NCERT-G08-SCI-CH08",
            challenger_id="STU-100-A",
            responder_id="STU-100-B",
            challenger_score_pct=84.0,
            responder_score_pct=96.0,
        )
        self.assertTrue(res["ok"])
        self.assertTrue(res["all_stages_verified"])
        self.assertEqual(res["champion_id"], "STU-100-B")
        self.assertTrue(res["offline_only"])
        self.assertTrue(res["zero_external_urls"])
        self.assertEqual(len(res["ecosystem_e2e_sha256"]), 64)

    def test_rejects_missing_center_or_self_duel(self) -> None:
        self.assertEqual(
            run_full_ecosystem_centre_to_parent_e2e("", "CH01", "S1", "S2")["error"],
            "CENTER_AND_CHAPTER_REQUIRED",
        )
        self.assertEqual(
            run_full_ecosystem_centre_to_parent_e2e("CTR-01", "CH01", "S1", "S1")["error"],
            "MIN_TWO_UNIQUE_PARTICIPANTS_REQUIRED",
        )


if __name__ == "__main__":
    unittest.main()
