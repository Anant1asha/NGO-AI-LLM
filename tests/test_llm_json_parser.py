import unittest
from src.aasha.orchestrator.book_to_html_compiler import _parse_llm_json_object


class TestLlmJsonParser(unittest.TestCase):
    def test_valid_and_fenced_json(self):
        raw = '```json\n{"summary_en": "Patterns", "qa_items": []}\n```'
        obj, err = _parse_llm_json_object(raw)
        self.assertEqual(err, "")
        self.assertEqual(obj["summary_en"], "Patterns")

    def test_repairs_trailing_comma(self):
        raw = '{"summary_en": "Patterns", "study_sections": [{"title_en": "Intro",}],}'
        obj, err = _parse_llm_json_object(raw)
        self.assertEqual(err, "")
        self.assertEqual(obj["study_sections"][0]["title_en"], "Intro")

    def test_repairs_missing_interline_comma(self):
        # Mirrors Kaggle v19 FEGP101 JSONDecodeError: Expecting ',' delimiter between lines
        raw = (
            '{\n'
            '  "summary_en": "Mathematics involves patterns."\n'
            '  "summary_hi": "गणित में पैटर्न होते हैं।"\n'
            '  "qa_items": [\n'
            '    {"en": "Q1"}\n'
            '    {"en": "Q2"}\n'
            '  ]\n'
            '}'
        )
        obj, err = _parse_llm_json_object(raw)
        self.assertEqual(err, "")
        self.assertEqual(obj["summary_en"], "Mathematics involves patterns.")
        self.assertEqual(len(obj["qa_items"]), 2)

    def test_fails_closed_with_context_on_truncated_json(self):
        raw = '{"summary_en": "Cut off mid-sentence'
        obj, err = _parse_llm_json_object(raw)
        self.assertIsNone(obj)
        self.assertIn("JSONDecodeError", err)
        self.assertIn("near=", err)


if __name__ == "__main__":
    unittest.main()
