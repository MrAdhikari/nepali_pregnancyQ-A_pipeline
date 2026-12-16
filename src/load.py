from hashlib import sha256
from pathlib import Path
from uuid import NAMESPACE_URL, UUID, uuid5

import pandas as pd


UPSERT_SQL = """
    INSERT INTO pregnancy_qa_records (
        batch_id,
        source_row_number,
        source_sn,
        question,
        intent,
        answer
    )
    VALUES (%s, %s, %s, %s, %s, %s)
    ON CONFLICT (batch_id, source_row_number)
    DO UPDATE SET
        source_sn = EXCLUDED.source_sn,
        question = EXCLUDED.question,
        intent = EXCLUDED.intent,
        answer = EXCLUDED.answer
"""


def batch_id_for_file(file_path: Path) -> UUID:
    content_hash = sha256(file_path.read_bytes()).hexdigest()
    return uuid5(NAMESPACE_URL, f"{file_path.name}:{content_hash}")


def build_load_rows(
    cleaned_df: pd.DataFrame,
    batch_id: UUID,
) -> list[tuple[object, ...]]:
    required_columns = [
        "source_row_number",
        "SN",
        "Question",
        "Intent",
        "Answer",
    ]
    missing_columns = [
        column for column in required_columns
        if column not in cleaned_df.columns
    ]
    if missing_columns:
        raise ValueError(f"Cleaned dataset missing columns: {missing_columns}")

    return [
        (
            batch_id,
            int(row.source_row_number),
            int(row.SN),
            str(row.Question),
            str(row.Intent),
            str(row.Answer),
        )
        for row in cleaned_df.itertuples(index=False)
    ]


def load_records(
    connection: object,
    cleaned_df: pd.DataFrame,
    batch_id: UUID,
) -> int:
    rows = build_load_rows(cleaned_df, batch_id)
    if not rows:
        return 0

    with connection.cursor() as cursor:
        cursor.executemany(UPSERT_SQL, rows)
    connection.commit()
    return len(rows)
