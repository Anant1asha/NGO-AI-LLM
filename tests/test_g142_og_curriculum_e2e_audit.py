import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aasha.orchestrator.g142_og_curriculum_e2e_audit import (
    certify_og_curriculum_remediation_e2e,
    verify_og_curriculum_remediation_e2e,
)


class TestG142OgCurriculumE2EAudit(unittest.TestCase):
    def test_valid_og_e2e_cert_and_tamper_detection(self):
        cert = certify_og_curriculum_remediation_e2e(
            student_id="stu-g142-01",
            graph_id="og-fractions-12",
            center_id="ctr-12",
            index_sha256="a" * 64,
            trace_sha256="b" * 64,
            worksheet_sha256="c" * 64,
            mastery_pct=50.0,
            target_node="N3_ADD",
        )
        self.assertTrue(cert["ok"])
        self.assertEqual(cert["audit_id"], "OGE2E-CTR-12-OG-FRACTIONS-12-STU-G142-01")
        self.assertEqual(cert["chained_stages"], ["G139", "G140", "G141", "G142"])
        self.assertTrue(verify_og_curriculum_remediation_e2e(cert))

        tampered = dict(cert)
        tampered["mastery_pct"] = 99.0
        self.assertFalse(verify_og_curriculum_remediation_e2e(tampered))

    def test_rejects_invalid_inputs(self):
        bad = certify_og_curriculum_remediation_e2e(
            student_id="",
            graph_id="OG-1",
            center_id="CTR-12",
            index_sha256="bad",
            trace_sha256="b" * 64,
            worksheet_sha256="c" * 64,
            mastery_pct=-1.0,
            target_node="",
        )
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "INVALID_OG_E2E_AUDIT_INPUT")


if __name__ == "__main__":
    unittest.main()
