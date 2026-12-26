import unittest
from src.aasha.orchestrator.book_to_html_compiler import _count_source_exercises


class TestCountSourceExercises(unittest.TestCase):
    def test_numbered_and_hindi_exercises(self):
        sample = "Exercise 1.1 Solve\n1. Find 3/4 of 20.\nप्रश्न 2. उत्तर लिखिए।\nNarrative paragraph line."
        self.assertEqual(_count_source_exercises(sample), 3)

    def test_ncert_primary_activity_headings(self):
        # Mirrors bejm109.pdf (Class 2 Joyful Mathematics) which previously returned 0
        sample = (
            "Summer comes with mangoes.\n"
            "Match the seasons with their names and festivals.\n"
            "Project Work\n"
            "Match the activity with the duration of time it requires to\n"
            "Let us Do\n"
            "Let us Do\n"
        )
        self.assertEqual(_count_source_exercises(sample), 5)

    def test_empty_returns_zero(self):
        self.assertEqual(_count_source_exercises(""), 0)


if __name__ == "__main__":
    unittest.main()
