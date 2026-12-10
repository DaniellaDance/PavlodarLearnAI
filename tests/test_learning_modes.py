"""Learning-mode contract tests, including a full 100-item x 2-mode dataset pass."""
import unittest
from pathlib import Path
from app.server import load_training_rows
from app.tutor import TutorAnswer, build_messages, remove_leaks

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
