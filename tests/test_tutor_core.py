import json
import unittest

from app.tutor import TutorAnswer, guard_hcl_diprotic_mixup, parse_answer, reference_json


class TutorContractTests(unittest.TestCase):
    def test_accepts_two_to_four_hint_steps(self):
        for count in (2, 3, 4):
            raw = json.dumps({
                "diagnosis": "Проверь знак производной.",
                "hint_steps": [f"Шаг {i}" for i in range(count)],
                "check_question": "Как проверить результат?",
            })
            answer = parse_answer(raw)
            self.assertIsNotNone(answer)
            self.assertEqual(len(answer.hint_steps), count)

    def test_rejects_one_or_five_hint_steps(self):
        for count in (1, 5):
            raw = json.dumps({
                "diagnosis": "Проверь вычисление.",
                "hint_steps": [f"Шаг {i}" for i in range(count)],
                "check_question": "Как проверить?",
            })
            self.assertIsNone(parse_answer(raw))

    def test_requires_all_contract_fields(self):
        self.assertIsNone(parse_answer(json.dumps({
            "diagnosis": "Ошибка.", "hint_steps": ["Шаг 1", "Шаг 2"]
        })))
        self.assertIsNone(parse_answer(json.dumps({
            "diagnosis": "", "hint_steps": ["Шаг 1", "Шаг 2"],
            "check_question": "Как проверить?"
        })))

    def test_hcl_output_cannot_inherit_sulfuric_acid_chemistry_ru(self):
        row = {"subject": "chemistry", "language": "ru",
               "task": "Раствор HCl разбавили водой в 100 раз."}
        bad = TutorAnswer("Серная кислота двухосновная.",
                          ["H₂SO₄ даёт два иона H⁺.", "Найди pH."],
                          "Сколько ионов даёт H₂SO₄?")
        safe = guard_hcl_diprotic_mixup(bad, row)
        self.assertIn("разбавление", safe.diagnosis)
        self.assertNotIn("H₂SO₄", " ".join([safe.diagnosis, *safe.hint_steps, safe.check_question]))
        self.assertEqual(len(safe.hint_steps), 3)

    def test_hcl_output_cannot_inherit_sulfuric_acid_chemistry_kk(self):
        row = {"subject": "chemistry", "language": "kk",
               "task": "HCl ерітіндісін 10 есе сұйылтты."}
        bad = TutorAnswer("Күкірт қышқылы екі негізді.",
                          ["H₂SO₄ екі H⁺ береді.", "pH тап."],
                          "Қанша H⁺?")
        safe = guard_hcl_diprotic_mixup(bad, row)
        self.assertIn("сұйылтуды", safe.diagnosis)
        self.assertNotIn("H₂SO₄", " ".join([safe.diagnosis, *safe.hint_steps, safe.check_question]))

    def test_hcl_guard_does_not_rewrite_correct_hcl_explanation(self):
        row = {"subject": "chemistry", "language": "ru",
               "task": "Найдите pH раствора HCl."}
        good = TutorAnswer("Проверь концентрацию H⁺.",
                           ["Найди концентрацию.", "Примени формулу pH."],
                           "Как меняется pH?")
        self.assertIs(guard_hcl_diprotic_mixup(good, row), good)

    def test_reference_training_target_is_capped_at_four_steps(self):
        row = {
            "ref_diagnosis": "Проверь ход решения.",
            "ref_hints": "a | b | c | d | e | f",
            "ref_check": "Почему?",
        }
        target = json.loads(reference_json(row))
        self.assertEqual(len(target["hint_steps"]), 4)

    def test_absolute_value_bars_are_not_treated_as_hint_separators(self):
        row = {
            "ref_diagnosis": "Проверь свойство модуля.",
            "ref_hints": "Модуль степени: |zⁿ| = |z|ⁿ | Найди модуль основания | Возведи его в степень",
            "ref_check": "Как вычислить модуль комплексного числа?",
        }
        target = json.loads(reference_json(row))
        self.assertEqual(len(target["hint_steps"]), 3)
        self.assertIn("|zⁿ| = |z|ⁿ", target["hint_steps"][0])


if __name__ == "__main__":
    unittest.main()
