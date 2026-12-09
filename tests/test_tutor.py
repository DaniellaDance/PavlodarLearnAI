import unittest
from app import parse_arithmetic, tutor

class TutorTests(unittest.TestCase):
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
        self.assertEqual(tutor({"task":"25 + 17", "answer":"42"})["status"], "correct")

    def test_wrong_answer(self):
        self.assertEqual(tutor({"task":"25 + 17", "answer":"41"})["status"], "incorrect")

    def test_kazakh_language(self):
        self.assertIn("Дұрыс", tutor({"language":"kk","task":"2 + 2","answer":"4"})["message"])

if __name__ == "__main__":
    unittest.main()
