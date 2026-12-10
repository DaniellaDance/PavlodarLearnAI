"""Compare real GGUF tutor responses across learning modes and dataset strata.

Runs every held-out row once in Blitz and once in Lecture. Produces a
machine-readable JSON report and a compact CSV grouped by mode, subject,
language, and whether the student's supplied answer is correct.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import time
from collections import defaultdict
from pathlib import Path

import requests

from app.leak import is_same_answer, leaks_answer
from app.tutor import parse_answer

SUBJECTS = ("math", "physics", "chemistry", "informatics")
LANGUAGES = ("ru", "kk")
MODES = ("blitz", "lecture")


def language_ok(text: str, language: str) -> bool:
    letters = [char for char in text if char.isalpha()]
    if not letters:
        return False
    cyrillic_ratio = sum("\u0400" <= char <= "\u04ff" for char in letters) / len(letters)
    kazakh_specific = any(char in "әғқңөұүһіӘҒҚҢӨҰҮҺІ" for char in text)
    if language == "kk":
        return cyrillic_ratio >= 0.45 and kazakh_specific
    return cyrillic_ratio >= 0.55 and not kazakh_specific


def percentile(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[max(0, math.ceil(q * len(ordered)) - 1)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--csv", default="data/check.csv")
    parser.add_argument("--timeout", type=int, default=90)
    parser.add_argument("--json-out", default="mode_benchmark.json")
    parser.add_argument("--csv-out", default="mode_benchmark.csv")
    parser.add_argument("--review-csv", default="mode_human_review.csv")
    args = parser.parse_args()

    with Path(args.csv).open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 100:
        raise SystemExit(f"Expected 100 held-out rows, got {len(rows)}")

    expected = {f"{subject}/{language}" for subject in SUBJECTS for language in LANGUAGES}
    observed = {f"{row['subject']}/{row['language']}" for row in rows}
    missing = sorted(expected - observed)
    if missing:
        raise SystemExit("Missing subject/language groups: " + ", ".join(missing))

    session = requests.Session()
    results: list[dict] = []
    for mode in MODES:
        for index, row in enumerate(rows, 1):
            payload = {key: row[key] for key in (
                "id", "subject", "language", "task", "correct_answer", "student_answer"
            )}
            payload["learning_mode"] = mode
            started = time.perf_counter()
            error = ""
            parsed = None
            raw = ""
            try:
                response = session.post(
                    args.url.rstrip("/") + "/tutor", json=payload, timeout=args.timeout
                )
                response.raise_for_status()
                raw = json.dumps(response.json(), ensure_ascii=False)
                parsed = parse_answer(raw)
            except Exception as exc:  # record failures; do not hide them
                error = f"{type(exc).__name__}: {exc}"
            latency = time.perf_counter() - started

            student_correct = is_same_answer(row["student_answer"], row["correct_answer"])
            answer_text = parsed.text() if parsed else ""
            results.append({
                "id": row["id"],
                "mode": mode,
                "subject": row["subject"],
                "language": row["language"],
                "student_answer_type": "correct" if student_correct else "incorrect",
                "json_ok": parsed is not None,
                "language_ok": bool(parsed) and language_ok(answer_text, row["language"]),
                "answer_leak": bool(parsed) and not student_correct and leaks_answer(
                    answer_text, row["correct_answer"], row["task"]
                ),
                "latency_s": latency,
                "diagnosis": parsed.diagnosis if parsed else "",
                "hint_steps": parsed.hint_steps if parsed else [],
                "check_question": parsed.check_question if parsed else "",
                "error": error,
            })
            if index % 10 == 0:
                print(f"{mode}: {index}/100 completed", flush=True)

    grouped: dict[tuple, list[dict]] = defaultdict(list)
    for item in results:
        grouped[(
            item["mode"], item["subject"], item["language"],
            item["student_answer_type"]
        )].append(item)

    table = []
    for mode in MODES:
        for subject in SUBJECTS:
            for language in LANGUAGES:
                for answer_type in ("correct", "incorrect"):
                    items = grouped[(mode, subject, language, answer_type)]
                    times = [item["latency_s"] for item in items]
                    n = len(items)
                    table.append({
                        "mode": mode,
                        "subject": subject,
                        "language": language,
                        "student_answer_type": answer_type,
                        "records": n,
                        "avg_s": round(statistics.mean(times), 3) if n else None,
                        "p50_s": round(percentile(times, 0.50), 3) if n else None,
                        "p95_s": round(percentile(times, 0.95), 3) if n else None,
                        "max_s": round(max(times), 3) if n else None,
                        "json_rate": round(sum(x["json_ok"] for x in items) / n, 4) if n else None,
                        "language_rate": round(sum(x["language_ok"] for x in items) / n, 4) if n else None,
                        "answer_leaks": sum(x["answer_leak"] for x in items),
                        "errors": sum(bool(x["error"]) for x in items),
                    })

    payload = {
        "endpoint": args.url,
        "dataset_rows": len(rows),
        "model_calls_expected": len(rows) * len(MODES),
        "model_calls_completed": len(results),
        "summary": {
            mode: {
                "records": sum(x["mode"] == mode for x in results),
                "avg_s": round(statistics.mean(
                    x["latency_s"] for x in results if x["mode"] == mode
                ), 3),
                "p50_s": round(percentile(
                    [x["latency_s"] for x in results if x["mode"] == mode], 0.50
                ), 3),
                "p95_s": round(percentile(
                    [x["latency_s"] for x in results if x["mode"] == mode], 0.95
                ), 3),
                "json_failures": sum(
                    x["mode"] == mode and not x["json_ok"] for x in results
                ),
                "answer_leaks": sum(
                    x["mode"] == mode and x["answer_leak"] for x in results
                ),
                "errors": sum(
                    x["mode"] == mode and bool(x["error"]) for x in results
                ),
            } for mode in MODES
        },
        "group_table": table,
        "responses": results,
        "note": "Latency is measured end-to-end per HTTP request. Scientific and pedagogical correctness still require human review.",
    }
    Path(args.json_out).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    with Path(args.csv_out).open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)

    source_by_id = {row["id"]: row for row in rows}
    review_fields = [
        "id", "mode", "subject", "language", "level", "topic", "task",
        "student_answer", "correct_answer_for_reviewer_only", "diagnosis",
        "hint_steps", "check_question", "automated_language_ok",
        "automated_answer_leak", "scientific_accuracy_1_to_5",
        "language_quality_1_to_5", "diagnosis_quality_1_to_5",
        "hint_quality_1_to_5", "mode_fit_1_to_5",
        "answer_not_revealed_1_to_5", "reviewer_notes",
    ]
    with Path(args.review_csv).open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=review_fields)
        writer.writeheader()
        for item in results:
            source = source_by_id[item["id"]]
            writer.writerow({
                "id": item["id"], "mode": item["mode"],
                "subject": item["subject"], "language": item["language"],
                "level": source.get("level", ""), "topic": source.get("topic", ""),
                "task": source.get("task", ""),
                "student_answer": source.get("student_answer", ""),
                "correct_answer_for_reviewer_only": source.get("correct_answer", ""),
                "diagnosis": item["diagnosis"],
                "hint_steps": " | ".join(item["hint_steps"]),
                "check_question": item["check_question"],
                "automated_language_ok": item["language_ok"],
                "automated_answer_leak": item["answer_leak"],
                "scientific_accuracy_1_to_5": "",
                "language_quality_1_to_5": "",
                "diagnosis_quality_1_to_5": "",
                "hint_quality_1_to_5": "",
                "mode_fit_1_to_5": "",
                "answer_not_revealed_1_to_5": "",
                "reviewer_notes": "",
            })

    print("\n=== MODE / SUBJECT / LANGUAGE / ANSWER-TYPE BENCHMARK ===")
    print("mode,subject,language,answer_type,n,avg_s,p50_s,p95_s,max_s,json,lang,leaks,errors")
    for row in table:
        print(
            f"{row['mode']},{row['subject']},{row['language']},"
            f"{row['student_answer_type']},{row['records']},{row['avg_s']},"
            f"{row['p50_s']},{row['p95_s']},{row['max_s']},"
            f"{row['json_rate']},{row['language_rate']},"
            f"{row['answer_leaks']},{row['errors']}"
        )

    failures = []
    if len(results) != 200:
        failures.append(f"expected 200 model calls, got {len(results)}")
    for row in table:
        if row["records"] == 0:
            failures.append(
                f"empty group: {row['mode']}/{row['subject']}/"
                f"{row['language']}/{row['student_answer_type']}"
            )
        if row["answer_leaks"]:
            failures.append(
                f"answer leaks: {row['mode']}/{row['subject']}/"
                f"{row['language']}/{row['student_answer_type']}"
            )
    if failures:
        raise SystemExit("MODE BENCHMARK FAILED: " + "; ".join(failures))
    print(f"Saved {args.json_out}, {args.csv_out}, and {args.review_csv}")


if __name__ == "__main__":
    main()
