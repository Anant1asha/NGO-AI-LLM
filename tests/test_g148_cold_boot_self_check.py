import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aasha.orchestrator.g148_cold_boot_self_check import (
    run_cold_boot_device_self_check,
    verify_cold_boot_self_check,
)


class TestG148ColdBootSelfCheck(unittest.TestCase):
    def test_valid_self_check_and_sha256(self):
        rcpt = run_cold_boot_device_self_check(
            kit_id="usb-kit-18",
            center_id="ctr-18",
            cold_boot_manifest_sha256="a" * 64,
            ram_mb=4096,
            sqlite_ok=True,
            sw_precache_ok=True,
        )
        self.assertTrue(rcpt["ok"])
        self.assertEqual(rcpt["check_id"], "CBSCHK-CTR-18-USB-KIT-18")
        self.assertEqual(rcpt["check_status"], "COLD_BOOT_HEALTHY")
        self.assertTrue(verify_cold_boot_self_check(rcpt))

        tampered = dict(rcpt)
        tampered["ram_mb"] = 8192
        self.assertFalse(verify_cold_boot_self_check(tampered))

    def test_rejects_low_ram_or_failed_probes(self):
        low = run_cold_boot_device_self_check("USB-1", "CTR-18", "a" * 64, 2048, True, True)
        self.assertFalse(low["ok"])
        self.assertEqual(low["error"], "DEVICE_SELF_CHECK_FAILED")

        bad = run_cold_boot_device_self_check("", "CTR-18", "short", 4096, True, True)
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "INVALID_COLD_BOOT_SELF_CHECK_INPUT")


if __name__ == "__main__":
    unittest.main()
