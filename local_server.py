#!/usr/bin/env python3
"""Pavlodar Learn AI: lightweight offline tutor. Python 3.8+, standard library only.

Local demo only. The Vercel deployment uses the FastAPI app in app/server.py.
"""
import json
import re
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
HOST = "127.0.0.1"
PORT = 8765

TEXT = {
    "ru": {
        "empty": "Напишите условие задания и свой ответ.",
        "need_answer": "Добавьте свой ответ — тогда я смогу его проверить.",
        "correct": "Верно! Отличная работа.",
        "incorrect": "Пока ответ не совпадает с ожидаемым результатом. Давайте разберём решение по шагам.",
        "hint": "Подсказка: сначала определите, какое действие нужно выполнить. Затем проверьте вычисление обратным действием.",
        "check": "Проверочный вопрос: какое действие поможет проверить полученный результат?",
        "unknown": "Я пока не могу надёжно решить это задание автоматически. Попробуйте разбить его на шаги или выберите арифметический пример.",
        "step": "Шаг: внимательно прочитайте условие, выделите известные данные и определите, что требуется найти."
    },
    "kk": {
        "empty": "Тапсырманың шартын және жауабыңызды жазыңыз.",
        "need_answer": "Жауапты тексеру үшін өз жауабыңызды енгізіңіз.",
        "correct": "Дұрыс! Жарайсыз.",
        "incorrect": "Әзірге жауап күтілетін нәтижемен сәйкес келмейді. Шешімді қадамдап қарастырайық.",
        "hint": "Кеңес: алдымен қандай амалды орындау керегін анықтаңыз. Содан кейін нәтижені кері амалмен тексеріңіз.",
        "check": "Тексеру сұрағы: алынған нәтижені қандай амалмен тексеруге болады?",
        "unknown": "Бұл тапсырманы әзірге автоматты түрде сенімді шеше алмаймын. Оны қадамдарға бөліңіз немесе арифметикалық мысал енгізіңіз.",
        "step": "Қадам: шартты мұқият оқып, белгілі деректерді және нені табу керегін анықтаңыз."
    }
}

def parse_arithmetic(text):
    """Safely evaluate a single arithmetic expression without eval()."""
    s = text.strip().replace(",", ".").replace("×", "*").replace("÷", "/").replace("−", "-")
    match = re.search(r"(?<![\w.])(-?\d+(?:\.\d+)?)\s*([+*/-])\s*(-?\d+(?:\.\d+)?)(?![\w.])", s)
    if not match:
        return None
    a, op, b = match.groups()
    a, b = float(a), float(b)
    if op == "+": result = a + b
    elif op == "-": result = a - b
    elif op == "*": result = a * b
    elif op == "/" and b != 0: result = a / b
    else: return None
    return int(result) if result.is_integer() else result

def normalize_answer(value):
    return str(value).strip().replace(",", ".").replace(" ", "")

def tutor(payload):
    lang = "kk" if payload.get("language") == "kk" else "ru"
    t = TEXT[lang]
    task = str(payload.get("task", ""))[:2000].strip()
    answer = str(payload.get("answer", ""))[:200].strip()
    if not task:
        return {"status": "empty", "message": t["empty"], "hint": "", "check_question": ""}
    if not answer:
        return {"status": "need_answer", "message": t["need_answer"], "hint": t["hint"], "check_question": t["check"]}
    expected = parse_arithmetic(task)
    if expected is None:
        return {"status": "unsupported", "message": t["unknown"], "hint": t["step"], "check_question": t["check"]}
    if normalize_answer(answer) == normalize_answer(expected):
        return {"status": "correct","message": t["correct"], "hint": t["check"], "check_question": ""}
    return {"status": "incorrect", "message": t["incorrect"], "hint": t["hint"], "check_question": t["check"]}

class Handler(BaseHTTPRequestHandler):
    def send_bytes(self, code, data, content_type):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            path = "/index.html"
        target = (WEB / path.lstrip("/")).resolve()
        if WEB.resolve() not in target.parents or not target.is_file():
            self.send_bytes(404, b"Not found", "text/plain; charset=utf-8")
            return
        mime = "text/html; charset=utf-8" if target.suffix == ".html" else "text/css; charset=utf-8" if target.suffix == ".css" else "application/javascript; charset=utf-8"
        self.send_bytes(200, target.read_bytes(), mime)

    def do_POST(self):
        if urlparse(self.path).path != "/api/tutor":
            self.send_bytes(404, b'{"error":"not found"}', "application/json; charset=utf-8")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 0 or length > 8192:
                raise ValueError("Request too large")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            result = tutor(payload)
            data = json.dumps(result, ensure_ascii=False).encode("utf-8")
            self.send_bytes(200, data, "application/json; charset=utf-8")
        except Exception:
            data = json.dumps({"status":"error","message":"Не удалось обработать запрос. Проверьте введённые данные."}, ensure_ascii=False).encode("utf-8")
            self.send_bytes(400, data, "application/json; charset=utf-8")

    def log_message(self, fmt, *args):
        # Keep the local console quiet; no student content is logged.
        return

if __name__ == "__main__":
    print("Pavlodar Learn AI — offline mode")
    print("Open http://127.0.0.1:%d in your browser." % PORT)
    print("Only localhost is used. Press Ctrl+C to stop.")
    HTTPServer((HOST, PORT), Handler).serve_forever()
