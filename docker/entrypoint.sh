#!/usr/bin/env bash
# Запускает llama-server с моделью и HTTP-сервис репетитора на порту 8000.
set -euo pipefail

if [ ! -f "${MODEL_PATH}" ]; then
  if [ -n "${BASE_MODEL_PATH:-}" ] && [ -f "${BASE_MODEL_PATH}" ]; then
    echo "Нет ${MODEL_PATH} — запускаю базовую модель без дообучения (${BASE_MODEL_PATH})" >&2
    MODEL_PATH="${BASE_MODEL_PATH}"
  else
    echo "Нет модели ${MODEL_PATH}: положите GGUF-файл в models/model.gguf (см. README)" >&2
    exit 1
  fi
fi

LLAMA_BIN="${LLAMA_BIN:-/app/llama-server}"
command -v "${LLAMA_BIN}" >/dev/null 2>&1 || LLAMA_BIN="$(command -v llama-server)"

# Контекст 8192 покрывает проверенный промпт на 5421 токен и резерв для генерации.
LLAMA_CTX_SIZE="${LLAMA_CTX_SIZE:-8192}"
"${LLAMA_BIN}" -m "${MODEL_PATH}" --host 127.0.0.1 --port 8081 \
  -t "${LLAMA_THREADS}" -c "${LLAMA_CTX_SIZE}" --log-disable &

# ждём, пока модель загрузится (лимит по ТЗ — 60 секунд)
ready=0
for _ in $(seq 1 60); do
  if curl -sf http://127.0.0.1:8081/health >/dev/null; then
    ready=1
    break
  fi
  sleep 1
done
if [ "${ready}" -ne 1 ]; then
  echo "llama-server не стал готов за 60 секунд" >&2
  exit 1
fi

exec python3 -m uvicorn app.server:app --host 0.0.0.0 --port 8000
