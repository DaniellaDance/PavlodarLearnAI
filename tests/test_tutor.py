import importlib.util
import unittest
from pathlib import Path

# The hackathon core lives in the app/ package. Load the previous MVP explicitly.
LEGACY_PATH = Path(__file__).resolve().parents[1] / "app.py"
SPEC = importlib.util.spec_from_file_location("pavlodar_legacy_mvp", LEGACY_PATH)
LEGACY = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(LEGACY)

parse_arithmetic = LEGACY.parse_arithmetic
tutor = LEGACY.tutor


class LegacyTutorTests(unittest.TestCase):
    def test_addition(self):
        self.assertEqual(parse_arithmetic("25 + 17"), 42)

    def test_subtraction(self):
        self.assertEqual(parse_arithmetic("50 - 8"), 42)

    def test_multiplication(self):
        self.assertEqual(parse_arithmetic("6 * 7"), 42)

    def test_division(self):
        self.assertEqual(parse_arithmetic("84 / 2"), 42)

    def test_division_by_zero_is_unsupported(self):
        self.assertIsNone(parse_arithmetic("10 / 0"))

    def test_correct_answer(self):
        self.assertEqual(tutor({"task": "25 + 17", "answer": "42"})["status"], "correct")

    def test_wrong_answer(self):
        self.assertEqual(tutor({"task": "25 + 17", "answer": "41"})["status"], "incorrect")

    def test_kazakh_language(self):
        self.assertIn("Дұрыс", tutor({"language": "kk", "task": "2 + 2", "answer": "4"})["message"])

    def test_wrong_answer_does_not_reveal_solution(self):
        result = tutor({"task": "25 + 17", "answer": "41"})
        self.assertEqual(result["status"], "incorrect")
        self.assertNotIn("42", result["hint"])

    def test_correct_answer_has_useful_feedback(self):
        result = tutor({"task": "25 + 17", "answer": "42"})
        self.assertEqual(result["status"], "correct")
        self.assertTrue(result["hint"])
        self.assertNotIn("42", result["hint"])

    def test_localhost_boundary(self):
        self.assertEqual(LEGACY.HOST, "127.0.0.1")


if __name__ == "__main__":
    unittest.main()
