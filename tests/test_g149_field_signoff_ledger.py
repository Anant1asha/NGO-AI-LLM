import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aasha.orchestrator.g149_field_signoff_ledger import (
    issue_field_deployment_signoff,
    verify_field_deployment_signoff,
)


class TestG149FieldSignoffLedger(unittest.TestCase):
    def test_valid_signoff_and_tamper_detection(self):
        doc = issue_field_deployment_signoff(
            facilitator_id="fac-19",
            center_id="ctr-19",
            kit_id="usb-kit-19",
            release_gate_sha256="a" * 64,
            cold_boot_manifest_sha256="b" * 64,
            self_check_sha256="c" * 64,
        )
        self.assertTrue(doc["ok"])
        self.assertEqual(doc["signoff_id"], "FSO-CTR-19-USB-KIT-19-FAC-19")
        self.assertEqual(doc["deployment_status"], "FIELD_READY_SIGNED_OFF")
        self.assertEqual(doc["chained_stages"], ["G146", "G147", "G148", "G149"])
        self.assertTrue(verify_field_deployment_signoff(doc))

        tampered = dict(doc)
        tampered["facilitator_id"] = "OTHER"
        self.assertFalse(verify_field_deployment_signoff(tampered))

    def test_rejects_invalid_inputs(self):
        bad = issue_field_deployment_signoff("", "CTR-19", "USB-1", "short", "b" * 64, "c" * 64)
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "INVALID_FIELD_SIGNOFF_INPUT")


if __name__ == "__main__":
    unittest.main()
