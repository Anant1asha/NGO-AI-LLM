"""Unit tests for Phase G45: Offline Teacher Misconception Remediation Worksheet Generator & Hub."""
from __future__ import annotations

import json
import unittest
from pathlib import Path

from src.aasha.orchestrator.phase_g45_teacher_remediation_worksheet_and_cohort_export import (
    run_phase_g45_cycle,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestPhaseG45RemediationWorksheet(unittest.TestCase):
    def test_g45_generates_bilingual_remediation_worksheets_and_certifies_hub(self) -> None:
        manifest = run_phase_g45_cycle(REPO_ROOT)
        ws = manifest["remediation_worksheets"]
        self.assertEqual(ws["total_worksheets"], 12)
        ws_path = REPO_ROOT / ws["rel_path"]
        self.assertTrue(ws_path.exists())

        payload = json.loads(ws_path.read_text(encoding="utf-8"))
        self.assertEqual(payload["total_worksheets"], 12)
        self.assertTrue(payload["zero_external_urls"])
        chapter_ids = {item["chapter_id"] for item in payload["worksheets"]}
        expected_fln = {
            "NCERT-G01-MATH-COUNT",
            "NCERT-G01-HIN-VARNAMALA",
            "NCERT-G03-EVS-WATER",
            "NCERT-G04-MATH-MULTIPLICATION",
            "NCERT-G05-EVS-PLANTS",
        }
        expected_stem = {
            "NCERT-G11-PHY-KINEMATICS",
            "NCERT-G11-MATH-TRIGONOMETRY",
            "NCERT-G12-MATH-CALCULUS",
            "NCERT-G12-CS-ALGORITHMS",
        }
        self.assertTrue(expected_fln.issubset(chapter_ids))
        self.assertTrue(expected_stem.issubset(chapter_ids))

        hub = manifest["html5_hub"]
        self.assertEqual(hub["swarm_state"], "CERTIFIED_CHECKPOINT")
        self.assertEqual(hub["qa_passed"], hub["qa_total"])
        self.assertGreaterEqual(hub["qa_passed"], 28)
        self.assertTrue(hub["under_20mib"])


if __name__ == "__main__":
    unittest.main()
