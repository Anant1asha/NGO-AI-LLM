import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aasha.orchestrator.g147_cold_boot_kit_verifier import (
    build_facilitator_cold_boot_manifest,
    verify_facilitator_cold_boot_manifest,
)


class TestG147ColdBootKitVerifier(unittest.TestCase):
    def test_valid_cold_boot_manifest_and_sha256(self):
        m = build_facilitator_cold_boot_manifest(
            kit_id="usb-kit-17",
            center_id="ctr-17",
            release_gate_sha256="a" * 64,
            target_device_tier="SMARTPHONE_5G_4GB",
            bundle_files=[
                {"name": "Fractions_v5.html", "size_bytes": 6_737_167},
                {"name": "teas_content.db.gz", "size_bytes": 1_200_000},
            ],
        )
        self.assertTrue(m["ok"])
        self.assertEqual(m["manifest_id"], "CBKIT-CTR-17-USB-KIT-17")
        self.assertEqual(m["file_count"], 2)
        self.assertEqual(m["total_bytes"], 7_937_167)
        self.assertTrue(verify_facilitator_cold_boot_manifest(m))

        tampered = dict(m)
        tampered["file_count"] = 99
        self.assertFalse(verify_facilitator_cold_boot_manifest(tampered))

    def test_rejects_oversized_or_invalid_tier(self):
        bad_tier = build_facilitator_cold_boot_manifest(
            "USB-1", "CTR-17", "a" * 64, "OLD_2G_PHONE", [{"name": "a.html", "size_bytes": 100}]
        )
        self.assertFalse(bad_tier["ok"])
        self.assertEqual(bad_tier["error"], "INVALID_COLD_BOOT_KIT_INPUT")

        bad_sz = build_facilitator_cold_boot_manifest(
            "USB-1", "CTR-17", "a" * 64, "RURAL_LAPTOP_4GB", [{"name": "huge.html", "size_bytes": 25_000_000}]
        )
        self.assertFalse(bad_sz["ok"])
        self.assertEqual(bad_sz["error"], "BUNDLE_FILE_EXCEEDS_20_MIB_CAP")


if __name__ == "__main__":
    unittest.main()
