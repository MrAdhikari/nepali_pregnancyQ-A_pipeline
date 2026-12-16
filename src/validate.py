
import pandas as pd


EXPECTED_COLUMNS = ["SN", "Question", "Intent", "Answer"]


def validate_dataset(df: pd.DataFrame) -> dict:

    print("\n========== DATA VALIDATION ==========\n")

    # 1. Schema validation
    missing_columns = [
        col for col in EXPECTED_COLUMNS
        if col not in df.columns
    ]

    unexpected_columns = [
        col for col in df.columns
        if col not in EXPECTED_COLUMNS
    ]

    print("1. SCHEMA VALIDATION")
    print(f"Missing columns: {missing_columns}")
    print(f"Unexpected columns: {unexpected_columns}")

    if missing_columns:
        raise ValueError(
            f"Required columns missing: {missing_columns}"
        )

    # 2. Missing values
    print("\n2. MISSING VALUES")
    print(df[EXPECTED_COLUMNS].isnull().sum())

    # 3. Empty strings
    print("\n3. EMPTY STRINGS")
    for col in ["Question", "Intent", "Answer"]:
        empty_count = (
            df[col].astype("string").str.strip().eq("").sum()
        )
        print(f"{col}: {empty_count}")

    # 4. Duplicate records
    print("\n4. DUPLICATE RECORDS")

    print(
        "Exact duplicate rows:",
        df.duplicated().sum()
    )

    print(
        "Repeated questions:",
        df["Question"].duplicated().sum()
    )

    print(
        "Repeated serial numbers:",
        df["SN"].duplicated().sum()
    )

    # 5. Unique values
    print("\n5. UNIQUE VALUES")

    for col in EXPECTED_COLUMNS:
        print(f"{col}: {df[col].nunique()}")

    # 6. Whitespace inconsistencies
    print("\n6. WHITESPACE INCONSISTENCIES")

    for col in ["Question", "Intent", "Answer"]:
        whitespace_count = (
            df[col].astype("string")
            .ne(df[col].astype("string").str.strip())
            .sum()
        )

        print(f"{col}: {whitespace_count}")

    print("\n========== VALIDATION COMPLETE ==========\n")

    return {
        "total_records": len(df),
        "exact_duplicates": int(df.duplicated().sum()),
        "unique_questions": int(df["Question"].nunique()),
        "unique_intents": int(df["Intent"].nunique()),
        "unique_answers": int(df["Answer"].nunique()),
    }
