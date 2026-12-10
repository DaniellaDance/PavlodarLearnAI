"""Preflight language and hint sample: one incorrect-answer task per subject/language, both modes."""
from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path

import requests

from app.leak import is_same_answer, leaks_answer
from app.tutor import parse_answer
from bench.evaluate_modes import language_ok

SUBJECTS = ("math", "physics", "chemistry", "informatics")
LANGUAGES = ("ru", "kk")
MODES = ("blitz", "lecture")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True)
    parser.add_argument("--csv", default="data/check.csv")
    parser.add_argument("--timeout", type=int, default=90)
    parser.add_argument("--json-out", default="language_preflight.json")
    parser.add_argument("--review-csv", default="language_preflight_review.csv")
    args = parser.parse_args()

    with Path(args.csv).open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))

    selected = []
    for subject in SUBJECTS:
        for language in LANGUAGES:
            candidates = [
                row for row in rows
                if row["subject"] == subject
                and row["language"] == language
                and not is_same_answer(row["student_answer"], row["correct_answer"])
            ]
            if not candidates:
                raise SystemExit(f"No incorrect-answer sample for {subject}/{language}")
            selected.append(candidates[0])

    session = requests.Session()
    results = []
    for mode in MODES:
        for row in selected:
            payload = {
                key: row[key] for key in (
                    "id", "subject", "language", "task", "correct_answer", "student_answer"
                )
            }
            payload["learning_mode"] = mode
            started = time.perf_counter()
            error = ""
            answer = None
            try:
                response = session.post(
                    args.url.rstrip("/") + "/tutor", json=payload, timeout=args.timeout
                )
                response.raise_for_status()
                answer = parse_answer(json.dumps(response.json(), ensure_ascii=False))
            except Exception as exc:
                error = f"{type(exc).__name__}: {exc}"
            elapsed = time.perf_counter() - started
            text = answer.text() if answer else ""
            lang_ok = bool(answer) and language_ok(text, row["language"])
            leak = bool(answer) and leaks_answer(text, row["correct_answer"], row["task"])
            results.append({
                "id": row["id"], "mode": mode, "subject": row["subject"],
                "language": row["language"], "topic": row.get("topic", ""),
                "task": row["task"], "student_answer": row["student_answer"],
                "diagnosis": answer.diagnosis if answer else "",
                "hint_steps": answer.hint_steps if answer else [],
                "check_question": answer.check_question if answer else "",
                "json_ok": answer is not None, "language_ok": lang_ok,
                "answer_leak": leak, "latency_s": round(elapsed, 3), "error": error,
            })
            print(f"{mode} {row['subject']}/{row['language']} id={row['id']} "
                  f"json={answer is not None} language={lang_ok} leak={leak}", flush=True)

    payload = {
        "sample_rows": len(selected),
        "model_calls_expected": len(selected) * len(MODES),
        "model_calls_completed": len(results),
        "language_failures": sum(not item["language_ok"] for item in results),
        "json_failures": sum(not item["json_ok"] for item in results),
        "answer_leaks": sum(item["answer_leak"] for item in results),
        "responses": results,
        "note": "Automated language and answer-leak checks are not a substitute for human scientific and pedagogical review.",
    }
    Path(args.json_out).write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    fields = [
        "id", "mode", "subject", "language", "topic", "task", "student_answer",
        "diagnosis", "hint_steps", "check_question", "json_ok", "language_ok",
        "answer_leak", "scientific_accuracy_1_to_5", "language_quality_1_to_5",
        "hint_quality_1_to_5", "mode_fit_1_to_5", "reviewer_notes",
    ]
    with Path(args.review_csv).open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for item in results:
            writer.writerow({
                **{key: item[key] for key in fields if key in item},
                "hint_steps": " | ".join(item["hint_steps"]),
                "scientific_accuracy_1_to_5": "",
                "language_quality_1_to_5": "",
                "hint_quality_1_to_5": "",
                "mode_fit_1_to_5": "",
                "reviewer_notes": "",
            })

    failures = [
        f"expected 16 calls, got {len(results)}" if len(results) != 16 else "",
        f"JSON failures={payload['json_failures']}" if payload["json_failures"] else "",
        f"language failures={payload['language_failures']}" if payload["language_failures"] else "",
        f"answer leaks={payload['answer_leaks']}" if payload["answer_leaks"] else "",
    ]
    failures = [failure for failure in failures if failure]
    if failures:
        raise SystemExit("LANGUAGE PREFLIGHT FAILED: " + "; ".join(failures))
    print(f"Language preflight passed; review sheet saved to {args.review_csv}")


if __name__ == "__main__":
    main()
