"""Learning-mode contract tests, including a full 100-item x 2-mode dataset pass."""
import unittest
from pathlib import Path
from app.server import load_training_rows
from app.tutor import TutorAnswer, build_messages, remove_leaks, guard_response_language, safe_fallback
from bench.evaluate_modes import language_ok

ROOT = Path(__file__).resolve().parents[1]


class LearningModeTests(unittest.TestCase):
    def test_mode_guidance_is_distinct_and_keeps_hint_contract(self):
        row = {"language":"ru","subject":"math","task":"2+2","correct_answer":"4","student_answer":"5"}
        blitz = build_messages(dict(row, learning_mode="blitz"), [], 0)[0]["content"]
        lecture = build_messages(dict(row, learning_mode="lecture"), [], 0)[0]["content"]
        self.assertIn("РЕЖИМ БЛИЦ", blitz)
        self.assertIn("РЕЖИМ ЛЕКЦИЯ", lecture)
        self.assertNotEqual(blitz, lecture)
        for text in (blitz, lecture):
            self.assertTrue("не сообщай правильный ответ" in text.lower() or "не раскрывай решение" in text.lower())

    def test_wrong_answer_guidance_never_contains_reference_answer(self):
        row = {"language":"ru","subject":"math","task":"Сколько будет 2+2?",
               "correct_answer":"4","student_answer":"5"}
        answer = remove_leaks(TutorAnswer("Проверь шаг.",["Перечитай условие.","Проверь вычисление."],
            "Как проверить результат?"), row)
        self.assertNotIn("4", answer.text())

    def test_russian_response_with_kazakh_letters_uses_safe_fallback(self):
        row = {"language":"ru","subject":"informatics","task":"Переведите число 11₁₆ в десятичную систему.",
               "correct_answer":"17","student_answer":"16"}
        mixed = TutorAnswer(
            "При умножении на последовательные степеніі ты берешь все стени.",
            ["Стени слева — нули, справа — единицы", "Проверь разрядность"],
            "Чему равно 11₁₆ в десятичной системе?"
        )
        guarded = guard_response_language(mixed, row)
        self.assertEqual(guarded.to_dict(), safe_fallback(row).to_dict())
        self.assertNotIn("і", guarded.text().lower())

    def test_language_guard_rejects_english_only_response(self):
        row = {"language":"ru","subject":"math","task":"2 + 2","correct_answer":"4","student_answer":"5"}
        english = TutorAnswer("The answer is incorrect.", ["Check the equation.", "Review each step."],
                              "Which step should you verify?")
        guarded = guard_response_language(english, row)
        self.assertEqual(guarded.to_dict(), safe_fallback(row).to_dict())

    def test_safe_fallback_does_not_call_correct_answer_wrong(self):
        ru = safe_fallback({"language":"ru","subject":"math","task":"2+2",
                            "correct_answer":"4","student_answer":"4"})
        kk = safe_fallback({"language":"kk","subject":"math","task":"2+2",
                            "correct_answer":"4","student_answer":"4"})
        self.assertEqual(ru.diagnosis, "Ответ верный.")
        self.assertEqual(kk.diagnosis, "Жауабың дұрыс.")

    def test_kazakh_response_with_russian_words_uses_kazakh_fallback(self):
        row = {"language":"kk","subject":"math","task":"2 + 2","correct_answer":"4","student_answer":"5"}
        mixed = TutorAnswer(
            "Жауабың қате: проверь решение.",
            ["Есептің шартын қайта оқы.", "Проверь каждый шаг."],
            "Қай қадамда ошибка бар?"
        )
        guarded = guard_response_language(mixed, row)
        self.assertEqual(guarded.to_dict(), safe_fallback(row).to_dict())
        self.assertIn("Жауабыңда қате бар", guarded.diagnosis)

    def test_kazakh_garbled_and_russian_inflections_use_safe_fallback(self):
        row = {"language":"kk","subject":"math","task":"Ықтималдықты табыңыз",
               "correct_answer":"0.3125","student_answer":"0.016"}
        mixed = TutorAnswer(
            "Вынос мыслительного процесса формулаға не включён.",
            ["p/q итерациялық распределённая вероятность", "Сенің мәндерін таптың"],
            "Когда число испытаний 1, қандай жауап шыға ма?"
        )
        guarded = guard_response_language(mixed, row)
        self.assertEqual(guarded.to_dict(), safe_fallback(row).to_dict())

    def test_russian_garbled_domain_terms_use_safe_fallback(self):
        row = {"language":"ru","subject":"physics","task":"Найдите КПД цикла Карно",
               "correct_answer":"0.7","student_answer":"0.5"}
        mixed = TutorAnswer(
            "Ты подставил температуры в формулу Цепочки.",
            ["Переведи результат в кельвины.", "Умножь на 5/9."],
            "Что изменится в формуле?"
        )
        guarded = guard_response_language(mixed, row)
        self.assertEqual(guarded.to_dict(), safe_fallback(row).to_dict())

    def test_benchmark_language_gate_rejects_wrong_script(self):
        self.assertTrue(language_ok("Жауабың дұрыс. Есептің шартын қайта оқы.", "kk"))
        self.assertTrue(language_ok("Ответ неверный. Проверь условие задачи.", "ru"))
        self.assertFalse(language_ok("Ответ неверный. Проверь условие задачи.", "kk"))
        self.assertFalse(language_ok("Жауабың дұрыс. Есептің шартын қайта оқы.", "ru"))
        self.assertFalse(language_ok("The answer is wrong. Check the equation.", "ru"))

    def test_full_100_item_two_mode_contract_matrix(self):
        rows = [r for r in load_training_rows() if r.get("task") and r.get("correct_answer")]
        self.assertGreaterEqual(len(rows), 100)
        selected = rows[:100]
        runs = 0
        for mode in ("blitz", "lecture"):
            for row in selected:
                messages = build_messages(dict(row, student_answer="__TEST_WRONG__", learning_mode=mode), [], 0)
                self.assertEqual(messages[0]["role"], "system")
                self.assertIn("РЕЖИМ " + ("БЛИЦ" if mode == "blitz" else "ЛЕКЦИЯ"), messages[0]["content"])
                runs += 1
        self.assertEqual(runs, 200)


if __name__ == "__main__":
    unittest.main()
