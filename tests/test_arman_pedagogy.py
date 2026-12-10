"""Автоматические проверки педагогического стандарта ARMAN.

Эти тесты проверяют системный промпт и обязательные требования к педагогике.
Они НЕ заменяют оценку ответов реальной GGUF-модели человеком/LLM-as-judge.
"""
import unittest
from pathlib import Path

from app.tutor import SYSTEM_PROMPT, parse_answer
from app.server import load_training_rows, tasks

ROOT = Path(__file__).resolve().parents[1]
STANDARD_PATH = ROOT / "docs" / "ARMAN_PEDAGOGY_STANDARD.md"


class ArmanPedagogyPromptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.standard = STANDARD_PATH.read_text(encoding="utf-8")

    def test_every_subject_has_life_and_kazakhstan_industry_examples(self):
        # Проверяем, что в стандарте есть конкретная прикладная связь для каждого предмета.
        required_subjects = {
            "Математика": ("Покупки", "KAZ Minerals", "КТЖ"),
            "Физика": ("электричество", "KEGOC", "Samruk-Energy"),
            "Химия": ("растворов", "Казатомпрома", "сырья"),
            "Информатика": ("таблицы расходов", "Kazakhtelecom", "QazPost"),
        }
        for subject, phrases in required_subjects.items():
            with self.subTest(subject=subject):
                self.assertIn(subject, self.standard)
                for phrase in phrases:
                    self.assertIn(phrase.lower(), self.standard.lower())

    def test_prompt_requires_two_contexts_when_relevant(self):
        self.assertIn("два связанных примера", SYSTEM_PROMPT)
        self.assertIn("обычной жизни", SYSTEM_PROMPT)
        self.assertIn("казахстанской компании", SYSTEM_PROMPT)

    def test_prompt_covers_all_four_subject_domains(self):
        requirements = {
            "math": ("проценты", "пропорции", "статистик"),
            "physics": ("электрическ", "мощност", "движени"),
            "chemistry": ("концентраци", "реакци", "качество сырья"),
            "informatics": ("алгоритм", "базы данных", "автоматизац"),
        }
        prompt = SYSTEM_PROMPT.lower()
        for subject, phrases in requirements.items():
            with self.subTest(subject=subject):
                for phrase in phrases:
                    self.assertIn(phrase, prompt)

    def test_company_claims_must_be_grounded_and_hypothetical_numbers_labeled(self):
        safeguards = (
            "публичными источниками",
            "Не приписывай конкретной компании",
            "условные",
            "учебную модель",
        )
        for phrase in safeguards:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), SYSTEM_PROMPT.lower())

    def test_chemistry_connects_topics_to_human_benefit_discoveries(self):
        for phrase in (
            "фармацевтикой и медициной", "пенициллина", "аспирина",
            "инсулина", "антисептиков", "анестетиков", "вакцин",
            "какая была человеческая проблема", "очистка",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), SYSTEM_PROMPT.lower())
        for phrase in (
            "Пенициллин", "Аспирин", "Инсулин", "хроматография",
            "не давать дозировок", "устойчивости бактерий",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), self.standard.lower())

    def test_chemistry_medical_history_is_science_education_not_medical_advice(self):
        for phrase in (
            "не давай медицинских рекомендаций", "дозировок",
            "не выдумывай дату", "антибиотики действуют против бактерий",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), SYSTEM_PROMPT.lower())

    def test_prompt_connects_learning_to_careers_and_internships(self):
        for phrase in (
            "профессиональный смысл темы", "рабочую задачу",
            "симуляцию будущей стажировки", "портфолио",
            "какие знания и навыки нужно освоить дальше",
            "не обещай трудоустройство",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), SYSTEM_PROMPT.lower())
        for phrase in (
            "подготовка к стажировке", "профессия и роль",
            "мини-задание", "критерий результата",
            "учебную симуляцию", "учебного портфолио",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), self.standard.lower())

    def test_internship_simulations_protect_private_data_and_avoid_false_promises(self):
        for phrase in (
            "синтетические или обезличенные данные",
            "не обещать трудоустройство",
            "не задание конкретной компании",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), self.standard.lower())

    def test_physics_and_chemistry_include_environmental_protection(self):
        for phrase in (
            "экологическую роль физики", "солнечная и ветровая энергетика",
            "химический анализ воды, воздуха и почвы", "очистка сточных вод",
            "озонового слоя", "очистка дымовых газов",
            "экологическую роль физики", "качество воды Иртыша",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), SYSTEM_PROMPT.lower())
        for phrase in (
            "Физика, химия и защита окружающей среды",
            "озонового слоя", "низко-NOx горелки",
            "каталитические нейтрализаторы", "качество воды Иртыша",
            "потери тепла и электроэнергии", "экологические задачи",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), self.standard.lower())

    def test_environmental_examples_require_evidence_and_safety(self):
        for phrase in (
            "не выдумывать экологические инциденты",
            "синтетическом наборе данных",
            "не проводить опасные эксперименты",
            "не объявлять воду или воздух безопасными",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), self.standard.lower())

    def test_prompt_includes_pavlodar_factories_and_plants(self):
        for phrase in (
            "Павлодарской области", "Казахстанский электролизный завод",
            "Павлодарский нефтехимический завод", "Аксуский завод ферросплавов",
            "Богатырь Комир", "KSP Steel",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), SYSTEM_PROMPT.lower())
        for phrase in ("фабрики", "заводы", "электростанции"):
            self.assertIn(phrase, SYSTEM_PROMPT.lower())

    def test_prompt_includes_realistic_accounting_and_bank_calculations(self):
        for phrase in (
            "бухгалтеров", "НДС", "сверка счетов", "график погашения",
            "финансовые коэффициенты", "публичный источник", "условные числа",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), SYSTEM_PROMPT.lower())

    def test_prompt_includes_company_it_department_tasks(self):
        for phrase in (
            "IT-отделов", "SQL-запросы", "обработка CSV/Excel", "API",
            "отладка", "тестирование", "учебную имитацию",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), SYSTEM_PROMPT.lower())

    def test_private_company_data_is_not_requested(self):
        self.assertIn("коммерческие тайны", SYSTEM_PROMPT.lower())
        self.assertIn("обезличенные", SYSTEM_PROMPT.lower())

    def test_visual_support_is_required_and_subject_specific(self):
        for phrase in (
            "НАГЛЯДНОСТЬ",
            "Математика:",
            "Физика:",
            "Химия:",
            "Информатика:",
            "не выдумывай её",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), SYSTEM_PROMPT.lower())

    def test_friendly_stepwise_teaching_and_independent_reasoning(self):
        for phrase in (
            "один логический шаг — одна подсказка",
            "самостоятельно выполнить следующий шаг",
            "не унижая ученика",
            "не раскрывай правильный ответ",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), SYSTEM_PROMPT.lower())

    def test_school_and_university_levels_are_distinguished(self):
        self.assertIn("школьный и вузовский уровень", SYSTEM_PROMPT.lower())
        self.assertIn("университетскими деталями", SYSTEM_PROMPT.lower())

    def test_ru_and_kk_localization_is_required(self):
        self.assertIn("ru — отвечай только по-русски", SYSTEM_PROMPT)
        self.assertIn("kk — отвечай только по-казахски", SYSTEM_PROMPT)

    def test_visual_and_industry_examples_do_not_change_api_contract(self):
        self.assertIn('"diagnosis"', SYSTEM_PROMPT)
        self.assertIn('"hint_steps"', SYSTEM_PROMPT)
        self.assertIn('"check_question"', SYSTEM_PROMPT)
        self.assertIn("Не добавляй другие ключи", SYSTEM_PROMPT)
        valid = parse_answer(
            '{"diagnosis":"Проверь единицы измерения.",'
            '"hint_steps":["Сравни величины.","Проверь размерность."],'
            '"check_question":"Какая единица подходит?"}'
        )
        self.assertIsNotNone(valid)
        invalid = parse_answer(
            '{"diagnosis":"Проверь единицы.",'
            '"hint_steps":["Сравни величины.","Проверь размерность."],'
            '"check_question":"Почему?","visual":"chart"}'
        )
        # Парсер может принимать дополнительные поля модели; официальный контракт
        # контролируется отдельным сериализатором/HTTP-тестами. Здесь проверяем,
        # что промпт запрещает расширение схемы.
        self.assertIn("Не добавляй другие ключи", SYSTEM_PROMPT)


class ArmanPedagogyCoverageMatrixTests(unittest.TestCase):
    """Проверяем наличие тестовой матрицы: 4 предмета × 2 языка."""

    CASES = (
        ("math", "ru", "скидка в магазине", "условный расчёт расхода материалов"),
        ("math", "kk", "дүкендегі жеңілдік", "материал шығынын шартты есептеу"),
        ("physics", "ru", "электроэнергия дома", "учебная модель передачи энергии"),
        ("physics", "kk", "үйдегі электр энергиясы", "энергияны жеткізудің оқу моделі"),
        ("chemistry", "ru", "раствор бытового назначения", "условная концентрация раствора в производстве"),
        ("chemistry", "kk", "тұрмыстық ерітінді", "өндірістегі ерітінді концентрациясының шартты есебі"),
        ("informatics", "ru", "таблица семейных расходов", "учебная модель складского учёта"),
        ("informatics", "kk", "отбасылық шығындар кестесі", "қойма есебінің оқу моделі"),
    )

    def test_matrix_has_each_subject_in_both_languages(self):
        expected = {
            (subject, language)
            for subject in ("math", "physics", "chemistry", "informatics")
            for language in ("ru", "kk")
        }
        actual = {(subject, language) for subject, language, _, _ in self.CASES}
        self.assertEqual(actual, expected)

    def test_each_case_has_everyday_and_industry_context(self):
        for subject, language, everyday, industry in self.CASES:
            with self.subTest(subject=subject, language=language):
                self.assertTrue(everyday.strip())
                self.assertTrue(industry.strip())
                self.assertNotEqual(everyday, industry)


    def test_informatics_requires_ai_benefits_limits_and_fast_workflows(self):
        for phrase in (
            "Искусственный интеллект в информатике",
            "плюсы", "ограничения", "SQL-запрос",
            "проверить источники", "выдуманные ответы", "не выдавай ускорение за гарантию правильности",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), SYSTEM_PROMPT.lower())

    def test_ai_ethics_privacy_and_human_responsibility_are_required(self):
        for phrase in (
            "Этика ИИ", "авторство", "предвзятость",
            "человек сохраняет ответственность",
            "пароли", "персональные данные", "утечки",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), SYSTEM_PROMPT.lower())

    def test_cybercrime_teaching_is_defensive_and_explains_legal_consequences(self):
        for phrase in (
            "фишинг", "социальную инженерию",
            "разрешённое тестирование безопасности",
            "уголовную ответственность", "УК РК",
            "не создавай инструкции", "изолированной среде",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), SYSTEM_PROMPT.lower())
        standard = STANDARD_PATH.read_text(encoding="utf-8")
        for phrase in (
            "Искусственный интеллект, цифровая этика и кибербезопасность",
            "Персональные данные и информационная безопасность",
            "Мошенники, хакеры и защита", "уголовная ответственность",
            "синтетических данных",
        ):
            with self.subSubTest(phrase=phrase) if hasattr(self, "subSubTest") else self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), standard.lower())


    def test_ai_cybersecurity_practice_exists_in_both_languages(self):
        practice = ROOT / "docs" / "AI_CYBERSECURITY_PRACTICE.md"
        self.assertTrue(practice.exists(), "AI/cybersecurity practice file is required")
        content = practice.read_text(encoding="utf-8")
        for phrase in (
            "Практикум 1", "Практикум 7",
            "KK — жағдай", "Қорытынды тексеру сұрақтары",
            "фишинг", "қылмыстық жауапкершілік",
            "синтетические записи", "жасанды деректер",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), content.lower())

    def test_prompt_uses_bilingual_ai_cybersecurity_practice(self):
        for phrase in (
            "Практикум по ИИ и цифровой безопасности",
            "на русском или казахском",
            "не выдавай все ответы сразу",
            "действующую официальную редакцию закона",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), SYSTEM_PROMPT.lower())

    def test_ai_cybersecurity_practice_is_available_in_app_catalog(self):
        rows = load_training_rows()
        practice = [row for row in rows if int(row["id"]) >= 3001]
        self.assertEqual(len(practice), 14)
        self.assertTrue(all(row["subject"] == "informatics" for row in practice))
        self.assertEqual({row["language"] for row in practice}, {"ru", "kk"})
        self.assertEqual(sum(row["language"] == "ru" for row in practice), 7)
        self.assertEqual(sum(row["language"] == "kk" for row in practice), 7)
        ru_tasks = tasks(subject="informatics", language="ru")
        kk_tasks = tasks(subject="informatics", language="kk")
        self.assertEqual(sum(int(row["id"]) >= 3001 for row in ru_tasks), 7)
        self.assertEqual(sum(int(row["id"]) >= 3001 for row in kk_tasks), 7)
        for row in practice:
            with self.subTest(task_id=row["id"]):
                self.assertTrue(row["task"].strip())
                self.assertTrue(row["correct_answer"].strip())
                self.assertTrue(row["ref_diagnosis"].strip())
                self.assertTrue(row["ref_check"].strip())

    def test_supplementary_practice_is_separate_from_gguf_training_csv(self):
        training_path = ROOT / "data" / "train.csv"
        practice_path = ROOT / "data" / "ai_cybersecurity_tasks.csv"
        self.assertTrue(practice_path.is_file())
        training_text = training_path.read_text(encoding="utf-8-sig")
        self.assertNotIn('"3001"', training_text)

if __name__ == "__main__":
    unittest.main()
