import unicodedata

import pandas as pd


TEXT_COLUMNS = ["Question", "Intent", "Answer"]


def normalize_text(value: object) -> str:
    if pd.isna(value):
        return ""

    normalized = unicodedata.normalize("NFC", str(value))
    return " ".join(normalized.split())


def transform_dataset(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, int | float | bool]]:
    required_columns = ["SN", *TEXT_COLUMNS]
    missing_columns = [column for column in required_columns if column not in df.columns]
    if missing_columns:
        raise ValueError(f"Required columns missing: {missing_columns}")

    cleaned = df.copy()
    padded_counts: dict[str, int] = {}

    for column in TEXT_COLUMNS:
        original = cleaned[column].astype("string")
        padded_counts[column] = int(
            original.ne(original.str.strip()).sum()
        )
        cleaned[column] = original.map(normalize_text)

    cleaned["SN"] = pd.to_numeric(cleaned["SN"], errors="coerce")

    valid_mask = (
        cleaned["SN"].notna()
        & cleaned[TEXT_COLUMNS].apply(
            lambda column: column.astype("string").str.len().gt(0)
        ).all(axis=1)
    )
    rejected_records = int((~valid_mask).sum())
    cleaned = cleaned.loc[valid_mask].copy()
    cleaned["SN"] = cleaned["SN"].astype("int64")
    cleaned["source_row_number"] = cleaned.index.to_series().map(
        lambda index: int(index) + 1
    )
    exact_duplicate_rows = int(
        cleaned.duplicated(
            subset=["SN", "Question", "Intent", "Answer"]
        ).sum()
    )
    duplicate_question_answer_rows = int(
        cleaned.duplicated(subset=["Question", "Answer"]).sum()
    )
    duplicate_question_intent_answer_rows = int(
        cleaned.duplicated(
            subset=["Question", "Intent", "Answer"]
        ).sum()
    )
    cleaned = cleaned[
        [
            "source_row_number",
            "SN",
            "Question",
            "Intent",
            "Answer",
        ]
    ]

    repeated_questions = cleaned.loc[
        cleaned.duplicated(subset=["Question"], keep=False),
        "Question",
    ].nunique()
    conflicting_questions = 0

    repeated_groups = cleaned.groupby("Question").agg(
        record_count=("SN", "size"),
        unique_intents=("Intent", "nunique"),
        unique_answers=("Answer", "nunique"),
    )
    conflicting_questions = int(
        (
            (repeated_groups["record_count"] > 1)
            & (
                (repeated_groups["unique_intents"] > 1)
                | (repeated_groups["unique_answers"] > 1)
            )
        ).sum()
    )

    report: dict[str, int | float | bool] = {
        "input_records": int(len(df)),
        "rejected_records": rejected_records,
        "output_records": int(len(cleaned)),
        "exact_duplicate_rows": exact_duplicate_rows,
        "duplicate_question_answer_rows": duplicate_question_answer_rows,
        "duplicate_question_intent_answer_rows":
            duplicate_question_intent_answer_rows,
        "repeated_question_groups": int(repeated_questions),
        "conflicting_repeated_question_groups": conflicting_questions,
        "duplicate_sn_rows": int(cleaned["SN"].duplicated().sum()),
        **{f"padded_{column.lower()}_records": count
           for column, count in padded_counts.items()},
    }
    return cleaned, report
