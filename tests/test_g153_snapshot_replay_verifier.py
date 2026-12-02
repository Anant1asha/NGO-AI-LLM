import unittest

from aasha.orchestrator.g152_usb_snapshot_verifier import build_usb_backup_snapshot
from aasha.orchestrator.g153_snapshot_replay_verifier import (
    replay_and_verify_snapshot,
    verify_replay_receipt,
)


class TestG153SnapshotReplayVerifier(unittest.TestCase):
    def test_valid_snapshot_replay_and_receipt_seal(self) -> None:
        rhash = "b" * 64
        snap = build_usb_backup_snapshot(
            center_id="RURAL-CTR-153",
            recovery_checkpoint_sha256=rhash,
            state_payload={"student_count": 48, "wal_frames": 12, "centre": "G153"},
        )
        self.assertTrue(snap["ok"])

        replay = replay_and_verify_snapshot(
            center_id="RURAL-CTR-153",
            snapshot_id=snap["snapshot_id"],
            snapshot_gzip_b64=snap["snapshot_gzip_b64"],
            expected_snapshot_sha256=snap["snapshot_sha256"],
            recovery_checkpoint_sha256=rhash,
        )
        self.assertTrue(replay["ok"])
        self.assertEqual(replay["replay_status"], "RESTORED_AND_VERIFIED")
        self.assertEqual(replay["replayed_keys_count"], 3)
        self.assertEqual(replay["restored_student_count"], 48)
        self.assertTrue(verify_replay_receipt(replay))

        tampered_receipt = dict(replay, restored_raw_bytes=99999)
        self.assertFalse(verify_replay_receipt(tampered_receipt))

    def test_rejects_tampered_checksum_and_invalid_inputs(self) -> None:
        rhash = "c" * 64
        snap = build_usb_backup_snapshot(
            center_id="RURAL-CTR-153",
            recovery_checkpoint_sha256=rhash,
            state_payload={"student_count": 10},
        )
        tampered = replay_and_verify_snapshot(
            center_id="RURAL-CTR-153",
            snapshot_id=snap["snapshot_id"],
            snapshot_gzip_b64=snap["snapshot_gzip_b64"],
            expected_snapshot_sha256="f" * 64,
            recovery_checkpoint_sha256=rhash,
        )
        self.assertFalse(tampered["ok"])
        self.assertEqual(tampered["error"], "SNAPSHOT_CHECKSUM_MISMATCH")

        invalid = replay_and_verify_snapshot("", "", "", "short", "bad")
        self.assertFalse(invalid["ok"])
        self.assertEqual(invalid["error"], "INVALID_DISASTER_RECOVERY_REPLAY_INPUT")


if __name__ == "__main__":
    unittest.main()
