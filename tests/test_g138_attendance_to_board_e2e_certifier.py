import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aasha.orchestrator.g138_attendance_to_board_e2e_certifier import (
    certify_attendance_to_board_full_chain,
    verify_attendance_to_board_full_chain,
)


class TestG138AttendanceToBoardE2ECertifier(unittest.TestCase):
    def test_valid_full_chain_cert_and_tamper_detection(self):
        cert = certify_attendance_to_board_full_chain(
            district_id="dist-gbn-01",
            center_id="ctr-08",
            student_id="stu-g138-01",
            e2e_attendance_audit_sha256="a" * 64,
            export_sha256="b" * 64,
            brief_sha256="c" * 64,
            rollup_sha256="d" * 64,
        )
        self.assertTrue(cert["ok"])
        self.assertEqual(cert["full_cert_id"], "ATOB-DIST-GBN-01-CTR-08-STU-G138-01")
        self.assertEqual(len(cert["chained_stages"]), 8)
        self.assertTrue(verify_attendance_to_board_full_chain(cert))

        tampered = dict(cert)
        tampered["rollup_sha256"] = "e" * 64
        self.assertFalse(verify_attendance_to_board_full_chain(tampered))

    def test_rejects_invalid_inputs(self):
        bad = certify_attendance_to_board_full_chain(
            district_id="",
            center_id="CTR-08",
            student_id="STU-G138-01",
            e2e_attendance_audit_sha256="short",
            export_sha256="b" * 64,
            brief_sha256="c" * 64,
            rollup_sha256="d" * 64,
        )
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "INVALID_FULL_CHAIN_CERT_INPUT")


if __name__ == "__main__":
    unittest.main()
