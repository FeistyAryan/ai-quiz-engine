# AI Quiz Engine

Backend MVP for PDF ingestion, quiz generation, quiz retrieval, and adaptive difficulty.

## Stack

- FastAPI
- PostgreSQL
- SQLAlchemy + Alembic
- Celery
- Redis
- PyMuPDF
- DeepSeek API

## Setup

```bash
cp .env.example .env
docker compose up --build
```

API docs:

```text
http://localhost:8000/docs
```

## Environment

Set these in `.env`:

- `APP_PORT`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `POSTGRES_DB`
- `POSTGRES_HOST`
- `POSTGRES_PORT`
- `DEEPSEEK_API_KEY`

## Services

- `app`: FastAPI API server
- `celery_worker`: background quiz generation worker
- `db`: PostgreSQL
- `redis`: Celery broker

## API

Base URL:

```bash
export BASE_URL=http://localhost:8000/api/v1
```

List uploaded documents:

```bash
curl -X GET "$BASE_URL/ingestion/documents"
```

Ingest a PDF:

```bash
curl -X POST "$BASE_URL/ingestion/ingest" \
  -F "file=@path/to/file.pdf"
```

Generate quiz questions for a document:

```bash
curl -X POST "$BASE_URL/ingestion/generate-quiz/1"
```

List topics:

```bash
curl -X GET "$BASE_URL/quiz/topics"
```

Fetch a quiz:

```bash
curl -X GET "$BASE_URL/quiz/1"
```

Fetch a quiz by topic and difficulty:

```bash
curl -G "$BASE_URL/quiz/1" \
  --data-urlencode "topic=Shapes" \
  --data-urlencode "difficulty=MEDIUM"
```

Submit a batch of answers:

```bash
curl -X POST "$BASE_URL/quiz/submit-batch" \
  -H "Content-Type: application/json" \
  -d '{
    "student_id": "S001",
    "answers": [
      {"question_id": 11, "selected_answer": "3"},
      {"question_id": 12, "selected_answer": "True"},
      {"question_id": 13, "selected_answer": "square"},
      {"question_id": 14, "selected_answer": "4"},
      {"question_id": 15, "selected_answer": "False"},
      {"question_id": 16, "selected_answer": "circle"}
    ]
  }'
```

## Adaptive Difficulty

- `5-6` correct: increase difficulty
- `3-4` correct: keep the same difficulty
- `0-2` correct: decrease difficulty

## Notes

- Quiz generation runs in the background through Celery.
- PostgreSQL is required because `questions.options` uses `JSONB`.
