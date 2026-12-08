import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from aasha.orchestrator.g139_hachi_skill_tree_indexer import (
    build_hachi_skill_tree_index,
    verify_hachi_skill_tree_index,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
_OG_CANDIDATE_DIRS = (
    REPO_ROOT / "vendor_cache" / "hachi" / "hachi-main",
    REPO_ROOT / "packages" / "hachi" / "tests" / "fixtures",
    REPO_ROOT / "packages" / "hachi" / "spec" / "conformance" / "fixtures",
    REPO_ROOT / "packages" / "hachi" / "src" / "hachi" / "default_skills",
)
SAMPLE_OG = next(
    (og for d in _OG_CANDIDATE_DIRS if d.exists() for og in d.rglob("*.og")),
    None,
)


class TestG139HachiSkillTreeIndexer(unittest.TestCase):
    def test_valid_og_skill_tree_index_and_sha256(self):
        self.assertIsNotNone(
            SAMPLE_OG,
            "Expected at least one .og file in "
            + ", ".join(str(d.relative_to(REPO_ROOT)) for d in _OG_CANDIDATE_DIRS),
        )
        doc = build_hachi_skill_tree_index("og-math-01", SAMPLE_OG)
        self.assertTrue(doc["ok"])
        self.assertEqual(doc["graph_id"], "OG-MATH-01")
        self.assertGreaterEqual(doc["node_count"], 1)
        self.assertTrue(verify_hachi_skill_tree_index(doc))

        tampered = dict(doc)
        tampered["node_count"] = 999
        self.assertFalse(verify_hachi_skill_tree_index(tampered))

    def test_rejects_missing_og_or_empty_graph_id(self):
        bad = build_hachi_skill_tree_index("", "/nonexistent/path.og")
        self.assertFalse(bad["ok"])
        self.assertEqual(bad["error"], "INVALID_HACHI_OG_INDEX_INPUT")


if __name__ == "__main__":
    unittest.main()
