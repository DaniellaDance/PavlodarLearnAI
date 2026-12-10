import unittest
from unittest.mock import patch

from fastapi import HTTPException

from app import server
from app.tutor import TutorAnswer


class ApiIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.rows = [{
            "id": "1",
            "subject": "math",
            "language": "ru",
            "task": "Сколько будет 2 + 2?",
            "correct_answer": "4",
            "student_answer": "5",
            "level": "старшая школа",
            "topic": "сложение",
        }]

    def test_task_list_does_not_expose_reference_answer(self):
        with patch.object(server, "load_training_rows", return_value=self.rows):
            result = server.tasks("math", "ru")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["id"], 1)
        self.assertNotIn("correct_answer", result[0])

    def test_examples_endpoint_does_not_expose_correct_answer(self):
        import tempfile
        from pathlib import Path

        csv_data = (
            "id,subject,language,task,correct_answer,student_answer,is_correct,level,topic,"
            "ref_diagnosis,ref_hints,ref_check\n"
            '1,math,ru,"2 + 2",4,5,false,школа,сложение,'
            '"Проверь сложение.","Сложи единицы | Проверь десятки","Как проверить сумму?"\n'
        )
        with tempfile.TemporaryDirectory() as directory:
            csv_path = Path(directory) / "examples.csv"
            csv_path.write_text(csv_data, encoding="utf-8")
            with patch.object(server, "DATA", csv_path):
                result = server.examples("math", "ru")
        self.assertEqual(len(result), 1)
        self.assertNotIn("correct_answer", result[0])
        self.assertEqual(result[0]["hint_steps"], ["Сложи единицы", "Проверь десятки"])

    def test_demo_endpoint_looks_up_answer_server_side(self):
        expected = TutorAnswer(
            "Проверь сложение.", ["Сложи единицы отдельно.", "Затем проверь десятки."],
            "Как можно проверить сумму обратным действием?",
        )
        with patch.object(server, "load_training_rows", return_value=self.rows), patch.object(
            server.tutor, "answer", return_value=(expected, "{}")
        ) as answer:
            result = server.demo_answer(server.DemoTutorRequest(
                task_id=1, subject="math", language="ru", student_answer="5"
            ))
        self.assertEqual(result, expected.to_dict())
        submitted_row = answer.call_args.args[0]
        self.assertEqual(submitted_row["correct_answer"], "4")
        self.assertEqual(submitted_row["student_answer"], "5")

    def test_check_endpoint_returns_boolean_without_reference_answer(self):
        with patch.object(server, "load_training_rows", return_value=self.rows):
            result = server.check_answer(server.DemoTutorRequest(
                task_id=1, subject="math", language="ru", student_answer="5",
                learning_mode="blitz"
            ))
        self.assertEqual(result, {"is_correct": False})
        self.assertNotIn("correct_answer", result)

    def test_demo_endpoint_passes_learning_mode_to_tutor(self):
        expected = TutorAnswer(
            "Проверь шаг.", ["Перечитай условие.", "Проверь вычисление."],
            "Как проверить результат?"
        )
        with patch.object(server, "load_training_rows", return_value=self.rows), patch.object(
            server.tutor, "answer", return_value=(expected, "{}")
        ) as answer:
            server.demo_answer(server.DemoTutorRequest(
                task_id=1, subject="math", language="ru", student_answer="5",
                learning_mode="lecture"
            ))
        self.assertEqual(answer.call_args.args[0]["learning_mode"], "lecture")

    def test_demo_endpoint_rejects_unknown_task(self):
        with patch.object(server, "load_training_rows", return_value=self.rows):
            with self.assertRaises(HTTPException) as error:
                server.demo_answer(server.DemoTutorRequest(
                    task_id=999, subject="math", language="ru", student_answer="5"
                ))
        self.assertEqual(error.exception.status_code, 404)

    def test_demo_endpoint_rejects_subject_language_mismatch(self):
        with patch.object(server, "load_training_rows", return_value=self.rows):
            with self.assertRaises(HTTPException) as error:
                server.demo_answer(server.DemoTutorRequest(
                    task_id=1, subject="chemistry", language="kk", student_answer="5"
                ))
        self.assertEqual(error.exception.status_code, 404)


if __name__ == "__main__":
    unittest.main()
