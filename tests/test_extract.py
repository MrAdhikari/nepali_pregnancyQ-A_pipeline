import pandas as pd
import pytest

from src.extract import extract_excel


@pytest.mark.parametrize(
    ("filename", "expected_engine"),
    [
        ("dataset.xls", "xlrd"),
        ("dataset.xlsx", "calamine"),
    ],
)
def test_extract_selects_engine_for_file_type(
    tmp_path,
    monkeypatch,
    filename,
    expected_engine,
):
    source = tmp_path / filename
    source.touch()
    observed = {}

    def fake_read_excel(path, *, engine):
        observed["engine"] = engine
        return pd.DataFrame({"Question": ["प्रश्न"]})

    monkeypatch.setattr("src.extract.pd.read_excel", fake_read_excel)

    extract_excel(str(source))

    assert observed["engine"] == expected_engine
