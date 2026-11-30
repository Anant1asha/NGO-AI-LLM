import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aasha.orchestrator.g145_solar_p2p_sync_e2e_certifier import (
    certify_solar_p2p_sync_roundtrip,
    verify_solar_p2p_sync_roundtrip,
)


class TestG145SolarP2PSyncE2ECertifier(unittest.TestCase):
    def test_valid_sync_e2e_cert_and_tamper_detection(self):
        cert = certify_solar_p2p_sync_roundtrip(
            center_id="ctr-15",
            receiver_node_id="dist-node-15",
            delta_packet_sha256="a" * 64,
            receipt_sha256="b" * 64,
            imported_audit_count=3,
        )
        self.assertTrue(cert["ok"])
        self.assertEqual(cert["sync_cert_id"], "SP2P-DIST-NODE-15-CTR-15-3A")
        self.assertEqual(cert["chained_stages"], ["G143", "G144", "G145"])
        self.assertTrue(verify_solar_p2p_sync_roundtrip(cert))

        tampered = dict(cert)
        tampered["imported_audit_count"] = 99
        self.assertFalse(verify_solar_p2p_sync_roundtrip(tampered))

    def test_rejects_invalid_inputs(self):
        bad = certify_solar_p2p_sync_roundtrip("", "DIST-15", "short", "b" * 64, 0)
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "INVALID_SOLAR_SYNC_E2E_INPUT")


if __name__ == "__main__":
    unittest.main()
