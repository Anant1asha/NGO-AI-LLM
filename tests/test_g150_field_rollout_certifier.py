import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aasha.orchestrator.g150_field_rollout_certifier import (
    certify_district_field_rollout,
    verify_district_field_rollout,
)


class TestG150FieldRolloutCertifier(unittest.TestCase):
    def test_valid_rollout_cert_and_tamper_detection(self):
        doc = certify_district_field_rollout(
            district_id="dist-gbn-20",
            release_tag="mvp-2026-12-31-rc1",
            signoffs=[
                {"center_id": "CTR-20A", "signoff_sha256": "a" * 64},
                {"center_id": "CTR-20B", "signoff_sha256": "b" * 64},
            ],
        )
        self.assertTrue(doc["ok"])
        self.assertEqual(doc["centre_count"], 2)
        self.assertEqual(doc["signoff_count"], 2)
        self.assertEqual(doc["rollout_status"], "DISTRICT_ROLLOUT_CERTIFIED")
        self.assertTrue(verify_district_field_rollout(doc))

        tampered = dict(doc)
        tampered["centre_count"] = 99
        self.assertFalse(verify_district_field_rollout(tampered))

    def test_rejects_invalid_inputs(self):
        bad = certify_district_field_rollout("", "RC1", [])
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "INVALID_FIELD_ROLLOUT_INPUT")


if __name__ == "__main__":
    unittest.main()
