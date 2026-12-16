from uuid import UUID

import pandas as pd

from src.load import batch_id_for_file, build_load_rows, UPSERT_SQL


def test_batch_id_is_stable_for_same_source_contents(tmp_path):
    source = tmp_path / "source.xls"
    source.write_bytes(b"dataset version one")

    original_id = batch_id_for_file(source)
    assert batch_id_for_file(source) == original_id

    source.write_bytes(b"dataset version two")
    assert batch_id_for_file(source) != original_id


def test_build_load_rows_returns_database_order():
    cleaned = pd.DataFrame(
        [
            [2, 1, "प्रश्न", "इंटेन्ट", "उत्तर"],
        ],
        columns=[
            "source_row_number",
            "SN",
            "Question",
            "Intent",
            "Answer",
        ],
    )
    batch_id = UUID("12345678-1234-5678-1234-567812345678")

    rows = build_load_rows(cleaned, batch_id)

    assert rows == [
        (
            batch_id,
            2,
            1,
            "प्रश्न",
            "इंटेन्ट",
            "उत्तर",
        )
    ]
    assert "ON CONFLICT (batch_id, source_row_number)" in UPSERT_SQL
