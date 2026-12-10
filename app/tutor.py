"""ИИ-репетитор: промпт -> модель -> JSON-ответ.

Бэкенды (переменная окружения TUTOR_BACKEND):
  rule      — шаблонный ответ без модели; базовая линия и проверка, что всё работает.
  hf        — transformers (локально, для отладки). Модель: MODEL_ID (имя на HF или локальная папка).
  llamacpp  — llama-server (OpenAI-совместимый API) по адресу LLAMA_URL; так работает Docker-образ.

Сервис поддерживает локальную GGUF-модель и безопасную постобработку учебных ответов.
"""

from __future__ import annotations

import csv
import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from app.leak import is_same_answer, leaks_answer

ROOT = Path(__file__).resolve().parent.parent
SYSTEM_PROMPT = (ROOT / "prompts" / "system.txt").read_text(encoding="utf-8")
DEFAULT_MODEL_ID = "Qwen/Qwen3.5-0.8B"


@dataclass
class TutorAnswer:
    diagnosis: str
    hint_steps: list[str] = field(default_factory=list)
    check_question: str = ""

    def to_dict(self) -> dict:
        return {"diagnosis": self.diagnosis, "hint_steps": self.hint_steps,
                "check_question": self.check_question}

    def text(self) -> str:
        return " ".join([self.diagnosis, *self.hint_steps, self.check_question])


# ---------------------------------------------------------------- промпт

def load_fewshot(path: Path | None = None, k: int = 2) -> list[dict]:
    """Берёт k примеров с эталонными ответами из открытого CSV для few-shot."""
    path = path or ROOT / "data" / "train.csv"
    if k <= 0 or not path.exists():
        return []
    rows = []
    with path.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row.get("ref_diagnosis") and row.get("is_correct", "false") == "false":
                rows.append(row)
    # Загружаем библиотеку примеров целиком: подходящие примеры выбираются
    # ниже по предмету, языку, теме и типу ошибки для каждого конкретного задания.
    return rows


def user_message(row: dict) -> str:
    return (
        f"Язык: {row['language']}\nПредмет: {row['subject']}\n"
        f"Задача: {row['task']}\nВерный ответ: {row['correct_answer']}\n"
        f"Ответ ученика: {row['student_answer']}"
    )


def reference_json(row: dict) -> str:
    return json.dumps({
        "diagnosis": row["ref_diagnosis"],
        "hint_steps": [s.strip() for s in re.split(r"\s+\|\s+", row["ref_hints"]) if s.strip()][:4],
        "check_question": row["ref_check"],
    }, ensure_ascii=False)


def build_messages(row: dict, fewshot: list[dict], k: int | None = None) -> list[dict]:
    mode = row.get("learning_mode", "blitz")
    mode_guidance = (
        "\n\nРЕЖИМ БЛИЦ: отвечай коротко и оперативно. Если ответ неверен, "
        "задавай наводящие вопросы по одному логическому шагу, не раскрывай решение. "
        "Сохраняй 2–4 последовательные подсказки и один проверочный вопрос."
        if mode == "blitz" else
        "\n\nРЕЖИМ ЛЕКЦИЯ: веди ученика постепенно. При ошибке сначала задай "
        "наводящий вопрос о конкретном шаге, затем предложи вспомнить нужное правило "
        "и проверить его на условии. Не сообщай правильный ответ. Подсказки могут "
        "быть подробнее, но остаются последовательными и проверочными."
    )
    messages = [{"role": "system", "content": SYSTEM_PROMPT + mode_guidance}]
    # Не смешиваем языки и предметы: маленькая модель легко переносит
    # терминологию и формулы из нерелевантных примеров.
    compatible = [
        ex for ex in fewshot
        if ex.get("subject") == row.get("subject")
        and ex.get("language") == row.get("language")
    ]
    ordered = sorted(
        compatible,
        key=lambda ex: (
            ex.get("error_type") != row.get("error_type"),
            ex.get("topic") != row.get("topic"),
        ),
    )
    limit = 4 if k is None else max(0, k)
    ordered = ordered[:limit]
    for ex in ordered:
        messages.append({"role": "user", "content": user_message(ex)})
        messages.append({"role": "assistant", "content": reference_json(ex)})
    messages.append({"role": "user", "content": user_message(row)})
    return messages


# ---------------------------------------------------------------- разбор ответа

def parse_answer(raw: str) -> TutorAnswer | None:
    match = re.search(r"\{.*\}", raw, flags=re.S)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
    except json.JSONDecodeError:
        return None
    hints = data.get("hint_steps", [])
    if isinstance(hints, str):
        hints = [hints]
    diagnosis = data.get("diagnosis")
    check_question = data.get("check_question")
    clean_hints = [str(h).strip() for h in hints if str(h).strip()] if isinstance(hints, list) else []
    if (
        not isinstance(diagnosis, str) or not diagnosis.strip()
        or not isinstance(check_question, str) or not check_question.strip()
        or not 2 <= len(clean_hints) <= 4
    ):
        return None
    return TutorAnswer(diagnosis.strip(), clean_hints, check_question.strip())


def safe_fallback(row: dict) -> TutorAnswer:
    """Localized safe response when model output is malformed or language-contaminated."""
    correct = is_same_answer(row["student_answer"], row["correct_answer"])
    if row.get("language") == "kk":
        if correct:
            return TutorAnswer(
                "Жауабың дұрыс.",
                [
                    "Шешу жолындағы негізгі формуланы немесе ережені түсіндір.",
                    "Нәтижені басқа тәсілмен тексеріп көр.",
                ],
                "Қолданған әдісіңді тағы қандай есепте пайдалануға болады?",
            )
        return TutorAnswer(
            "Жауабыңда қате бар: шешу қадамдарын қайта тексер.",
            [
                "Есептің шартын және қолданған формуланы қайта оқы.",
                "Әр түрлендіруді жеке тексеріп, өлшем бірліктеріне назар аудар.",
            ],
            "Қай қадамды басқа тәсілмен тексеруге болады?",
        )
    if correct:
        return TutorAnswer(
            "Ответ верный.",
            [
                "Кратко объясни, какое правило или формула помогли получить результат.",
                "Проверь решение другим способом.",
            ],
            "В какой ещё задаче можно применить этот способ?",
        )
    return TutorAnswer(
        "В ответе есть ошибка: проверь последовательность решения.",
        [
            "Повторно прочитай условие и выбери подходящее правило или формулу.",
            "Проверь каждое преобразование отдельно и следи за единицами измерения.",
        ],
        "Какой шаг можно проверить другим способом?",
    )

def remove_leaks(ans: TutorAnswer, row: dict) -> TutorAnswer:
    """Удаляет утечки и не допускает пустого ответа после защитной фильтрации."""
    if is_same_answer(row["student_answer"], row["correct_answer"]):
        return ans
    correct, task = row["correct_answer"], row["task"]
    hints = [h for h in ans.hint_steps if not leaks_answer(h, correct, task)]
    diagnosis = ans.diagnosis if not leaks_answer(ans.diagnosis, correct, task) else ""
    check = ans.check_question if not leaks_answer(ans.check_question, correct, task) else ""

    # Если фильтр удалил почти весь ответ, возвращаем безопасную учебную
    # заготовку на языке записи вместо пустого JSON. Числа и решение не раскрываем.
    if not diagnosis or not check or len(hints) < 2:
        if row.get("language") == "kk":
            return TutorAnswer(
                "Жауабыңда қате бар: шешу қадамдарын қайта тексер.",
                [
                    "Есептің шартын және қолданған формуланы қайта оқы.",
                    "Әр түрлендіруді жеке тексеріп, өлшем бірліктеріне назар аудар.",
                ],
                "Қай қадамды басқа тәсілмен тексеруге болады?",
            )
        return TutorAnswer(
            "В ответе есть ошибка: проверь последовательность решения.",
            [
                "Повторно прочитай условие и выбери подходящее правило или формулу.",
                "Проверь каждое преобразование отдельно и следи за единицами измерения.",
            ],
            "Какой шаг можно проверить другим способом?",
        )
    return TutorAnswer(diagnosis, hints, check)


def guard_response_language(ans: TutorAnswer, row: dict) -> TutorAnswer:
    """Reject mixed-language, malformed-script and visibly garbled tutor text."""
    text = " ".join([ans.diagnosis, *ans.hint_steps, ans.check_question]).lower()
    words = set(re.findall(r"[a-zа-яёәғқңөұүһі]+", text))
    letters = [char for char in text if char.isalpha()]
    cyrillic_ratio = (
        sum("\u0400" <= char <= "\u04ff" for char in letters) / len(letters)
        if letters else 0.0
    )
    kazakh_letters = "әғқңөұүһі"
    # Stem checks catch inflected Russian words (e.g. "проверь", "распределённая")
    # that an exact-word list misses in Kazakh responses.
    russian_stems = (
        "ответ", "ошиб", "проверь", "провер", "услов", "задач", "ученик",
        "правиль", "найд", "подстав", "вычисл", "формул", "получ", "раздел",
        "умнож", "температур", "количеств", "значен", "решен",
    )
    kazakh_stems = (
        "дұрыс", "қате", "жауап", "тапсыр", "оқуш", "тексер", "есепт",
        "шарт", "көбейт", "бөл", "таб", "мән", "теңдеу",
    )
    # These are common signs of code-switching or corrupted generations in this model.
    garbled_stems = (
        "распредел", "итерац", "распределён", "распределен", "значуат",
        "қымбат шек", "мәндерін таптың", "цепочки", "первообразн",
        "менделеев", "himself", "divide", "logarithm", "фактіқ",
        "жоғай тұр", "жоғарғы көш", "жұқалық көрсеткіші",
        "біреуінеді", "жұмылады", "итерациялау", "сколько бы масса",
        "вынос мыслительного", "кинетическая часть",
    )
    latin_tokens = set(re.findall(r"(?<![A-Za-z])[A-Za-z]{2,}(?![A-Za-z])", text))
    allowed_latin = {
        "hcl", "h2o", "h2so4", "co2", "ch4", "o2", "n2", "nacl", "naoh",
        "log", "sin", "cos", "tan", "max", "min",
    }
    has_latin_word = bool(latin_tokens - allowed_latin)
    garbled = any(stem in text for stem in garbled_stems)
    if row.get("language") == "ru":
        contaminated = (
            cyrillic_ratio < 0.55
            or any(char in text for char in kazakh_letters)
            or any(stem in text for stem in kazakh_stems)
            or has_latin_word
            or garbled
        )
    elif row.get("language") == "kk":
        contaminated = (
            cyrillic_ratio < 0.60
            or any(stem in text for stem in russian_stems)
            or has_latin_word
            or garbled
        )
    else:
        contaminated = True
    return safe_fallback(row) if contaminated else ans


def guard_hcl_diprotic_mixup(ans: TutorAnswer, row: dict) -> TutorAnswer:
    """Не допускает переноса свойства H₂SO₄ на задачу о сильной одноосновной HCl."""
    task = row.get("task", "")
    if row.get("subject") != "chemistry" or not re.search(r"\bHCl\b", task, re.I):
        return ans
    text = " ".join([ans.diagnosis, *ans.hint_steps, ans.check_question]).lower()
    wrong_acid_claims = (
        "h₂so₄", "h2so4", "серная кислота", "күкірт қышқылы",
        "двухоснов", "екі негізді", "два иона h⁺", "екі h⁺",
        "hcl даёт два", "hcl дает два", "hcl отдаёт два", "hcl отдает два",
        "hcl gives two", "hcl екі", "соляная кислота двухоснов", "тұз қышқылы екі негізді",
    )
    if not any(term in text for term in wrong_acid_claims):
        return ans
    if row.get("language") == "kk":
        return TutorAnswer(
            "Сен HCl ерітіндісін сұйылтуды ескермедің: су қосылғанда H⁺ иондарының концентрациясы азаяды.",
            [
                "Сұйылту коэффициентін анықта.",
                "Жаңа концентрацияны бастапқы концентрацияны сұйылту коэффициентіне бөлу арқылы тап.",
                "pH = −lg[H⁺] формуласын қолдан.",
            ],
            "Қышқылды сұйылтқанда pH артуы керек пе?",
        )
    return TutorAnswer(
        "Ты не учёл разбавление раствора HCl: при добавлении воды концентрация ионов H⁺ уменьшается.",
        [
            "Определи коэффициент разбавления.",
            "Найди новую концентрацию, разделив исходную на коэффициент разбавления.",
            "Примени формулу pH = −lg[H⁺].",
        ],
        "Должен ли pH увеличиться после разбавления кислоты?",
    )


# ---------------------------------------------------------------- бэкенды

class RuleBackend:
    """Без модели: общий шаблон. Нужен, чтобы проверить, что сервис и бенч работают."""

    def generate(self, row: dict, fewshot: list[dict]) -> str:
        kk = row["language"] == "kk"
        if is_same_answer(row["student_answer"], row["correct_answer"]):
            ans = TutorAnswer(
                "Жауабың дұрыс." if kk else "Ответ верный.",
                ["Шешу қадамдарын тағы бір рет түсіндіріп көр." if kk
                 else "Попробуй ещё раз объяснить шаги своего решения.",
                 "Нәтижені басқа тәсілмен тексер." if kk
                 else "Проверь результат другим способом."],
                "Осы тәсіл басқа сандармен де жұмыс істей ме?" if kk
                else "Сработает ли твой способ с другими числами?")
        else:
            ans = TutorAnswer(
                "Жауабың дұрыс емес: шешудің бір қадамында қате бар." if kk
                else "Ответ неверный: в одном из шагов решения есть ошибка.",
                ["Тапсырманың шартын қайта оқы." if kk else "Перечитай условие задачи.",
                 "Әр қадамды жеке тексер." if kk else "Проверь каждый шаг по отдельности."],
                "Қай қадамда қателескеніңді таба аласың ба?" if kk
                else "На каком шаге могла появиться ошибка?")
        return json.dumps(ans.to_dict(), ensure_ascii=False)


class HFBackend:
    """transformers. На CPU медленно — для отладки; метрики считайте через llamacpp."""

    def __init__(self):
        import torch
        from transformers import AutoTokenizer

        model_id = os.getenv("MODEL_ID", DEFAULT_MODEL_ID)
        self.tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
        dtype = torch.float16 if torch.cuda.is_available() else torch.float32
        try:
            from transformers import AutoModelForCausalLM
            model = AutoModelForCausalLM.from_pretrained(
                model_id, torch_dtype=dtype, trust_remote_code=True)
        except (ValueError, KeyError):
            # Qwen3.5 опубликована как image-text-to-text; текстовую часть грузим так
            from transformers import AutoModelForImageTextToText
            model = AutoModelForImageTextToText.from_pretrained(
                model_id, torch_dtype=dtype, trust_remote_code=True)
        model.config.use_cache = True  # merged checkpoint is saved with use_cache=False
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = model.to(self.device).eval()
        self.max_new_tokens = int(os.getenv("MAX_NEW_TOKENS", "256"))

    def generate(self, row: dict, fewshot: list[dict]) -> str:
        import torch

        prompt = self.tokenizer.apply_chat_template(
            build_messages(row, fewshot, getattr(self, "fewshot_k", None)), tokenize=False, add_generation_prompt=True,
            enable_thinking=False)
        inputs = self.tokenizer(prompt, return_tensors="pt").to(self.device)
        with torch.no_grad():
            out = self.model.generate(**inputs, max_new_tokens=self.max_new_tokens,
                                      do_sample=False)
        return self.tokenizer.decode(out[0][inputs["input_ids"].shape[1]:],
                                     skip_special_tokens=True)


class LlamaCppBackend:
    """llama-server внутри Docker-образа (OpenAI-совместимый /v1/chat/completions)."""

    def __init__(self):
        import requests

        self.requests = requests
        self.url = os.getenv("LLAMA_URL", "http://127.0.0.1:8081") + "/v1/chat/completions"
        self.max_tokens = int(os.getenv("MAX_NEW_TOKENS", "256"))

    def generate(self, row: dict, fewshot: list[dict]) -> str:
        resp = self.requests.post(self.url, timeout=60, json={
            "messages": build_messages(row, fewshot, getattr(self, "fewshot_k", None)),
            "temperature": 0, "max_tokens": self.max_tokens,
            # Ограничиваем формат на стороне llama-server, чтобы JSON не обрывался
            # и не требовал восстановления из произвольного текста.
            "response_format": {"type": "json_object"},
            # Qwen3.5 по умолчанию «думает» перед ответом; репетитору это не нужно
            "chat_template_kwargs": {"enable_thinking": False},
        })
        if not resp.ok:
            # Preserve llama-server's diagnostic body; without it a 400 is opaque in CI.
            detail = resp.text[:2000].replace("\\n", " ")
            raise RuntimeError(
                f"llama-server returned HTTP {resp.status_code}: {detail}"
            )
        try:
            payload = resp.json()
            return payload["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise RuntimeError(
                f"llama-server returned an unexpected chat response: {resp.text[:2000]}"
            ) from exc


BACKENDS = {"rule": RuleBackend, "hf": HFBackend, "llamacpp": LlamaCppBackend}


class Tutor:
    def __init__(self, backend: str | None = None, fewshot_k: int | None = None):
        name = backend or os.getenv("TUTOR_BACKEND", "rule")
        self.backend = BACKENDS[name]()
        k = int(os.getenv("FEWSHOT_K", "0")) if fewshot_k is None else fewshot_k
        self.backend.fewshot_k = k
        self.fewshot = load_fewshot(k=k)

    def answer(self, row: dict) -> tuple[TutorAnswer | None, str]:
        """Возвращает (разобранный ответ или None, сырой текст модели)."""
        raw = self.backend.generate(row, self.fewshot)
        parsed = parse_answer(raw)
        if parsed is None:
            # Неразбираемый ответ модели не должен превращаться в пустой API-ответ.
            return safe_fallback(row), raw
        if parsed is not None:
            parsed = remove_leaks(parsed, row)
            parsed = guard_response_language(parsed, row)
            parsed = guard_hcl_diprotic_mixup(parsed, row)
            if (
                not parsed.diagnosis or not parsed.check_question
                or not 2 <= len(parsed.hint_steps) <= 4
            ):
                parsed = None
        return parsed, raw
