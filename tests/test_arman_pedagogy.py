"""Проверки разделения краткого runtime-промпта и полного стандарта ARMAN."""
import unittest
from pathlib import Path

from app.tutor import SYSTEM_PROMPT, parse_answer
from app.server import load_training_rows, tasks

ROOT = Path(__file__).resolve().parents[1]
STANDARD_PATH = ROOT / "docs" / "ARMAN_PEDAGOGY_STANDARD.md"


class ArmanPedagogyPromptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.standard = STANDARD_PATH.read_text(encoding="utf-8").lower()
        cls.prompt = SYSTEM_PROMPT.lower()

    def test_runtime_prompt_is_compact(self):
        self.assertLess(len(SYSTEM_PROMPT), 3000)

    def test_runtime_prompt_contains_core_tutor_contract(self):
        for phrase in (
            "arman", "математике, физике, химии и информатике",
            "11 класса/ент и 1 курса вуза", "ru — русский", "kk — казахский",
            "2–4 последовательных шага", "не сообщай и не подсказывай правильный ответ",
            '"diagnosis"', '"hint_steps"', '"check_question"', "не добавляй другие ключи",
            "проверяй формулы, знаки, вычисления, единицы",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), self.prompt)

    def test_prompt_does_not_load_examples_or_long_industry_context(self):
        for phrase in ("два связанных примера", "казахстанской компании", "KAZ Minerals",
                       "Павлодарский нефтехимический завод", "пенициллина"):
            with self.subTest(phrase=phrase):
                self.assertNotIn(phrase.lower(), self.prompt)

    def test_full_pedagogical_standard_preserves_contexts_and_examples(self):
        for phrase in (
            "два примера", "обычная жизнь", "казахстан", "покупки",
            "KAZ Minerals", "КТЖ", "KEGOC", "Samruk-Energy",
            "фармацевтикой и медициной", "пенициллин", "аспирин", "инсулин",
            "антисептики", "анестетики", "вакцины", "хроматография",
            "бухгалтерия", "НДС", "сверка счетов", "график погашения",
            "SQL-запросы", "обработка CSV/Excel", "учебная симуляция",
            "публичными источниками", "условные учебные данные",
            "солнечная и ветровая энергетика", "качество воды Иртыша",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), self.standard)

    def test_standard_preserves_privacy_safety_and_cybersecurity(self):
        for phrase in (
            "персональные данные", "коммерческие тайны", "фишинг",
            "социальная инженерия", "разрешённое тестирование",
            "не создавать инструкции для атак", "синтетические данные",
            "не давать дозировок", "не проводить опасные эксперименты",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), self.standard)

    def test_standard_preserves_subject_specific_visual_support(self):
        for phrase in ("математика", "физика", "химия", "информатика", "наглядность"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), self.standard)

    def test_answer_contract_remains_exact(self):
        valid = parse_answer(
            '{"diagnosis":"Проверь единицы измерения.",'
            '"hint_steps":["Сравни величины.","Проверь размерность."],'
            '"check_question":"Какая единица подходит?"}'
        )
        self.assertIsNotNone(valid)

    def test_supplementary_practice_remains_separate_from_training_csv(self):
        training_path = ROOT / "data" / "train.csv"
        practice_path = ROOT / "data" / "ai_cybersecurity_tasks.csv"
        self.assertTrue(practice_path.is_file())
        self.assertNotIn('"3001"', training_path.read_text(encoding="utf-8-sig"))

    def test_cybersecurity_practice_exists_in_both_languages(self):
        practice = ROOT / "docs" / "AI_CYBERSECURITY_PRACTICE.md"
        self.assertTrue(practice.exists())
        content = practice.read_text(encoding="utf-8").lower()
        for phrase in ("практикум 1", "практикум 7", "kk — жағдай",
                       "қорытынды тексеру сұрақтары", "фишинг",
                       "синтетические записи", "жасанды деректер"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), content)

    def test_practice_tasks_are_available_in_catalog(self):
        rows = load_training_rows()
        practice = [row for row in rows if int(row["id"]) >= 3001]
        self.assertEqual(len(practice), 14)
        self.assertEqual({row["language"] for row in practice}, {"ru", "kk"})
        self.assertEqual(sum(row["language"] == "ru" for row in practice), 7)
        self.assertEqual(sum(row["language"] == "kk" for row in practice), 7)
        self.assertEqual(sum(int(row["id"]) >= 3001 for row in tasks("informatics", "ru")), 7)
        self.assertEqual(sum(int(row["id"]) >= 3001 for row in tasks("informatics", "kk")), 7)


if __name__ == "__main__":
    unittest.main()
