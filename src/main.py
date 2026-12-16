
try:
    from .extract import extract_excel
    from .validate import validate_dataset
    from .diagnostics import investigate_duplicates
    from .transform import transform_dataset
except ImportError:
    from extract import extract_excel
    from validate import validate_dataset
    from diagnostics import investigate_duplicates
    from transform import transform_dataset
from pathlib import Path


def main() -> None:

    dataset_path = "data/raw/finalQA.xls"

    # Stage 1: Extract
    df = extract_excel(dataset_path)

    # Stage 2: Validate
    report = validate_dataset(df)

    # Stage 3: Investigate source quality
    investigate_duplicates(df)

    # Stage 4: Clean and normalize text
    cleaned_df, transform_report = transform_dataset(df)

    # Stage 5: Persist the cleaned snapshot
    processed_path = Path("data/processed/finalQA_cleaned.csv")
    processed_path.parent.mkdir(parents=True, exist_ok=True)
    cleaned_df.to_csv(processed_path, index=False, encoding="utf-8")

    print("\nFINAL VALIDATION REPORT:")
    print(report)
    print("\nTRANSFORMATION REPORT:")
    print(transform_report)
    print(f"\nCleaned records: {len(cleaned_df)}")
    print(f"Cleaned data written to: {processed_path}")


if __name__ == "__main__":
    main()
