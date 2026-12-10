import unittest

from bench.evaluate_arman import language_ok, reference_alignment, summarize


class ArmanEvaluationTests(unittest.TestCase):
    def test_language_detector_distinguishes_russian_and_kazakh(self):
        self.assertTrue(language_ok("Проверь знак и единицы измерения.", "ru"))
        self.assertTrue(language_ok("Өлшем бірліктерін қайта тексер.", "kk"))
        self.assertFalse(language_ok("Check the formula and units.", "ru"))
        self.assertFalse(language_ok("Проверь формулу и единицы.", "kk"))

    def test_reference_alignment_is_zero_without_shared_content(self):
        class Answer:
            diagnosis = "Совсем другая тема"
            hint_steps = ["Построй таблицу"]
        row = {"ref_diagnosis": "Проверь производную сложной функции",
               "ref_hints": "Правило цепочки | Найди внутреннюю производную"}
        self.assertEqual(reference_alignment(Answer(), row), 0.0)

    def test_reference_alignment_is_bounded(self):
        class Answer:
            diagnosis = "Проверь производную сложной функции"
            hint_steps = ["Примени правило цепочки"]
        row = {"ref_diagnosis": "Проверь производную сложной функции",
               "ref_hints": "Примени правило цепочки"}
        score = reference_alignment(Answer(), row)
        self.assertGreater(score, 0)
        self.assertLessEqual(score, 1)

    def test_summary_always_reports_all_eight_groups(self):
        row = {
            "subject": "math", "language": "ru", "student_answer": "1",
            "correct_answer": "2",
        }
        results = [{
            "row": row, "json_ok": True, "contract_ok": True, "steps_ok": True,
            "language_ok": True, "leak": False, "reference_alignment": 0.5,
            "latency": 1.0,
        }]
        summary = summarize(results)
        self.assertEqual(len(summary), 8)
        self.assertEqual(summary["math/ru"]["records"], 1)
        self.assertEqual(summary["physics/kk"]["records"], 0)


if __name__ == "__main__":
    unittest.main()
