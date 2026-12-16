import logging
import re
from collections.abc import Sequence
from typing import Protocol

import pandas as pd


LOGGER = logging.getLogger(__name__)
MODEL_ID = "facebook/nllb-200-distilled-600M"
MODEL_REVISION = "f8d333a098d19b4fd9a8b18f94170487ad3f821d"
SOURCE_LANGUAGE = "npi_Deva"
TARGET_LANGUAGE = "eng_Latn"
MAX_INPUT_TOKENS = 400
INFERENCE_BATCH_SIZE = 8
DATABASE_BATCH_SIZE = 16

SOURCE_COLUMNS = ["Question", "Intent", "Answer"]
TARGET_COLUMNS = {
    "Question": "question_en",
    "Intent": "intent_en",
    "Answer": "answer_en",
}


class BatchTranslator(Protocol):
    def translate_batch(self, texts: Sequence[str]) -> list[str]: ...


def translate_dataframe(
    df: pd.DataFrame,
    translator: BatchTranslator,
    batch_size: int = INFERENCE_BATCH_SIZE,
) -> tuple[pd.DataFrame, dict[str, int]]:
    required_columns = ["record_id", *SOURCE_COLUMNS]
    missing_columns = [column for column in required_columns if column not in df]
    if missing_columns:
        raise ValueError(f"Dataset missing columns: {missing_columns}")
    if batch_size < 1:
        raise ValueError("batch_size must be greater than zero")

    translated = df.copy()
    unique_texts = list(
        dict.fromkeys(
            str(value)
            for value in df[SOURCE_COLUMNS].to_numpy().ravel()
        )
    )
    translation_by_text: dict[str, str] = {}

    for offset in range(0, len(unique_texts), batch_size):
        batch = unique_texts[offset:offset + batch_size]
        results = translator.translate_batch(batch)
        if len(results) != len(batch):
            raise ValueError(
                "Translator returned a different number of outputs "
                "than inputs"
            )
        for source, result in zip(batch, results):
            if not isinstance(result, str) or not result.strip():
                raise ValueError("Translator returned an empty translation")
            translation_by_text[source] = result.strip()

    for source_column, target_column in TARGET_COLUMNS.items():
        translated[target_column] = (
            translated[source_column].map(translation_by_text)
        )

    return translated, {
        "records_translated": int(len(translated)),
        "unique_texts_translated": len(translation_by_text),
    }


class NllbTranslator:
    def __init__(self) -> None:
        try:
            import importlib

            torch = importlib.import_module("torch")
            transformers = importlib.import_module("transformers")
            AutoModelForSeq2SeqLM = getattr(
                transformers,
                "AutoModelForSeq2SeqLM",
            )
            AutoTokenizer = getattr(transformers, "AutoTokenizer")
        except (AttributeError, ImportError, ModuleNotFoundError) as error:
            raise RuntimeError(
                "Translation dependencies are missing. Rebuild the Airflow "
                "image with the translation extra installed."
            ) from error

        torch.set_num_threads(2)
        self._torch = torch
        self._tokenizer = AutoTokenizer.from_pretrained(
            MODEL_ID,
            revision=MODEL_REVISION,
            src_lang=SOURCE_LANGUAGE,
        )
        self._model = AutoModelForSeq2SeqLM.from_pretrained(
            MODEL_ID,
            revision=MODEL_REVISION,
        ).to("cpu")
        self._model.eval()
        self._target_language_id = self._tokenizer.convert_tokens_to_ids(
            TARGET_LANGUAGE
        )
        self._cache: dict[str, str] = {}

    def translate_batch(self, texts: Sequence[str]) -> list[str]:
        missing_texts = list(dict.fromkeys(
            text for text in texts if text not in self._cache
        ))
        chunk_owners: list[int] = []
        chunks: list[str] = []

        for index, text in enumerate(missing_texts):
            text_chunks = self._split_text(text)
            chunks.extend(text_chunks)
            chunk_owners.extend([index] * len(text_chunks))

        translated_chunks: list[list[str]] = [
            [] for _ in missing_texts
        ]
        for offset in range(0, len(chunks), INFERENCE_BATCH_SIZE):
            batch_chunks = chunks[offset:offset + INFERENCE_BATCH_SIZE]
            batch_owners = chunk_owners[
                offset:offset + INFERENCE_BATCH_SIZE
            ]
            encoded = self._tokenizer(
                batch_chunks,
                return_tensors="pt",
                padding=True,
                truncation=False,
            )
            with self._torch.inference_mode():
                generated = self._model.generate(
                    **encoded,
                    forced_bos_token_id=self._target_language_id,
                    max_new_tokens=512,
                    num_beams=1,
                )
            outputs = self._tokenizer.batch_decode(
                generated,
                skip_special_tokens=True,
            )
            for owner, output in zip(batch_owners, outputs):
                if not output.strip():
                    raise ValueError("NLLB generated an empty translation")
                translated_chunks[owner].append(output.strip())

        self._cache.update(
            {
                text: " ".join(text_chunks)
                for text, text_chunks in zip(
                    missing_texts,
                    translated_chunks,
                )
            }
        )
        return [self._cache[text] for text in texts]

    def _split_text(self, text: str) -> list[str]:
        sentences = [
            sentence
            for sentence in re.split(r"(?<=[।.!?])\s+|\n+", text.strip())
            if sentence
        ]
        chunks: list[str] = []
        current_sentences: list[str] = []
        current_token_count = 0

        def flush() -> None:
            nonlocal current_token_count
            if current_sentences:
                chunks.append(" ".join(current_sentences))
                current_sentences.clear()
                current_token_count = 0

        for sentence in sentences:
            token_ids = self._tokenizer.encode(
                sentence,
                add_special_tokens=False,
            )
            if len(token_ids) > MAX_INPUT_TOKENS:
                flush()
                for start in range(0, len(token_ids), MAX_INPUT_TOKENS):
                    token_chunk = token_ids[start:start + MAX_INPUT_TOKENS]
                    chunks.append(
                        self._tokenizer.decode(
                            token_chunk,
                            skip_special_tokens=True,
                        )
                    )
                continue

            separator_tokens = 1 if current_sentences else 0
            if (
                current_sentences
                and current_token_count + separator_tokens + len(token_ids)
                > MAX_INPUT_TOKENS
            ):
                flush()
            current_sentences.append(sentence)
            current_token_count += (
                (1 if current_token_count else 0) + len(token_ids)
            )

        flush()
        return chunks or [""]


def translate_pending_records(
    connection: object,
    translator: BatchTranslator | None = None,
    database_batch_size: int = DATABASE_BATCH_SIZE,
) -> dict[str, int]:
    if database_batch_size < 1:
        raise ValueError("database_batch_size must be greater than zero")

    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT record_id, question, intent, answer
            FROM pregnancy_qa_records
            WHERE question_en IS NULL
               OR intent_en IS NULL
               OR answer_en IS NULL
            ORDER BY record_id
            """
        )
        pending_records = cursor.fetchall()

    if not pending_records:
        return {
            "records_translated": 0,
            "unique_texts_translated": 0,
        }

    if translator is None:
        translator = NllbTranslator()

    pending_unique_text_count = len(
        {
            str(value)
            for record in pending_records
            for value in record[1:]
        }
    )
    translated_record_count = 0
    for offset in range(0, len(pending_records), database_batch_size):
        records = pending_records[offset:offset + database_batch_size]
        frame = pd.DataFrame(
            records,
            columns=["record_id", *SOURCE_COLUMNS],
        )
        translated_frame, report = translate_dataframe(frame, translator)
        updates = [
            (
                row.question_en,
                row.intent_en,
                row.answer_en,
                int(row.record_id),
            )
            for row in translated_frame.itertuples(index=False)
        ]

        with connection.cursor() as cursor:
            cursor.executemany(
                """
                UPDATE pregnancy_qa_records
                SET question_en = %s,
                    intent_en = %s,
                    answer_en = %s
                WHERE record_id = %s
                """,
                updates,
            )
        connection.commit()

        translated_record_count += report["records_translated"]
        LOGGER.info(
            "Translated %d of %d pending records",
            translated_record_count,
            len(pending_records),
        )

    return {
        "records_translated": translated_record_count,
        "unique_texts_translated": pending_unique_text_count,
    }
