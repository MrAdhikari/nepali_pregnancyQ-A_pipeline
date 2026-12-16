CREATE TABLE IF NOT EXISTS pregnancy_qa_records (
    record_id BIGSERIAL PRIMARY KEY,
    batch_id UUID NOT NULL,
    source_row_number INTEGER NOT NULL,
    source_sn INTEGER NOT NULL,
    question TEXT NOT NULL,
    intent TEXT NOT NULL,
    answer TEXT NOT NULL,
    question_en TEXT,
    intent_en TEXT,
    answer_en TEXT,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (batch_id, source_row_number)
);

ALTER TABLE pregnancy_qa_records
    ADD COLUMN IF NOT EXISTS question_en TEXT;

ALTER TABLE pregnancy_qa_records
    ADD COLUMN IF NOT EXISTS intent_en TEXT;

ALTER TABLE pregnancy_qa_records
    ADD COLUMN IF NOT EXISTS answer_en TEXT;

CREATE INDEX IF NOT EXISTS idx_pregnancy_qa_question
    ON pregnancy_qa_records (question);

CREATE INDEX IF NOT EXISTS idx_pregnancy_qa_intent
    ON pregnancy_qa_records (intent);

CREATE INDEX IF NOT EXISTS idx_pregnancy_qa_source_sn
    ON pregnancy_qa_records (source_sn);

CREATE INDEX IF NOT EXISTS idx_pregnancy_qa_question_en
    ON pregnancy_qa_records (question_en);

CREATE INDEX IF NOT EXISTS idx_pregnancy_qa_intent_en
    ON pregnancy_qa_records (intent_en);
