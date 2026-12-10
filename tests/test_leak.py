import unittest

from app.leak import leaks_answer
from app.tutor import TutorAnswer, remove_leaks


class AnswerLeakTests(unittest.TestCase):
    def test_detects_numeric_answer_not_in_task(self):
        self.assertTrue(leaks_answer("Ответ равен 42.", "42", "Вычислите 6 × 7."))

    def test_does_not_flag_single_repetition_of_given_value(self):
        self.assertFalse(leaks_answer("Используй массу 4 кг.", "4", "Тело массой 4 кг движется."))

    def test_flags_answer_repeated_beyond_given_value(self):
        self.assertTrue(leaks_answer(
            "Используй массу 4 кг; итоговое значение — 4.",
            "4",
            "Тело массой 4 кг движется.",
        ))

    def test_detects_one_component_of_multi_root_answer(self):
        self.assertTrue(leaks_answer("Один из корней равен 9.", "4; 9", "Решите квадратное уравнение."))

    def test_detects_interval_endpoint(self):
        self.assertTrue(leaks_answer("Верхняя граница — 28.", "(−4; 28)", "Решите неравенство."))

    def test_does_not_flag_repeated_domain_boundary_as_full_interval_leak(self):
        self.assertFalse(leaks_answer(
            "ОДЗ: аргумент больше нуля; при основании меньше 1 логарифм убывает.",
            "(1; 17)",
            "Решите неравенство: log₀,₅(x − 1) > −4.",
        ))

    def test_detects_all_components_even_if_they_appear_in_task(self):
        self.assertTrue(leaks_answer(
            "Корни уравнения — 4 и 9.",
            "4; 9",
            "Решите уравнение с коэффициентами 4 и 9.",
        ))

    def test_detects_rounded_fraction(self):
        self.assertTrue(leaks_answer("Получается примерно 0,583.", "7/12", "Найдите дробь."))

    def test_detects_text_answer(self):
        self.assertTrue(leaks_answer("Ответ: Париж.", "Париж", "Назовите столицу Франции."))

    def test_leak_filter_returns_safe_kazakh_fallback_instead_of_empty_answer(self):
        answer = TutorAnswer(
            "pH = 3,3.",
            ["Значение равно 3,3.", "Используй формулу pH."],
            "Чему равен pH?",
        )
        cleaned = remove_leaks(answer, {
            "language": "kk",
            "correct_answer": "3,3",
            "student_answer": "1,3",
            "task": "Ерітіндідегі HCl концентрациясы 0,05 моль/л. 100 есе сұйылтылды.",
        })
        self.assertTrue(cleaned.diagnosis)
        self.assertEqual(len(cleaned.hint_steps), 2)
        self.assertTrue(cleaned.check_question)
        self.assertFalse(leaks_answer(cleaned.text(), "3,3", "Ерітіндідегі HCl концентрациясы 0,05 моль/л. 100 есе сұйылтылды."))



if __name__ == "__main__":
    unittest.main()
