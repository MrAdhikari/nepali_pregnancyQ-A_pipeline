import pandas as pd
import pytest

from src.translate import NllbTranslator, translate_dataframe


class PrefixTranslator:
    def __init__(self):
        self.translated_batches = []

    def translate_batch(self, texts):
        self.translated_batches.append(list(texts))
        return [f"EN: {text}" for text in texts]


def test_translate_dataframe_preserves_source_and_deduplicates_texts():
    df = pd.DataFrame(
        [
            [10, "प्रश्न", "जाँच", "उत्तर"],
            [11, "प्रश्न", "जाँच", "अर्को उत्तर"],
        ],
        columns=["record_id", "Question", "Intent", "Answer"],
    )
    translator = PrefixTranslator()

    translated, report = translate_dataframe(df, translator, batch_size=3)

    assert translated["Question"].tolist() == ["प्रश्न", "प्रश्न"]
    assert translated["question_en"].tolist() == [
        "EN: प्रश्न",
        "EN: प्रश्न",
    ]
    assert translated["intent_en"].tolist() == ["EN: जाँच", "EN: जाँच"]
    assert translated["answer_en"].tolist() == [
        "EN: उत्तर",
        "EN: अर्को उत्तर",
    ]
    assert report == {
        "records_translated": 2,
        "unique_texts_translated": 4,
    }
    assert translator.translated_batches == [
        ["प्रश्न", "जाँच", "उत्तर"],
        ["अर्को उत्तर"],
    ]


def test_translate_dataframe_rejects_mismatched_outputs():
    class BrokenTranslator:
        def translate_batch(self, texts):
            return []

    df = pd.DataFrame(
        [[1, "प्रश्न", "जाँच", "उत्तर"]],
        columns=["record_id", "Question", "Intent", "Answer"],
    )

    with pytest.raises(ValueError, match="different number of outputs"):
        translate_dataframe(df, BrokenTranslator())


def test_long_text_splits_without_dropping_source_tokens():
    class WhitespaceTokenizer:
        def encode(self, text, *, add_special_tokens):
            return text.split()

        def decode(self, tokens, *, skip_special_tokens):
            return " ".join(tokens)

    translator = object.__new__(NllbTranslator)
    translator._tokenizer = WhitespaceTokenizer()
    text = " ".join(f"word{index}" for index in range(801))

    chunks = translator._split_text(text)

    assert len(chunks) == 3
    assert " ".join(chunks).split() == text.split()
