from pathlib import Path
import pandas as pd


def extract_excel(file_path: str) -> pd.DataFrame:

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}")

    engine = "xlrd" if path.suffix.lower() == ".xls" else "calamine"
    df = pd.read_excel(path, engine=engine)

    print(f"Records extracted: {len(df)}")
    print(f"Columns: {list(df.columns)}")

    return df


if __name__ == "__main__":

    dataset_path = "data/raw/finalQA.xls"

    data = extract_excel(dataset_path)

    print(data.head())
    print(data.info())