import unittest
from pathlib import Path

from src.aasha.orchestrator.hachi_og_bridge import (
    get_og_node_detail,
    load_og_skill_index,
)

_REPO_ROOT = Path(__file__).resolve().parents[1]
_CANDIDATE_SKILLS_DIRS = (
    _REPO_ROOT / "vendor_cache" / "hachi" / "hachi-main" / "src" / "hachi" / "default_skills",
    _REPO_ROOT / "packages" / "hachi" / "src" / "hachi" / "default_skills",
)
HACHI_SKILLS_DIR = next(
    (d for d in _CANDIDATE_SKILLS_DIRS if (d / "brain.og").exists()),
    _CANDIDATE_SKILLS_DIRS[-1],
)


class TestHachiOgBridge(unittest.TestCase):
    def test_loads_brain_og_index_and_fetches_single_node(self) -> None:
        brain_og = HACHI_SKILLS_DIR / "brain.og"
        idx = load_og_skill_index(brain_og)
        self.assertTrue(idx["ok"])
        self.assertEqual(idx["node_count"], 7)
        self.assertTrue(len(idx["index_prompt"]) > 0)

        first_id = idx["node_ids"][0]
        detail = get_og_node_detail(brain_og, first_id)
        self.assertTrue(detail["ok"])
        self.assertEqual(detail["id"], first_id)

    def test_missing_node_returns_error(self) -> None:
        brain_og = HACHI_SKILLS_DIR / "brain.og"
        missing = get_og_node_detail(brain_og, "NON_EXISTENT_NODE")
        self.assertFalse(missing["ok"])
        self.assertEqual(missing["error"], "OG_NODE_NOT_FOUND")


if __name__ == "__main__":
    unittest.main()
