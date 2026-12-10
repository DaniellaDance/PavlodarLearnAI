import unittest

from app.leak import is_same_answer, leaks_answer
from app.tutor import RuleBackend, Tutor, TutorAnswer, parse_answer, remove_leaks


class HackathonTutorTests(unittest.TestCase):
    def test_rule_backend_returns_required_fields_in_russian(self):
        row = {"language": "ru", "student_answer": "5", "correct_answer": "6"}
        parsed = parse_answer(RuleBackend().generate(row, []))
        self.assertIsNotNone(parsed)
        self.assertTrue(parsed.diagnosis)
        self.assertGreaterEqual(len(parsed.hint_steps), 2)
        self.assertLessEqual(len(parsed.hint_steps), 4)
        self.assertTrue(parsed.check_question)

    def test_rule_backend_returns_kazakh_for_kazakh_record(self):
        row = {"language": "kk", "student_answer": "5", "correct_answer": "6"}
        parsed = parse_answer(RuleBackend().generate(row, []))
        self.assertIsNotNone(parsed)
        self.assertIn("қ", parsed.diagnosis.lower())

    def test_answer_normalization_handles_fraction(self):
        self.assertTrue(is_same_answer("0.5", "1/2"))

    def test_numeric_answer_leak_is_detected(self):
        self.assertTrue(leaks_answer("Итог равен 378.", "378", "Найдите сумму ряда."))

    def test_wrong_answer_is_filtered(self):
        row = {"student_answer": "5", "correct_answer": "6", "task": "2 + 4"}
        cleaned = remove_leaks(TutorAnswer("Ответ 6.", ["Проверь число 6."], "Что равно 6?"), row)
        self.assertTrue(cleaned.diagnosis)
        self.assertEqual(len(cleaned.hint_steps), 2)
        self.assertTrue(cleaned.check_question)
        self.assertFalse(leaks_answer(cleaned.text(), "6", "2 + 4"))

    def test_fewshot_contains_both_languages(self):
        tutor = Tutor(backend="rule", fewshot_k=2)
        self.assertEqual({row["language"] for row in tutor.fewshot}, {"ru", "kk"})

    def test_fewshot_covers_chemistry_in_both_languages(self):
        tutor = Tutor(backend="rule", fewshot_k=8)
        chemistry = [row for row in tutor.fewshot if row["subject"] == "chemistry"]
        self.assertEqual({row["language"] for row in chemistry}, {"ru", "kk"})

    def test_messages_prioritize_same_subject_and_language_examples(self):
        from app.tutor import build_messages

        examples = [
            {"subject": "math", "language": "ru", "task": "math", "correct_answer": "1", "student_answer": "0", "ref_diagnosis": "d", "ref_hints": "h1 | h2", "ref_check": "q"},
            {"subject": "chemistry", "language": "kk", "task": "chem", "correct_answer": "1", "student_answer": "0", "ref_diagnosis": "d", "ref_hints": "h1 | h2", "ref_check": "q"},
        ]
        row = {"subject": "chemistry", "language": "kk", "task": "target", "correct_answer": "2", "student_answer": "0"}
        messages = build_messages(row, examples)
        self.assertIn("Задача: chem", messages[1]["content"])

    def test_messages_prioritize_exact_chemistry_error_type(self):
        from app.tutor import build_messages

        generic = {"subject": "chemistry", "language": "kk", "topic": "pH", "error_type": "ph_diprotic", "task": "H₂SO₄", "correct_answer": "1", "student_answer": "0", "ref_diagnosis": "wrong acid", "ref_hints": "h1 | h2", "ref_check": "q"}
        matched = {"subject": "chemistry", "language": "kk", "topic": "pH", "error_type": "ph_dilution", "task": "HCl dilution", "correct_answer": "1", "student_answer": "0", "ref_diagnosis": "dilution", "ref_hints": "h1 | h2", "ref_check": "q"}
        row = {"subject": "chemistry", "language": "kk", "topic": "pH", "error_type": "ph_dilution", "task": "HCl", "correct_answer": "2", "student_answer": "0"}
        messages = build_messages(row, [generic, matched])
        self.assertIn("Задача: HCl dilution", messages[1]["content"])

    def test_malformed_model_output_is_rejected(self):
        self.assertIsNone(parse_answer("not json"))

    def test_tutor_returns_kazakh_fallback_when_model_json_is_malformed(self):
        tutor = Tutor(backend="rule", fewshot_k=0)

        class BrokenBackend:
            def generate(self, row, fewshot):
                return "not json"

        tutor.backend = BrokenBackend()
        row = {
            "id": "chemistry-kk",
            "subject": "chemistry",
            "language": "kk",
            "task": "HCl ерітіндісін сұйылту.",
            "correct_answer": "3,3",
            "student_answer": "1,3",
        }
        answer, raw = tutor.answer(row)
        self.assertEqual(raw, "not json")
        self.assertIsNotNone(answer)
        self.assertTrue(answer.diagnosis)
        self.assertEqual(len(answer.hint_steps), 2)
        self.assertTrue(answer.check_question)
        self.assertIn("жауабыңда", answer.diagnosis.lower())
        self.assertFalse(leaks_answer(answer.text(), row["correct_answer"], row["task"]))


if __name__ == "__main__":
    unittest.main()
