import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from scripts.build_unified_asset_db import build_unified_asset_db
from scripts.export_unified_blueprint import (
    build_seed_concepts,
    classify_license_tier,
    export_blueprint,
    validate_concept_record,
)


class TestUnifiedBlueprint(unittest.TestCase):
    def test_license_tier_classification_is_conservative(self):
        self.assertEqual(classify_license_tier("MIT"), "TIER_1_COMMERCIAL_SAFE")
        self.assertEqual(classify_license_tier("Apache-2.0"), "TIER_1_COMMERCIAL_SAFE")
        self.assertEqual(classify_license_tier("CC0-1.0"), "TIER_1_COMMERCIAL_SAFE")
        self.assertEqual(classify_license_tier("MIT OR LGPL-3.0-only"), "TIER_1_COMMERCIAL_SAFE")
        self.assertEqual(classify_license_tier("CC-BY-NC-4.0 / GPL"), "TIER_2_COPYLEFT_ISOLATED")
        self.assertEqual(classify_license_tier("CC-BY-NC-4.0", title="PhET Circuits"), "TIER_2_NGO_NONCOMMERCIAL")
        self.assertEqual(classify_license_tier("NOASSERTION"), "TIER_3_PRIVATE_REFERENCE_ONLY")
        self.assertEqual(classify_license_tier(""), "TIER_3_PRIVATE_REFERENCE_ONLY")
        self.assertEqual(classify_license_tier("MIT", asset_type="pilot_book", title="NCERT fegp101.pdf"), "TIER_3_PRIVATE_REFERENCE_ONLY")

    def test_track_and_concept_id_validation(self):
        for c in build_seed_concepts():
            self.assertEqual(validate_concept_record(c), [])

        # Mixed school/vocational must fail
        bad = {
            "concept_id": "IN.SCH.NCERT.G09.AGRI.CH01",
            "track": "vocational",
            "framework": "NCVET-NSQF",
            "license_tier": "TIER_1_COMMERCIAL_SAFE",
            "publisher": "PSSCIVE-NCERT",
            "vocational_meta": {
                "sector": "Agriculture",
                "qp_code": "AGR/Q0101",
                "nos_code": "AGR/N0102",
                "nsqf_level": 3.0,
                "notional_hours": 30,
            },
        }
        errs = validate_concept_record(bad)
        self.assertTrue(any("VOCATIONAL_PREFIX_VIOLATION" in e for e in errs))

    def test_export_blueprint_matches_unified_db_count(self):
        repo_root = Path(__file__).resolve().parents[1]
        src_db = repo_root / ".local" / "aasha_unified_assets.db"
        created_tmp_db = False
        with tempfile.TemporaryDirectory() as td:
            out_dir = Path(td) / "bp"
            if not src_db.exists():
                build_unified_asset_db(
                    repo_root=repo_root,
                    db_path=src_db,
                    receipt_path=Path(td) / "unified_asset_db_receipt.json",
                )
                created_tmp_db = True
            try:
                receipt = export_blueprint(repo_root, out_dir)
            finally:
                if created_tmp_db and src_db.exists():
                    src_db.unlink()
            self.assertEqual(receipt["private_pdfs_included"], 0)
            self.assertGreaterEqual(receipt["total_assets_exported"], 80)

            cat_db = out_dir / "00_catalog" / "aasha_catalog.sqlite"
            self.assertTrue(cat_db.exists())
            conn = sqlite3.connect(str(cat_db))
            n_assets = conn.execute("SELECT COUNT(*) FROM assets").fetchone()[0]
            n_fts = conn.execute("SELECT COUNT(*) FROM assets_fts").fetchone()[0]
            conn.close()
            self.assertEqual(n_assets, receipt["total_assets_exported"])
            self.assertEqual(n_fts, receipt["total_assets_exported"])

            schema_path = repo_root / "schemas" / "aasha_unified_blueprint_v1.schema.json"
            schema = json.loads(schema_path.read_text(encoding="utf-8"))
            self.assertEqual(schema["properties"]["track"]["enum"], ["school", "vocational"])


if __name__ == "__main__":
    unittest.main()
