from datetime import datetime, timedelta
from pathlib import Path
import pandas as pd
import psycopg
from airflow import DAG
from airflow.decorators import task

from src.extract import extract_excel
from src.load import batch_id_for_file, load_records
from src.transform import transform_dataset
from src.validate import validate_dataset


PROJECT_DIR = Path("/opt/airflow")
RAW_PATH = PROJECT_DIR / "data/raw/finalQA.xls"
EXTRACTED_PATH = PROJECT_DIR / "data/processed/finalQA_extracted.csv"
CLEANED_PATH = PROJECT_DIR / "data/processed/finalQA_cleaned.csv"
SCHEMA_PATH = PROJECT_DIR / "sql/schema.sql"


default_args = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}


with DAG(
    dag_id="nepali_pregnancy_qa_etl",
    description="Validate, clean, and load Nepali pregnancy Q&A records",
    start_date=datetime(2026, 1, 1),
    schedule="@daily",
    catchup=False,
    default_args=default_args,
    tags=["nepali", "pregnancy", "etl"],
) as dag:

    @task
    def extract() -> dict[str, int]:
        EXTRACTED_PATH.parent.mkdir(parents=True, exist_ok=True)
        df = extract_excel(str(RAW_PATH))
        df.to_csv(EXTRACTED_PATH, index=False, encoding="utf-8")
        return {"records": len(df)}

    @task
    def validate() -> dict[str, int | float | bool]:
        df = pd.read_csv(EXTRACTED_PATH, encoding="utf-8")
        return validate_dataset(df)

    @task
    def transform() -> dict[str, int | float | bool]:
        df = pd.read_csv(EXTRACTED_PATH, encoding="utf-8")
        cleaned_df, report = transform_dataset(df)
        cleaned_df.to_csv(CLEANED_PATH, index=False, encoding="utf-8")
        return report

    @task
    def load() -> dict[str, int | str]:
        cleaned_df = pd.read_csv(CLEANED_PATH, encoding="utf-8")
        batch_id = batch_id_for_file(RAW_PATH)
        connection = psycopg.connect(
            "postgresql://pregnancy:pregnancy@postgres:5432/pregnancy"
        )
        try:
            with connection.cursor() as cursor:
                cursor.execute(SCHEMA_PATH.read_text(encoding="utf-8"))
            connection.commit()
            loaded = load_records(connection, cleaned_df, batch_id)
        finally:
            connection.close()
        return {"loaded_records": loaded, "batch_id": str(batch_id)}

    extract_result = extract()
    validation_report = validate()
    transform_report = transform()
    load_result = load()

    extract_result >> validation_report
    extract_result >> transform_report
    validation_report >> transform_report
    transform_report >> load_result
