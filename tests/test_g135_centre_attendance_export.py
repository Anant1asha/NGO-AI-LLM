import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aasha.orchestrator.g135_centre_attendance_export import (
    build_centre_attendance_cohort_export,
    verify_centre_attendance_export,
)


class TestG135CentreAttendanceExport(unittest.TestCase):
    def test_valid_export_csv_and_sha256_verification(self):
        doc = build_centre_attendance_cohort_export(
            "ctr-05",
            [
                {
                    "cert_id": "AE2E-CTR-05-STU-01-7D",
                    "student_id": "STU-01",
                    "streak_days": 7,
                    "seva_xp_awarded": 105,
                    "e2e_attendance_audit_sha256": "a" * 64,
                },
                {
                    "cert_id": "AE2E-CTR-05-STU-02-5D",
                    "student_id": "STU-02",
                    "streak_days": 5,
                    "seva_xp_awarded": 75,
                    "e2e_attendance_audit_sha256": "b" * 64,
                },
            ],
        )
        self.assertTrue(doc["ok"])
        self.assertEqual(doc["record_count"], 2)
        self.assertEqual(doc["total_seva_xp"], 180)
        self.assertEqual(doc["avg_streak_days"], 6.0)
        self.assertIn("AE2E-CTR-05-STU-01-7D,STU-01,CTR-05,7,105", doc["csv_payload"])
        self.assertTrue(verify_centre_attendance_export(doc))

        tampered = dict(doc)
        tampered["total_seva_xp"] = 999
        self.assertFalse(verify_centre_attendance_export(tampered))

    def test_rejects_empty_center_or_records(self):
        bad = build_centre_attendance_cohort_export("", [])
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "INVALID_CENTRE_EXPORT_INPUT")


if __name__ == "__main__":
    unittest.main()
