import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aasha.orchestrator.g146_mvp_release_gate_scorer import (
    score_dec2026_mvp_release_gate,
    verify_dec2026_mvp_release_gate,
)


class TestG146MvpReleaseGateScorer(unittest.TestCase):
    def test_valid_release_gate_and_tamper_detection(self):
        gate = score_dec2026_mvp_release_gate(
            release_tag="mvp-2026-12-31-rc1",
            district_id="dist-gbn-16",
            full_chain_cert_sha256="a" * 64,
            og_e2e_audit_sha256="b" * 64,
            sync_e2e_cert_sha256="c" * 64,
            max_html_bytes=6_737_167,
        )
        self.assertTrue(gate["ok"])
        self.assertEqual(gate["gate_id"], "MVPG-MVP-2026-12-31-RC1-DIST-GBN-16")
        self.assertEqual(gate["gate_status"], "MVP_RELEASE_READY")
        self.assertEqual(gate["readiness_score"], 100.0)
        self.assertEqual(len(gate["pipelines_verified"]), 3)
        self.assertTrue(verify_dec2026_mvp_release_gate(gate))

        tampered = dict(gate)
        tampered["readiness_score"] = 50.0
        self.assertFalse(verify_dec2026_mvp_release_gate(tampered))

    def test_rejects_oversized_bundle_or_invalid_inputs(self):
        bad = score_dec2026_mvp_release_gate(
            release_tag="",
            district_id="DIST-1",
            full_chain_cert_sha256="a" * 64,
            og_e2e_audit_sha256="b" * 64,
            sync_e2e_cert_sha256="c" * 64,
            max_html_bytes=25_000_000,
        )
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "INVALID_MVP_RELEASE_GATE_INPUT")


if __name__ == "__main__":
    unittest.main()
