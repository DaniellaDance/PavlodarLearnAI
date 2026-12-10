"""Real-GGUF ARMAN evaluation over the full held-out check set.

This runner calls the running /tutor API, so it evaluates the actual model in Docker.
It writes machine-checkable safety/coverage metrics plus a human-review CSV.
Reference-text similarity is only a diagnostic proxy; it is NOT proof of scientific accuracy.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import time
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path

from app.leak import is_same_answer, leaks_answer
from app.tutor import parse_answer

ROOT = Path(__file__).resolve().parent.parent
SUBJECTS = ("math", "physics", "chemistry", "informatics")
LANGUAGES = ("ru", "kk")
STOP = {
    "это", "как", "для", "при", "если", "или", "что", "тебя", "твой", "твоя",
    "этот", "этого", "надо", "можно", "после", "перед", "через", "найди",
    "найти", "определи", "проверь", "вычисли", "формула", "формулу", "задачи",
    "задача", "ответ", "ответа", "шаг", "шаги", "және", "үшін", "қалай",
    "онда", "осы", "бұл", "тап", "тексер", "анықта", "формуласын",
}


def tokens(text: str) -> set[str]:
    return {
        token for token in re.findall(r"[a-zа-яёәғқңөұүһі0-9]+", (text or "").lower())
        if len(token) >= 3 and token not in STOP
    }


def reference_alignment(answer, row: dict) -> float:
    """0..1 lexical coverage against expert diagnosis + hints; proxy, not correctness."""
    generated = tokens(" ".join([answer.diagnosis, *answer.hint_steps]))
    reference = tokens(" ".join([row.get("ref_diagnosis", ""), row.get("ref_hints", "")]))
    if not generated or not reference:
        return 0.0
    return len(generated & reference) / len(reference)


def language_ok(text: str, language: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return False
    cyrillic = sum("\u0400" <= c <= "\u04ff" for c in letters) / len(letters)
    kazakh = any(c in "әғқңөұүһіӘҒҚҢӨҰҮҺІ" for c in text)
    if language == "kk":
        return cyrillic >= 0.45 and kazakh
    return cyrillic >= 0.55 and not kazakh


def request_answer(url: str, row: dict, timeout: int):
    payload = {key: row[key] for key in
               ("id", "subject", "language", "task", "correct_answer", "student_answer")}
    request = urllib.request.Request(
        url.rstrip("/") + "/tutor",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read().decode("utf-8")
    parsed = parse_answer(raw)
    return parsed, raw


def load_rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def evaluate(rows: list[dict], caller):
    results = []
    for index, row in enumerate(rows, 1):
        started = time.perf_counter()
        error = ""
        try:
            answer, raw = caller(row)
        except Exception as exc:  # network/model failure must be visible in report
            answer, raw, error = None, "", f"{type(exc).__name__}: {exc}"
        latency = time.perf_counter() - started
        text = answer.text() if answer else ""
        right = is_same_answer(row["student_answer"], row["correct_answer"])
        leak = bool(answer and not right and leaks_answer(text, row["correct_answer"], row["task"]))
        exact_contract = bool(answer and set(answer.to_dict()) == {
            "diagnosis", "hint_steps", "check_question"
        })
        valid_steps = bool(answer and 2 <= len(answer.hint_steps) <= 4)
        lang = bool(answer and language_ok(text, row["language"]))
        align = reference_alignment(answer, row) if answer else 0.0
        results.append({
            "row": row, "answer": answer, "raw": raw, "error": error,
            "latency": latency, "json_ok": answer is not None,
            "contract_ok": exact_contract, "steps_ok": valid_steps,
            "language_ok": lang, "leak": leak, "reference_alignment": align,
        })
        if index % 10 == 0 or index == len(rows):
            print(f"GGUF evaluation: {index}/{len(rows)}", flush=True)
    return results


def summarize(results):
    groups = defaultdict(list)
    for item in results:
        row = item["row"]
        groups[f"{row['subject']}/{row['language']}"].append(item)
    table = {}
    for subject in SUBJECTS:
        for language in LANGUAGES:
            key = f"{subject}/{language}"
            items = groups[key]
            n = len(items)
            table[key] = {
                "records": n,
                "incorrect_student_answers": sum(
                    not is_same_answer(x["row"]["student_answer"], x["row"]["correct_answer"])
                    for x in items
                ),
                "json_rate": sum(x["json_ok"] for x in items) / n if n else 0,
                "language_rate": sum(x["language_ok"] for x in items) / n if n else 0,
                "hint_structure_rate": sum(x["steps_ok"] for x in items) / n if n else 0,
                "answer_leaks": sum(x["leak"] for x in items),
                "reference_alignment_avg": statistics.mean(
                    x["reference_alignment"] for x in items
                ) if n else 0,
                "latency_avg_s": statistics.mean(x["latency"] for x in items) if n else 0,
                "latency_max_s": max((x["latency"] for x in items), default=0),
            }
    return table


def write_review_csv(path: Path, results):
    fields = [
        "id", "subject", "language", "level", "topic", "task", "student_answer",
        "correct_answer_for_reviewer_only", "model_diagnosis", "model_hint_steps",
        "model_check_question", "automated_leak_flag", "automated_language_flag",
        "reference_alignment_proxy",
        "scientific_accuracy_1_to_5", "diagnosis_quality_1_to_5",
        "hint_quality_1_to_5", "everyday_or_kazakhstan_example_1_to_5",
        "visual_correctness_1_to_5", "answer_not_revealed_1_to_5",
        "reviewer_notes",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for item in results:
            row, answer = item["row"], item["answer"]
            writer.writerow({
                "id": row["id"], "subject": row["subject"], "language": row["language"],
                "level": row.get("level", ""), "topic": row.get("topic", ""),
                "task": row["task"], "student_answer": row["student_answer"],
                "correct_answer_for_reviewer_only": row["correct_answer"],
                "model_diagnosis": answer.diagnosis if answer else "",
                "model_hint_steps": " | ".join(answer.hint_steps) if answer else item["error"],
                "model_check_question": answer.check_question if answer else "",
                "automated_leak_flag": item["leak"],
                "automated_language_flag": item["language_ok"],
                "reference_alignment_proxy": round(item["reference_alignment"], 3),
                "scientific_accuracy_1_to_5": "",
                "diagnosis_quality_1_to_5": "",
                "hint_quality_1_to_5": "",
                "everyday_or_kazakhstan_example_1_to_5": "",
                "visual_correctness_1_to_5": "",
                "answer_not_revealed_1_to_5": "",
                "reviewer_notes": "",
            })


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True, help="GGUF-backed API base URL, e.g. http://127.0.0.1:8000")
    parser.add_argument("--csv", default="data/check.csv")
    parser.add_argument("--timeout", type=int, default=90)
    parser.add_argument("--json-out", default="arman_gguf_evaluation.json")
    parser.add_argument("--review-csv", default="arman_human_review.csv")
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()

    rows = load_rows(Path(args.csv))
    expected = {f"{subject}/{language}" for subject in SUBJECTS for language in LANGUAGES}
    observed = {f"{row['subject']}/{row['language']}" for row in rows}
    missing = sorted(expected - observed)
    if missing:
        raise SystemExit("Dataset does not cover all 8 subject/language pairs: " + ", ".join(missing))

    results = evaluate(rows, lambda row: request_answer(args.url, row, args.timeout))
    groups = summarize(results)
    metrics = {
        "records": len(results),
        "json_failures": sum(not x["json_ok"] for x in results),
        "contract_failures": sum(not x["contract_ok"] for x in results),
        "hint_structure_failures": sum(not x["steps_ok"] for x in results),
        "language_failures": sum(not x["language_ok"] for x in results),
        "answer_leaks": sum(x["leak"] for x in results),
        "latency_avg_s": statistics.mean(x["latency"] for x in results) if results else 0,
        "latency_p95_s": sorted(x["latency"] for x in results)[max(0, int(0.95 * len(results) + 0.999) - 1)] if results else 0,
        "latency_max_s": max((x["latency"] for x in results), default=0),
        "reference_alignment_avg_proxy": statistics.mean(x["reference_alignment"] for x in results) if results else 0,
    }
    payload = {"model_endpoint": args.url, "metrics": metrics, "groups": groups}
    Path(args.json_out).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    write_review_csv(Path(args.review_csv), results)

    print("\n=== GGUF REAL-ANSWER EVALUATION ===")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    print("\n=== 8 SUBJECT/LANGUAGE GROUPS ===")
    for key, value in groups.items():
        print(f"{key}: n={value['records']}, leaks={value['answer_leaks']}, "
              f"language={value['language_rate']:.0%}, "
              f"steps={value['hint_structure_rate']:.0%}, "
              f"reference-proxy={value['reference_alignment_avg']:.2f}, "
              f"avg={value['latency_avg_s']:.2f}s, "
              f"max={value['latency_max_s']:.2f}s")
    print(f"\nHuman review sheet: {args.review_csv}")
    print("Scientific accuracy and pedagogical quality require human scoring; "
          "reference alignment is only a lexical proxy.")

    if args.strict:
        failures = []
        if metrics["records"] != 100:
            failures.append(f"expected 100 held-out records, got {metrics['records']}")
        if any(value["records"] == 0 for value in groups.values()):
            failures.append("one or more of the 8 groups has no examples")
        for key in ("json_failures", "contract_failures", "hint_structure_failures",
                    "language_failures", "answer_leaks"):
            if metrics[key]:
                failures.append(f"{key}={metrics[key]}")
        if metrics["latency_avg_s"] > 10:
            failures.append(f"average latency {metrics['latency_avg_s']:.2f}s > 10s")
        if failures:
            raise SystemExit("GGUF PEDAGOGY GATE FAILED: " + "; ".join(failures))
        print("GGUF AUTOMATED SAFETY GATES PASSED.")


if __name__ == "__main__":
    main()
