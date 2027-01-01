import copy
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

from validate_qlora_dataset import validate_file, validate_record


def _base_hint():
    return {
        "example_id": "TEST_HINT_0001",
        "schema_version": "aasha.qlora.4task.v1",
        "task": "non_leaking_hint",
        "split": "train",
        "review_status": "PENDING_REVIEW",
        "eval_only": False,
        "provenance": {
            "board": "NCERT",
            "grade": 6,
            "subject": "Mathematics",
            "source_pdf": "fegp101.pdf",
            "source_page": 4,
            "source_type": "textbook_canonical",
        },
        "instruction": "Write a non-leaking hint for this fraction problem.",
        "input": {
            "question": "Find 3/4 of 20.",
            "expected_answer": "15",
            "hint_level": 1,
            "forbidden_spoiler_tokens": ["fifteen"],
        },
        "target": {
            "hint_text": "Split the whole into equal parts using the denominator first.",
            "misconception_addressed": "divides_by_numerator_instead_of_denominator",
        },
    }


class TestValidateQloraDataset(unittest.TestCase):
    def test_seed_dataset_passes(self):
        seed = REPO_ROOT / "data" / "train" / "aasha_qlora_4task_seed_v1.jsonl"
        db = REPO_ROOT / ".local" / "aasha_unified_assets.db"
        receipt = validate_file(seed, db_path=db if db.exists() else None)
        self.assertEqual(receipt["status"], "PASS", msg=receipt["errors"])
        self.assertEqual(receipt["total_rows"], 4)
        self.assertEqual(receipt["valid_rows"], 4)
        self.assertEqual(
            receipt["by_task"],
            {
                "lle_bilingual_adaptation": 1,
                "non_leaking_hint": 1,
                "tln_extraction": 1,
                "widget_routing": 1,
            },
        )

    def test_catches_hint_spoiler_leak(self):
        rec = _base_hint()
        rec["target"]["hint_text"] = "You should end up with 15 counters."
        errs, _ = validate_record(rec, 1, set(), {"AVR-P302"}, set())
        self.assertTrue(any("HINT_SPOILER_LEAK" in e for e in errs))

    def test_catches_external_url(self):
        rec = _base_hint()
        rec["target"]["hint_text"] = "Watch https://cdn.example.com/frac.mp4 first."
        errs, _ = validate_record(rec, 1, set(), {"AVR-P302"}, set())
        self.assertTrue(any("EXTERNAL_URL_FORBIDDEN" in e for e in errs))

    def test_catches_missing_devanagari(self):
        rec = _base_hint()
        rec["task"] = "lle_bilingual_adaptation"
        rec["input"] = {"english_text": "Water evaporates at 100 C.", "key_terms": ["evaporation"]}
        rec["target"] = {"english_simple": "Water turns to gas at 100 C.", "hindi_devanagari": "Paani garam hota hai", "glossary": [{"en": "water", "hi": "paani"}]}
        errs, _ = validate_record(rec, 1, set(), set(), set())
        self.assertTrue(any("MISSING_DEVANAGARI_HI" in e for e in errs))

    def test_catches_blocked_phet_target(self):
        rec = _base_hint()
        rec["task"] = "widget_routing"
        rec["input"] = {"concept": "Circuits", "question_or_objective": "Build a circuit"}
        rec["target"] = {"widget_id": "REF-SIM-PHET", "modality": "sim", "rationale": "Use PhET circuit sim directly."}
        errs, _ = validate_record(rec, 1, set(), {"AVR-P314"}, {"REF-SIM-PHET"})
        self.assertTrue(any("BLOCKED_WIDGET_TARGET" in e for e in errs))

    def test_catches_exercise_count_exceeds_contract(self):
        rec = _base_hint()
        rec["task"] = "tln_extraction"
        rec["input"] = {"raw_excerpt": "Q1. Add 1+2. Q2. Add 2+3.", "source_exercise_count": 2}
        rec["target"] = {"tln_nodes": [{"node_id": "ADD"}], "prerequisites": [], "contract_exercise_count": 1}
        errs, _ = validate_record(rec, 1, set(), set(), set())
        self.assertTrue(any("EXERCISE_COUNT_EXCEEDS_CONTRACT" in e for e in errs))

    def test_catches_eval_only_and_duplicate_id(self):
        rec = _base_hint()
        rec["eval_only"] = True
        seen = {"TEST_HINT_0001"}
        errs, _ = validate_record(copy.deepcopy(rec), 2, seen, set(), set())
        self.assertTrue(any("EVAL_ONLY_CONTAMINATION" in e for e in errs))
        self.assertTrue(any("DUPLICATE_EXAMPLE_ID" in e for e in errs))


if __name__ == "__main__":
    unittest.main()
