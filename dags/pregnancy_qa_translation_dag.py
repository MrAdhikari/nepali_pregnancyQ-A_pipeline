from datetime import datetime, timedelta
from pathlib import Path

import psycopg
from airflow import DAG
from airflow.decorators import task

from src.translate import translate_pending_records


PROJECT_DIR = Path("/opt/airflow")
SCHEMA_PATH = PROJECT_DIR / "sql/schema.sql"


with DAG(
    dag_id="nepali_pregnancy_qa_translation",
    description="Translate pending Nepali Q&A records to English locally",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    default_args={
        "owner": "data-engineering",
        "retries": 2,
        "retry_delay": timedelta(minutes=5),
    },
    tags=["nepali", "translation"],
) as dag:

    @task
    def translate_pending() -> dict[str, int]:
        connection = psycopg.connect(
            "postgresql://pregnancy:pregnancy@postgres:5432/pregnancy"
        )
        try:
            with connection.cursor() as cursor:
                cursor.execute(SCHEMA_PATH.read_text(encoding="utf-8"))
            connection.commit()
            return translate_pending_records(connection)
        finally:
            connection.close()

    translate_pending()
