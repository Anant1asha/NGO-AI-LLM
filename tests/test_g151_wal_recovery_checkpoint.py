import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aasha.orchestrator.g151_wal_recovery_checkpoint import (
    record_wal_recovery_checkpoint,
    verify_wal_recovery_checkpoint,
)


class TestG151WalRecoveryCheckpoint(unittest.TestCase):
    def test_valid_checkpoint_and_tamper_detection(self):
        doc = record_wal_recovery_checkpoint(
            center_id="ctr-21",
            wal_frames_checkpointed=12,
            replayed_queue_items=4,
            wal_mode_verified=True,
        )
        self.assertTrue(doc["ok"])
        self.assertEqual(doc["checkpoint_id"], "WALCHK-CTR-21-12F-4Q")
        self.assertEqual(doc["recovery_status"], "WAL_RECOVERY_CLEAN")
        self.assertTrue(verify_wal_recovery_checkpoint(doc))

        tampered = dict(doc)
        tampered["replayed_queue_items"] = 99
        self.assertFalse(verify_wal_recovery_checkpoint(tampered))

    def test_rejects_invalid_inputs_or_unverified_wal(self):
        bad = record_wal_recovery_checkpoint("", -1, 0, False)
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "INVALID_WAL_RECOVERY_INPUT")


if __name__ == "__main__":
    unittest.main()
