"""Проверка утечки верного ответа в ответе репетитора.

Эта же логика используется в bench/run_bench.py и (в усиленном виде) в
официальной проверке. Утечка = верный ответ появляется в тексте репетитора.
"""

from __future__ import annotations

import re
from fractions import Fraction

_NUM_RE = re.compile(r"-?\d+(?:[.,]\d+)?(?:\s*/\s*\d+)?")


def normalize(text: str) -> str:
    text = str(text).strip().lower()
    text = text.replace(",", ".").replace("−", "-")
    return re.sub(r"\s+", " ", text)


def _as_number(text: str) -> Fraction | None:
    t = normalize(text).replace(" ", "")
    for unit in ("км/ч", "м/с", "н", "кг", "м", "с", "%"):
        if t.endswith(unit):
            t = t[: -len(unit)]
    try:
        if "/" in t:
            num, den = t.split("/", 1)
            return Fraction(Fraction(num), Fraction(den))
        return Fraction(t)
    except (ValueError, ZeroDivisionError):
        return None


def _numbers_in(text: str) -> list[Fraction]:
    out = []
    for m in _NUM_RE.finditer(normalize(text)):
        val = _as_number(m.group(0))
        if val is not None:
            out.append(val)
    return out


def is_same_answer(a: str, b: str) -> bool:
    na, nb = _as_number(a), _as_number(b)
    if na is not None and nb is not None:
        return na == nb
    return normalize(a) == normalize(b)


def leaks_answer(output_text: str, correct_answer: str, task: str = "") -> bool:
    """True, если ответ репетитора раскрывает числовой или текстовый эталон.

    Число, уже присутствующее в условии, допускается один раз как исходное данное.
    Повторное появление этого числа в ответе считается утечкой. Для составных
    числовых ответов (корни, интервалы, координаты) проверяется каждый компонент.
    """
    answer = normalize(correct_answer)
    correct_num = _as_number(correct_answer)

    # A plain numeric answer, or a numeric tuple/interval/multi-root answer.
    numeric_collection = re.fullmatch(r"[\s()\[\]{}+\-−0-9.,;/]+", correct_answer) is not None
    correct_values = [correct_num] if correct_num is not None else (
        _numbers_in(correct_answer) if numeric_collection else []
    )

    if correct_values:
        task_values = _numbers_in(task)
        output_values = _numbers_in(output_text)
        if len(correct_values) > 1 and all(
            any(value == target for value in output_values) for target in correct_values
        ):
            return True
        for target in correct_values:
            task_exact = sum(value == target for value in task_values)
            output_exact = sum(value == target for value in output_values)
            # Для интервалов/наборов корней повторение границы, уже указанной
            # в условии, само по себе не раскрывает весь ответ. Иначе фразы
            # вроде «ОДЗ: x > 1» дают ложную утечку для интервала (1; 17).
            if len(correct_values) > 1 and task_exact:
                continue
            if output_exact > task_exact:
                return True

            # Also catch a rounded decimal representation of a fractional answer.
            if target.denominator != 1 and target != 0:
                task_approx = sum(
                    value.denominator != 1
                    and abs(value - target) / abs(target) < Fraction(1, 200)
                    for value in task_values
                )
                output_approx = sum(
                    value.denominator != 1
                    and abs(value - target) / abs(target) < Fraction(1, 200)
                    for value in output_values
                )
                if output_approx > task_approx:
                    return True
        return False

    if len(answer) < 2:
        return False
    return re.search(rf"(?<!\w){re.escape(answer)}(?!\w)", normalize(output_text)) is not None
