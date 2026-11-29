import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aasha.orchestrator.g134_attendance_e2e_audit import (
    certify_attendance_seva_parent_e2e,
    verify_attendance_e2e_certification,
)


class TestG134AttendanceE2EAudit(unittest.TestCase):
    def test_valid_e2e_certification_and_verification(self):
        cert = certify_attendance_seva_parent_e2e(
            student_id="stu-g134-01",
            center_id="ctr-04",
            checkin_sha256="a" * 64,
            streak_award_sha256="b" * 64,
            attendance_digest_sha256="c" * 64,
            streak_days=7,
            seva_xp_awarded=105,
        )
        self.assertTrue(cert["ok"])
        self.assertEqual(cert["cert_id"], "AE2E-CTR-04-STU-G134-01-7D")
        self.assertEqual(cert["chained_stages"], ["G131", "G132", "G133", "G134"])
        self.assertTrue(verify_attendance_e2e_certification(cert))

        tampered = dict(cert)
        tampered["seva_xp_awarded"] = 999
        self.assertFalse(verify_attendance_e2e_certification(tampered))

    def test_rejects_invalid_hashes_or_empty_ids(self):
        bad = certify_attendance_seva_parent_e2e(
            student_id="",
            center_id="CTR-04",
            checkin_sha256="short",
            streak_award_sha256="b" * 64,
            attendance_digest_sha256="c" * 64,
            streak_days=0,
            seva_xp_awarded=-5,
        )
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "INVALID_ATTENDANCE_E2E_INPUT")


if __name__ == "__main__":
    unittest.main()
