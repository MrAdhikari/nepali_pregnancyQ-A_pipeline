import pandas as pd
import pytest

from src.transform import normalize_text, transform_dataset


def test_normalize_text_uses_nfc_and_collapses_whitespace():
    assert normalize_text("  गर्भावस्था   स्वास्थ्य  ") == "गर्भावस्था स्वास्थ्य"


def test_transform_preserves_repeated_questions_and_rejects_blank_records():
    df = pd.DataFrame(
        [
            [1, " पहिलो   प्रश्न ", " intención ", " उत्तर "],
            [2, "पहिलो प्रश्न", "इंटेन्ट", "अलि फरक उत्तर"],
            [3, "दोस्रो प्रश्न", "इंटेन्ट", "उत्तर"],
            [4, "", "इंटेन्ट", "उत्तर"],
        ],
        columns=["SN", "Question", "Intent", "Answer"],
    )

    cleaned, report = transform_dataset(df)

    assert len(cleaned) == 3
    assert cleaned["Question"].tolist() == [
        "पहिलो प्रश्न",
        "पहिलो प्रश्न",
        "दोस्रो प्रश्न",
    ]
    assert report["rejected_records"] == 1
    assert report["repeated_question_groups"] == 1
    assert report["conflicting_repeated_question_groups"] == 1


def test_transform_requires_expected_columns():
    with pytest.raises(ValueError, match="Required columns missing"):
        transform_dataset(pd.DataFrame({"SN": [1], "Question": ["प्रश्न"]}))
