import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aasha.orchestrator.g152_usb_snapshot_verifier import (
    build_usb_backup_snapshot,
    verify_usb_backup_snapshot,
)


class TestG152UsbSnapshotVerifier(unittest.TestCase):
    def test_valid_snapshot_gzip_and_sha256_verification(self):
        snap = build_usb_backup_snapshot(
            center_id="ctr-22",
            recovery_checkpoint_sha256="a" * 64,
            state_payload={"wal_clean": True, "queued_items": 0, "students": 42},
        )
        self.assertTrue(snap["ok"])
        self.assertTrue(snap["snapshot_id"].startswith("USBSNP-CTR-22-"))
        self.assertGreater(snap["compressed_bytes"], 0)
        self.assertLessEqual(snap["compressed_bytes"], 20_971_520)
        self.assertTrue(verify_usb_backup_snapshot(snap))

        tampered = dict(snap)
        tampered["compressed_bytes"] = 9999
        self.assertFalse(verify_usb_backup_snapshot(tampered))

    def test_rejects_invalid_inputs(self):
        bad = build_usb_backup_snapshot("", "short", {})
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "INVALID_USB_SNAPSHOT_INPUT")


if __name__ == "__main__":
    unittest.main()
