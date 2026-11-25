import tempfile
import unittest

from src.aasha.orchestrator.g110_sw_precache_e2e_audit import (
    run_g110_remediation_and_sw_e2e_audit,
)


class TestG110SwPrecacheE2EAudit(unittest.TestCase):
    def test_full_g108_to_g107_sw_remediation_chain(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            res = run_g110_remediation_and_sw_e2e_audit(
                center_id="CTR-GN-01",
                student_id="STU-G110-01",
                chapter_id="NCERT-G06-MATH-CH07",
                hotspot_nodes=["G6_CH07_N4_LIKE_UNLIKE_ADD"],
                output_dir=td,
                post_score_pct=94.0,
            )
            self.assertTrue(res["ok"])
            self.assertTrue(res["all_chains_verified"])
            self.assertTrue(res["under_20mib"])
            self.assertTrue(res["zero_external_urls"])
            self.assertTrue(res["offline_only"])
            self.assertEqual(len(res["g110_audit_sha256"]), 64)

    def test_rejects_missing_ids(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            res = run_g110_remediation_and_sw_e2e_audit("", "S1", "CH1", ["N1"], td)
            self.assertFalse(res["ok"])
            self.assertEqual(res["error"], "CENTER_STUDENT_AND_CHAPTER_REQUIRED")

    def test_rejects_empty_hotspot_nodes(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            res = run_g110_remediation_and_sw_e2e_audit("C1", "S1", "CH1", [], td)
            self.assertFalse(res["ok"])
            self.assertEqual(res["error"], "HOTSPOT_NODES_REQUIRED")


if __name__ == "__main__":
    unittest.main()
