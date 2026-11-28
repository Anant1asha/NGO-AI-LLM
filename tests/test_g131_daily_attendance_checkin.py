import unittest

from src.aasha.orchestrator.g131_daily_attendance_checkin import (
    record_daily_attendance_qr_checkin,
    verify_daily_attendance_checkin,
)


class TestG131DailyAttendanceCheckin(unittest.TestCase):
    def test_records_and_verifies_qr_attendance(self) -> None:
        c = record_daily_attendance_qr_checkin(
            center_id="CTR-03",
            student_id="STU-G131-01",
            session_date="2026-11-28",
            attendance_status="PRESENT",
        )
        self.assertTrue(c["ok"])
        self.assertEqual(c["attendance_status"], "PRESENT")
        self.assertTrue(verify_daily_attendance_checkin(c))

        tampered = dict(c, attendance_status="EXCUSED")
        self.assertFalse(verify_daily_attendance_checkin(tampered))

    def test_rejects_bad_date_or_status(self) -> None:
        self.assertEqual(
            record_daily_attendance_qr_checkin("CTR-03", "STU-1", "bad-date", "PRESENT")["error"],
            "INVALID_ATTENDANCE_QR_CHECKIN_INPUT",
        )
        self.assertEqual(
            record_daily_attendance_qr_checkin("CTR-03", "STU-1", "2026-11-28", "UNKNOWN")["error"],
            "INVALID_ATTENDANCE_QR_CHECKIN_INPUT",
        )


if __name__ == "__main__":
    unittest.main()
