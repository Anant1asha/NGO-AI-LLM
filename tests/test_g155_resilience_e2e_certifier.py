import unittest

from aasha.orchestrator.g155_resilience_e2e_certifier import (
    certify_centre_resilience_e2e,
    verify_resilience_e2e_cert,
)


class TestG155ResilienceE2ECertifier(unittest.TestCase):
    def test_valid_e2e_resilience_certification_and_tamper_detection(self) -> None:
        cert = certify_centre_resilience_e2e(
            center_id="RURAL-CTR-155",
            wal_checkpoint_sha256="1" * 64,
            snapshot_sha256="2" * 64,
            replay_sha256="3" * 64,
            merge_sha256="4" * 64,
            merged_device_count=3,
        )
        self.assertTrue(cert["ok"])
        self.assertEqual(cert["cert_status"], "RESILIENCE_CONTINUITY_CERTIFIED")
        self.assertEqual(cert["chain_continuity_score"], 100.0)
        self.assertTrue(verify_resilience_e2e_cert(cert))

        tampered = dict(cert, merged_device_count=99)
        self.assertFalse(verify_resilience_e2e_cert(tampered))

    def test_rejects_incomplete_or_invalid_chain_hashes(self) -> None:
        bad = certify_centre_resilience_e2e(
            center_id="RURAL-CTR-155",
            wal_checkpoint_sha256="short",
            snapshot_sha256="2" * 64,
            replay_sha256="3" * 64,
            merge_sha256="4" * 64,
            merged_device_count=0,
        )
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "INVALID_RESILIENCE_E2E_INPUT")


if __name__ == "__main__":
    unittest.main()
