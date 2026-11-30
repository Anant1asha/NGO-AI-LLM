import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aasha.orchestrator.g143_solar_og_delta_bundler import build_solar_og_delta_packet
from aasha.orchestrator.g144_solar_og_delta_receiver import (
    receive_solar_og_delta_packet,
    verify_solar_og_delta_receipt,
)


class TestG144SolarOgDeltaReceiver(unittest.TestCase):
    def test_valid_receive_and_sha256_verification(self):
        pkt = build_solar_og_delta_packet(
            "CTR-14",
            [{"audit_id": "OGE2E-1", "student_id": "STU-01", "og_e2e_audit_sha256": "a" * 64}],
        )
        self.assertTrue(pkt["ok"])
        rcpt = receive_solar_og_delta_packet(
            receiver_node_id="dist-node-14",
            center_id="ctr-14",
            payload_gzip_b64=pkt["payload_gzip_b64"],
            expected_delta_sha256=pkt["delta_packet_sha256"],
        )
        self.assertTrue(rcpt["ok"])
        self.assertEqual(rcpt["imported_audit_count"], 1)
        self.assertTrue(verify_solar_og_delta_receipt(rcpt))

        tampered = dict(rcpt)
        tampered["imported_audit_count"] = 99
        self.assertFalse(verify_solar_og_delta_receipt(tampered))

    def test_rejects_corrupt_or_invalid_inputs(self):
        bad = receive_solar_og_delta_packet("", "CTR-14", "not-gzip", "short")
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "INVALID_SOLAR_DELTA_RECEIPT_INPUT")

        corrupt = receive_solar_og_delta_packet("DIST-1", "CTR-14", "YWJj", "a" * 64)
        self.assertFalse(corrupt["ok"])
        self.assertEqual(corrupt["error"], "CORRUPT_SOLAR_DELTA_PAYLOAD")


if __name__ == "__main__":
    unittest.main()
