# Nepali Pregnancy Q&A Data Pipeline

An Apache Airflow and PostgreSQL ETL project for a Nepali pregnancy
question-and-answer dataset.

## Dataset

The source file is `data/raw/finalQA.xls`. It contains 21,519 records with:

- `SN`: source serial number
- `Question`: Nepali question
- `Intent`: associated intent/category
- `Answer`: corresponding answer

Repeated questions and repeated source serial numbers are preserved as source
relationships. PostgreSQL uses a generated record ID and a
`(batch_id, source_row_number)` uniqueness key instead of `SN`. Batch IDs are
derived from the source file contents so rerunning an unchanged source is
idempotent.

## Run the Python pipeline

```bash
uv run python -m src.main
```

## Run tests

```bash
uv run pytest -q
```

## Run with Docker Compose

```bash
docker compose up --build
```

Airflow UI: http://localhost:8080 (local login: `admin` / `admin`).
PostgreSQL is available on `localhost:5432`; the warehouse database is
`pregnancy` with local-development credentials `pregnancy` / `pregnancy`.

The Airflow metadata database uses the separate `airflow` database. These
credentials are for local development only and should be changed before
exposing services beyond your machine.

## Translate records to English

The manually triggered `nepali_pregnancy_qa_translation` DAG translates
pending records in PostgreSQL into `question_en`, `intent_en`, and `answer_en`.
It uses Meta's NLLB-200 distilled 600M model inside the local Airflow container;
the source Q&A text is not sent to an external translation service. The model
weights are downloaded on the first run and cached in a Docker volume, so allow
several gigabytes of disk space. CPU translation of the full dataset may take
a while. The translation DAG is resumable: successful records are saved in
small batches and retries process only rows still missing translations.

To run it, rebuild/start the stack, open Airflow at http://localhost:8080, and
manually trigger `nepali_pregnancy_qa_translation`.

The model is licensed CC-BY-NC 4.0 (non-commercial use only). Its output is a
draft translation of pregnancy-related material and should be reviewed by a
fluent Nepali speaker before publication or health-related use.

## Search the Q&A content

The local search interface is available at http://localhost:8501 after starting
the Docker Compose stack. Search supports Nepali and English words across
questions, answers, and topics, with an optional topic filter. It shows
translated text when available and searches the latest loaded batch.