import json
import unittest

from app.tutor import parse_answer, reference_json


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
