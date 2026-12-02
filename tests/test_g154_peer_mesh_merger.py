import unittest

from aasha.orchestrator.g154_peer_mesh_merger import (
    merge_peer_mesh_ledgers,
    verify_peer_mesh_merge,
)


class TestG154PeerMeshMerger(unittest.TestCase):
    def test_conflict_free_monotonic_merge_and_seal(self) -> None:
        rsha = "d" * 64
        devices = [
            {"device_id": "TAB-01", "lamport_clock": 3, "completed_modules": 4, "mastery_score": 72.0},
            {"device_id": "TAB-01", "lamport_clock": 5, "completed_modules": 6, "mastery_score": 84.5},
            {"device_id": "TAB-02", "lamport_clock": 4, "completed_modules": 5, "mastery_score": 79.5},
        ]
        merged = merge_peer_mesh_ledgers(
            center_id="RURAL-CTR-154",
            replay_id="DRRPL-RURAL-CTR-154-SNAP1",
            replay_sha256=rsha,
            peer_devices=devices,
        )
        self.assertTrue(merged["ok"])
        self.assertEqual(merged["merged_device_count"], 2)
        self.assertEqual(merged["conflicts_resolved"], 1)
        self.assertEqual(merged["max_lamport_clock"], 5)
        self.assertEqual(merged["total_completed_modules"], 11)
        self.assertEqual(merged["mean_mastery_score"], 82.0)
        self.assertTrue(verify_peer_mesh_merge(merged))

        tampered = dict(merged, conflicts_resolved=99)
        self.assertFalse(verify_peer_mesh_merge(tampered))

    def test_rejects_invalid_inputs_and_metrics(self) -> None:
        bad_input = merge_peer_mesh_ledgers("", "", "short", [])
        self.assertFalse(bad_input["ok"])
        self.assertEqual(bad_input["error"], "INVALID_PEER_MESH_MERGE_INPUT")

        bad_metrics = merge_peer_mesh_ledgers(
            "CTR-154",
            "DRRPL-1",
            "e" * 64,
            [{"device_id": "TAB-01", "lamport_clock": -1, "completed_modules": 2, "mastery_score": 50}],
        )
        self.assertFalse(bad_metrics["ok"])
        self.assertEqual(bad_metrics["error"], "INVALID_PEER_DEVICE_METRICS")


if __name__ == "__main__":
    unittest.main()
