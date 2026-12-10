"""HTTP API and local web UI for Pavlodar Learn AI."""

import csv
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.tutor import Tutor
from app.leak import is_same_answer

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "train.csv"
PRACTICE_DATA = ROOT / "data" / "ai_cybersecurity_tasks.csv"
WEB = ROOT / "web"

app = FastAPI(title="Pavlodar Learn AI")
tutor = Tutor()


class TutorRequest(BaseModel):
    id: str | int | None = None
    subject: str
    language: str
    task: str = Field(min_length=1, max_length=4000)
    correct_answer: str
    student_answer: str = Field(min_length=1, max_length=500)
    learning_mode: str = Field(default="blitz", pattern=r"^(blitz|lecture)$")


class DemoTutorRequest(BaseModel):
    task_id: int = Field(ge=1)
    subject: str = Field(pattern=r"^(math|physics|chemistry|informatics)$")
    language: str = Field(pattern=r"^(ru|kk)$")
    student_answer: str = Field(min_length=1, max_length=500)
    learning_mode: str = Field(default="blitz", pattern=r"^(blitz|lecture)$")


def load_training_rows() -> list[dict]:
    if not DATA.is_file():
        raise HTTPException(status_code=503, detail="Учебный набор заданий недоступен.")
    with DATA.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    # Keep supplementary practice outside the GGUF training corpus.
    if PRACTICE_DATA.is_file():
        with PRACTICE_DATA.open(encoding="utf-8-sig", newline="") as stream:
            rows.extend(csv.DictReader(stream))
    return rows


@app.get("/")
def home():
    return FileResponse(WEB / "index.html")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/tasks")
def tasks(subject: str, language: str):
    if subject not in {"math", "physics", "chemistry", "informatics"} or language not in {"ru", "kk"}:
        raise HTTPException(status_code=400, detail="Неизвестный предмет или язык.")
    rows = load_training_rows()
    return [
        {"id": int(row["id"]), "task": row["task"], "level": row["level"], "topic": row["topic"]}
        for row in rows
        if row["subject"] == subject and row["language"] == language
    ]



@app.get("/api/examples")
def examples(subject: str, language: str):
    """Read-only example library for the website; never included in model requests."""
    if subject not in {"math", "physics", "chemistry", "informatics"} or language not in {"ru", "kk"}:
        raise HTTPException(status_code=400, detail="Неизвестный предмет или язык.")
    if not DATA.is_file():
        raise HTTPException(status_code=503, detail="Библиотека примеров недоступна.")
    with DATA.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    selected = [
        row for row in rows
        if row.get("subject") == subject
        and row.get("language") == language
        and row.get("ref_diagnosis")
        and row.get("ref_hints")
        and row.get("ref_check")
    ]
    # Mix correct and incorrect student examples where available; expose no expected answer.
    selected.sort(key=lambda row: row.get("is_correct") == "true")
    result = []
    for row in selected[:6]:
        hints = [part.strip() for part in row["ref_hints"].split(" | ") if part.strip()][:4]
        if len(hints) < 2:
            continue
        result.append({
            "topic": row.get("topic", ""),
            "level": row.get("level", ""),
            "task": row.get("task", ""),
            "student_answer": row.get("student_answer", ""),
            "is_correct": row.get("is_correct") == "true",
            "diagnosis": row["ref_diagnosis"],
            "hint_steps": hints,
            "check_question": row["ref_check"],
        })
    return result


@app.post("/api/tutor")
def demo_answer(req: DemoTutorRequest):
    """Student UI route: the expected answer is looked up on the server."""
    row = next(
        (
            item for item in load_training_rows()
            if int(item["id"]) == req.task_id
            and item["subject"] == req.subject
            and item["language"] == req.language
        ),
        None,
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Задание не найдено. Обновите список заданий.")
    model_row = {
        "id": row["id"],
        "subject": row["subject"],
        "language": row["language"],
        "task": row["task"],
        "correct_answer": row["correct_answer"],
        "student_answer": req.student_answer,
        "learning_mode": req.learning_mode,
    }
    parsed, _raw = tutor.answer(model_row)
    if parsed is None:
        raise HTTPException(status_code=503, detail="Не удалось сформировать корректный ответ. Повторите попытку.")
    return parsed.to_dict()

 
@app.post("/api/check")
def check_answer(req: DemoTutorRequest):
    """Return only correctness; never expose the expected answer to the browser."""
    row = next(
        (item for item in load_training_rows()
         if int(item["id"]) == req.task_id
         and item["subject"] == req.subject
         and item["language"] == req.language),
        None,
    )
    if row is None:
        raise HTTPException(status_code=404, detail="Задание не найдено.")
    return {"is_correct": is_same_answer(req.student_answer, row["correct_answer"])}


@app.post("/tutor")
def answer(req: TutorRequest):
    """Official hackathon evaluation contract. Keep this schema unchanged."""
    parsed, _raw = tutor.answer(req.model_dump())
    if parsed is None:
        return {"diagnosis": "", "hint_steps": [], "check_question": ""}
    return parsed.to_dict()


app.mount("/", StaticFiles(directory=str(WEB), html=True), name="web")
