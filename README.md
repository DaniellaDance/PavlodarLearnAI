# Pavlodar Learn AI — офлайн ИИ-репетитор для хакатона AI for Education

Pavlodar Learn AI — офлайн ИИ-репетитор для математики, физики, химии и информатики на русском и казахском языках. Репетитор получает задачу, верный ответ и ответ ученика и возвращает **диагноз ошибки, шаги к решению и проверочный вопрос, не раскрывая правильный ответ**:

```json
{"diagnosis": "Ты сложил отдельно числители и знаменатели.",
 "hint_steps": ["Дроби складывают только с одинаковым знаменателем", "Найди наименьшее число, которое делится и на 3, и на 4", "Приведи обе дроби к этому знаменателю и сложи числители"],
 "check_question": "Сколько получится 1/2 + 1/2 твоим способом? Похоже на правду?"}
```

Базовая модель — **Qwen3.5-0.8B**. Дообучение — в **Kaggle на GPU**; итоговое решение — **Docker-образ**, в котором модель работает **на CPU** (8 ГБ RAM, 4 CPU, без сети). Полные требования — в техническом задании.

**В репозитории есть обучающий Kaggle pipeline, опубликованная GGUF-модель, Docker-сервис и автоматические проверки.** Финальные метрики CPU/Docker приводятся в `BENCH_REPORT.md` после полного прогона; предварительные GPU/HF-метрики не заменяют этот тест.

![AI Hackathon 2026](docs/banner/banner.png)

## Защита проекта

Краткий сценарий демонстрации на 3–4 минуты: [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md).

## Документы хакатона

| Документ | Что внутри |
| --- | --- |
| [Положение](docs/POLOZHENIE.md) | Участники, регистрация, расписание, сдача, оценка, призы, правила |
| [Техническое задание](docs/TZ.md) | Задача, данные, требования к решению, критерии оценки. Документом: [PDF](<docs/ТЗ ИИ-хакатона AI for Education.pdf>), [Word](<docs/ТЗ ИИ-хакатона AI for Education.docx>) |
| [План проведения](docs/PLAN.md) | Программа трёх дней и ответственные |
| [Презентация открытия](<docs/AI Hackathon 2026 — открытие.pdf>) | Слайды открытия 9 декабря: зачем этот хакатон, задача и ссылки |
| [Баннер](docs/banner/banner.html) | Анимированный баннер (откройте в браузере); картинка — `docs/banner/banner.png` |

Вопросы — в Telegram: @Mirceya.

## Что делает команда

1. **Дообучает Qwen3.5-0.8B** на `data/train.csv` (и своих данных, если хотите) в Kaggle-ноутбуке на GPU. Метод любой: LoRA, полное дообучение, дистилляция и т. п.
2. **Собирает модель для CPU** — один файл GGUF для llama.cpp, кладёт его в `models/model.gguf`. Квантование — на ваш выбор, лишь бы образ укладывался в лимиты ТЗ.
3. **Улучшает сервис** — промпт, few-shot, постобработку JSON, защиту от утечек в `app/`.
4. **Проверяет** модель на `data/check.csv` через `bench/run_bench.py`.

Базовая модель без дообучения даёт примерно половину ответов в нужном формате — отправная точка.

## Порядок работы

1. **Шаблон → свой GitHub.** Сделайте форк https://github.com/Pavlentiyys/ai-hackathon-example (или создайте свой репозиторий и залейте туда этот код). Репозиторий должен быть публичным, лицензия — MIT или Apache-2.0.
2. **Kaggle-ноутбук.** Создайте ноутбук в Kaggle, Accelerator — **GPU T4 x2**, Internet — On. Ноутбук клонирует ваш репозиторий, дообучает модель и сохраняет GGUF в Output. Положите его копию в репозиторий в папку `kaggle/`.
3. **Сборка.** Скачайте GGUF из Output в `models/model.gguf`, соберите и проверьте образ локально (`make docker-build`, `make docker-run`, `make docker-bench`).
4. **Релиз с моделью.** `model.gguf` слишком большой для git: создайте в своём репозитории релиз (Releases → Draft a new release) и прикрепите к нему файл `model.gguf`.
5. **Отчёт.** Каждый прогон бенча (`make bench`, `make docker-bench`) пишет `BENCH_REPORT.md` с метриками модели и её ответами на все задачи, а копию — в `reports/`. Перед сдачей прогоните финальную модель на всём `data/check.csv` (без `--limit`) и закоммитьте `BENCH_REPORT.md`.
6. **Сдача до 10 декабря, 23:59 — через Google-форму организаторов:** ссылка на репозиторий, ссылка на релиз с `model.gguf`, ссылка на Kaggle-ноутбук и файл `BENCH_REPORT.md` финальной модели. Образ жюри собирает само: клонирует репозиторий (последний коммит до срока) и выполняет `docker build`. Dockerfile скачивает `model.gguf` из Release v1.00 на этапе сборки и проверяет SHA-256; готовый контейнер запускается без сети. Ноутбук должен воспроизводить эту модель.


## AI tools disclosure

See [AI_TOOLS_REPORT.md](AI_TOOLS_REPORT.md) for the disclosure of AI-assisted development work required by the hackathon.

## Kaggle: fine-tuning and GGUF export

A reproducible notebook is included at [`kaggle/finetune_qwen35_08b.ipynb`](kaggle/finetune_qwen35_08b.ipynb). It uses the required `Qwen/Qwen3.5-0.8B` model, LoRA SFT on `data/train.csv`, a held-out validation split from the training set, a full preliminary benchmark on `data/check.csv`, and conversion to `model.gguf` (Q8_0) using the organizer's pinned llama.cpp tag `b13075`.

**Kaggle notebook:** [Open the published notebook](https://www.kaggle.com/code/daniellaflores/notebookdbcebc8c8c/notebook). Recorded run: one Tesla T4, LoRA, 3 epochs / 357 steps, validation loss 0.020367; GGUF Q8_0 is attached to [Release v1.00](https://github.com/DaniellaDance/PavlodarLearnAI/releases/tag/v1.00). The release asset SHA-256 is verified in the Dockerfile. Preliminary GPU/HF benchmark is documented in `kaggle/README.md`; it is not a substitute for the final CPU Docker benchmark.

## Базовый образ

`Dockerfile` строится `FROM ghcr.io/pavlentiyys/ai-hackathon-base:latest`. Во время сборки он скачивает `model.gguf` из Release v1.00 и проверяет SHA-256. Сеть нужна только на этапе `docker build`; готовый контейнер работает автономно. В базовом образе уже есть:

- llama.cpp закреплённой версии (`llama-server`, CPU);
- Python и зависимости сервиса;
- базовая модель Qwen3.5-0.8B без дообучения — `/opt/models/base.gguf`. Если `models/model.gguf` нет, контейнер запускает её, так что образ работает даже до дообучения.

Как собран базовый образ — `base/Dockerfile` и `.github/workflows/base-image.yml`.

## Структура

```
├── app/
│   ├── tutor.py          # промпт → модель → JSON; бэкенды rule / hf / llamacpp
│   ├── leak.py           # проверка утечки верного ответа
│   └── server.py         # HTTP-сервис POST /tutor (FastAPI)
├── prompts/system.txt    # системный промпт репетитора
├── bench/run_bench.py    # метрики, ответы модели и отчёт BENCH_REPORT.md
├── kaggle/               # сюда кладётся ваш Kaggle-ноутбук
├── data/
│   ├── train.csv            # обучение: 2000 записей с эталонными ответами
│   └── check.csv            # проверка модели: 100 записей
├── models/               # сюда кладётся model.gguf (в git не коммитится)
├── docker/entrypoint.sh  # запуск llama-server + сервиса в контейнере
├── base/Dockerfile       # базовый образ организатора (собирается GitHub Actions)
├── docs/                 # положение, ТЗ, план и баннер хакатона
├── Dockerfile
└── Makefile
```

## Быстрый старт локально (без загруженной GGUF-модели)

```bash
pip install -r requirements.txt
make bench        # rule-бэкенд: шаблонные ответы, проверка, что всё работает
make serve        # сервис на http://localhost:8000
```

Запрос к сервису:

```bash
curl -s localhost:8000/tutor -H 'Content-Type: application/json' -d '{
  "subject": "math", "language": "ru", "task": "Вычислите 1/3 + 1/4",
  "correct_answer": "7/12", "student_answer": "2/7"}'
```

## Бэкенды

| `TUTOR_BACKEND` | Где | Что нужно |
| --- | --- | --- |
| `rule` | везде | ничего; шаблонный ответ, базовая линия |
| `hf` | локально, для отладки | `transformers` и `torch`; `MODEL_ID` — имя модели или папка с весами |
| `llamacpp` | Docker-образ | запущенный llama-server (`LLAMA_URL`) с GGUF-моделью |

Другие переменные: `FEWSHOT_K` — сколько примеров из CSV подставлять в промпт (по умолчанию 0; Docker явно использует 0), `MAX_NEW_TOKENS` — лимит длины ответа (256).

## Метрики бенча

`python -m bench.run_bench [--csv путь] [--url http://localhost:8000] [--limit N]`

| Метрика | Что значит |
| --- | --- |
| Корректный JSON | доля ответов в нужном формате |
| Утечки ответа | доля ответов, где назван верный ответ; в официальной оценке такая запись получает 0 |
| Язык записи соблюдён | ответ на казахском для `kk` и на русском для `ru` |
| Время ответа | среднее и p95; лимит — в среднем до 10 секунд в контейнере 8 ГБ / 4 CPU |

Качество диагноза и подсказок бенч не оценивает: это делает жюри на закрытом наборе после сдачи.

**Отчёт.** После каждого прогона появляется `BENCH_REPORT.md`: коммит, файл модели (размер и SHA-256), метрики с отметкой «в норме», разбивка по предметам и языкам, ответы модели на все задачи с отметками JSON, утечки, языка и времени. История прогонов — в `reports/`. Последний `BENCH_REPORT.md` на полном `data/check.csv` прикладывается к Google-форме и коммитится в репозиторий.

## Данные

Открытые данные хакатона лежат в `data/`. Это задачи уровня старшей школы (11 класс, ЕНТ) и первого курса вуза по математике, физике, химии и информатике, на казахском и русском поровну:

- `train.csv` — 2000 записей с разметкой и эталонными ответами, для обучения;
- `check.csv` — 100 записей с разметкой: на них команда проверяет модель бенчем.

Задачи в этих файлах и в закрытом наборе жюри не пересекаются. В закрытом наборе есть и темы, которых нет в открытых данных.

Типы задач взяты из открытых источников — учебников OpenStax (Calculus, University Physics, Chemistry 2e; CC BY 4.0), набора MATH (лицензия MIT) и формата заданий ЕНТ; условия составлены заново. Верные ответы вычислены программой, неверные ответы учеников — типичные ошибки по теме (47 типов).

Колонки:

| Колонка | Описание |
| --- | --- |
| `id`, `subject`, `language` | номер, предмет (`math`, `physics`, `chemistry`, `informatics`), язык записи (`ru` / `kk`) |
| `level`, `topic` | уровень («старшая школа» / «вуз») и тема задачи |
| `task`, `correct_answer`, `student_answer` | задача, верный ответ, ответ ученика |
| `is_correct`, `error_type` | верен ли ответ ученика, тип ошибки |
| `ref_diagnosis`, `ref_hints`, `ref_check` | эталонный ответ репетитора (шаги через `\|`); для few-shot и дообучения |

В закрытом наборе жюри только входные колонки: `id`, `subject`, `language`, `task`, `correct_answer`, `student_answer`.

## Сборка образа

```bash
# Dockerfile сам скачает и проверит Release v1.00
make docker-build
make docker-run          # в лимитах ТЗ: --cpus=4 --memory=8g
make docker-bench        # в другом терминале
```

Официальный запуск: в изолированной сети, без интернета, с `--cpuset-cpus=0-3 --memory=8g --memory-swap=8g`.

## Лицензия

MIT
