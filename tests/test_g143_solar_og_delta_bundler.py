import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aasha.orchestrator.g143_solar_og_delta_bundler import (
    build_solar_og_delta_packet,
    verify_solar_og_delta_packet,
)


class TestG143SolarOgDeltaBundler(unittest.TestCase):
    def test_valid_gzip_delta_packet_and_roundtrip(self):
        pkt = build_solar_og_delta_packet(
            "ctr-13",
            [
                {
                    "audit_id": "OGE2E-CTR-13-OG-FRACTIONS-13-STU-01",
                    "student_id": "STU-01",
                    "og_e2e_audit_sha256": "a" * 64,
                },
                {
                    "audit_id": "OGE2E-CTR-13-OG-FRACTIONS-13-STU-02",
                    "student_id": "STU-02",
                    "og_e2e_audit_sha256": "b" * 64,
                },
            ],
        )
        self.assertTrue(pkt["ok"])
        self.assertEqual(pkt["packet_id"], "OGDLT-CTR-13-2A")
        self.assertEqual(pkt["audit_count"], 2)
        self.assertGreater(pkt["compressed_bytes"], 0)
        self.assertLessEqual(pkt["compressed_bytes"], 20_971_520)
        self.assertTrue(verify_solar_og_delta_packet(pkt))

        tampered = dict(pkt)
        tampered["audit_count"] = 99
        self.assertFalse(verify_solar_og_delta_packet(tampered))

    def test_rejects_empty_inputs(self):
        bad = build_solar_og_delta_packet("", [])
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "INVALID_SOLAR_DELTA_INPUT")


if __name__ == "__main__":
    unittest.main()
