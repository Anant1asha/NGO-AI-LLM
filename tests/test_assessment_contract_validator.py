import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "Aasha-AI" / "aasha-pipeline-with-master-json" / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from aasha.agents.assessment_agent import AssessmentAgent  # noqa: E402


class DummyLLM:
    def complete(self, system_prompt: str, user_prompt: str):
        return {"assessments": []}


class TestAssessmentContractValidator(unittest.TestCase):
    def setUp(self):
        self.agent = AssessmentAgent(llm=DummyLLM())

    def test_valid_spec_passes_with_zero_errors(self):
        spec = {
            "NODES": [
                {
                    "steps": [
                        {
                            "t": "quiz",
                            "q": {
                                "q": "What is 3/4 + 1/4?",
                                "opts": [
                                    {"t": "1", "c": True, "m": ""},
                                    {"t": "4/8", "c": False, "m": "Added both numerators and denominators directly."},
                                    {"t": "2/4", "c": False, "m": "Subtracted the numerators instead of adding them."},
                                ],
                            },
                        }
                    ]
                }
            ],
            "WE": {
                "we1": {
                    "steps": [
                        {
                            "check": {
                                "q": "Which denominator do we keep?",
                                "opts": [
                                    {"t": "4", "c": True, "m": ""},
                                    {"t": "8", "c": False, "m": "Like fractions keep the same common denominator."},
                                ],
                            }
                        }
                    ],
                    "check": {
                        "q": "Final simplified value?",
                        "opts": [
                            {"t": "1", "c": True, "m": ""},
                            {"t": "0", "c": False, "m": "Four fourths make one whole, not zero."},
                        ],
                    },
                }
            },
        }
        errors = self.agent.validate_assessment_contracts(spec)
        self.assertEqual(errors, [])

    def test_missing_correct_option_fails(self):
        spec = {
            "NODES": [
                {
                    "steps": [
                        {
                            "t": "quiz",
                            "q": {
                                "q": "Pick the prime number",
                                "opts": [
                                    {"t": "4", "c": False, "m": "4 is divisible by 2 so it is composite."},
                                    {"t": "6", "c": False, "m": "6 is divisible by 2 and 3 so it is composite."},
                                ],
                            },
                        }
                    ]
                }
            ]
        }
        errors = self.agent.validate_assessment_contracts(spec)
        self.assertTrue(any("expected exactly 1 correct option" in e for e in errors))

    def test_duplicate_correct_options_fail(self):
        spec = {
            "NODES": [
                {
                    "steps": [
                        {
                            "t": "quiz",
                            "q": {
                                "q": "Pick an even number",
                                "opts": [
                                    {"t": "2", "c": True, "m": ""},
                                    {"t": "4", "c": True, "m": ""},
                                    {"t": "3", "c": False, "m": "3 is odd because it leaves remainder 1 when divided by 2."},
                                ],
                            },
                        }
                    ]
                }
            ]
        }
        errors = self.agent.validate_assessment_contracts(spec)
        self.assertTrue(any("expected exactly 1 correct option" in e and "found 2" in e for e in errors))

    def test_short_or_empty_distractor_misconception_fails(self):
        spec = {
            "WE": {
                "we1": {
                    "steps": [],
                    "check": {
                        "q": "Check step",
                        "opts": [
                            {"t": "5", "c": True, "m": ""},
                            {"t": "6", "c": False, "m": "No"},
                        ],
                    },
                }
            }
        }
        errors = self.agent.validate_assessment_contracts(spec)
        self.assertTrue(any("missing misconception explanation" in e for e in errors))



    def test_compiler_bilingual_qa_contract_and_exercise_count_gate(self):
        from aasha.orchestrator.book_to_html_compiler import (
            _count_source_exercises,
            validate_bilingual_qa_contracts,
        )

        src_text = "Exercise 1: Define force.\nExercise 2: Define pressure.\nExercise 3: Give SI unit."
        self.assertEqual(_count_source_exercises(src_text), 3)

        valid_qa = [
            {
                "id": f"Q{i}",
                "en": f"Question {i}",
                "options_en": ["Correct", "Wrong A", "Wrong B"],
                "correct_index": 0,
                "m_en": ["", "Misconception for Wrong A", "Misconception for Wrong B"],
            }
            for i in range(1, 4)
        ]
        ok_rep = validate_bilingual_qa_contracts(valid_qa, source_exercise_count=3)
        self.assertTrue(ok_rep["passed"])
        self.assertEqual(ok_rep["contract_exercise_count"], 3)

        mismatch_rep = validate_bilingual_qa_contracts(valid_qa[:2], source_exercise_count=3)
        self.assertFalse(mismatch_rep["passed"])
        self.assertTrue(any("SOURCE_EXERCISE_COUNT_MISMATCH" in e for e in mismatch_rep["errors"]))

        bad_key_qa = [
            {
                "id": "Q_BAD",
                "en": "Broken key",
                "options_en": ["A", "B"],
                "m_en": ["", "Valid misconception"],
            }
        ]
        bad_rep = validate_bilingual_qa_contracts(bad_key_qa, source_exercise_count=0)
        self.assertFalse(bad_rep["passed"])
        self.assertTrue(any("correct_index" in e for e in bad_rep["errors"]))

if __name__ == "__main__":
    unittest.main()
