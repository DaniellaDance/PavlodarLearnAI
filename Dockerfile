# Образ решения команды. Базовый образ организатора содержит llama.cpp (CPU),
# Python с зависимостями сервиса и базовую модель Qwen3.5-0.8B.
ARG BASE_IMAGE=ghcr.io/pavlentiyys/ai-hackathon-base:latest
FROM ${BASE_IMAGE}

WORKDIR /srv/tutor
COPY requirements.txt .
RUN pip3 install --no-cache-dir --break-system-packages -r requirements.txt

COPY app/ app/
COPY web/ web/
COPY prompts/ prompts/
COPY data/train.csv data/train.csv
COPY data/check.csv data/check.csv
COPY bench/ bench/

# Забираем закреплённый артефакт Release на этапе BUILD.
# После сборки контейнер полностью автономен и запускается с --network none.
ARG MODEL_URL=https://github.com/DaniellaDance/PavlodarLearnAI/releases/download/v1.00/model.gguf
ARG MODEL_SHA256=bf71c40dca6f6a17d119b1f47f11566ee567c4a8cbdc7dbb9b5893d49c6e75c3
RUN mkdir -p /srv/tutor/models \
    && curl --fail --location --retry 3 --retry-delay 2 "${MODEL_URL}" -o /srv/tutor/models/model.gguf \
    && echo "${MODEL_SHA256}  /srv/tutor/models/model.gguf" | sha256sum --check -

COPY docker/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Два наиболее релевантных примера подбираются по предмету и языку.
# Полный выходной лимит сохранён; скорость проверяется отдельным строгим бенчмарком.
ENV TUTOR_BACKEND=llamacpp \
    MODEL_PATH=/srv/tutor/models/model.gguf \
    LLAMA_URL=http://127.0.0.1:8081 \
    LLAMA_THREADS=4 \
    LLAMA_CTX_SIZE=8192 \
    FEWSHOT_K=2 \
    MAX_NEW_TOKENS=256 \
    BENCH_MODEL_PATH=/srv/tutor/models/model.gguf

EXPOSE 8000
ENTRYPOINT ["/entrypoint.sh"]
