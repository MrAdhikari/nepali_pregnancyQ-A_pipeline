import os
from pathlib import Path

import psycopg
import streamlit as st

from src.search import contains_pattern


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://pregnancy:pregnancy@localhost:5432/pregnancy",
)
SEARCH_FIELDS = (
    "question",
    "question_en",
    "answer",
    "answer_en",
    "intent",
    "intent_en",
)
RESULT_PAGE_SIZE = 10


def load_topics() -> tuple[bool, list[tuple[str, str | None]]]:
    with psycopg.connect(DATABASE_URL) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                "SELECT to_regclass('public.pregnancy_qa_records')"
            )
            table_exists = cursor.fetchone()[0] is not None
            if not table_exists:
                return False, []

            cursor.execute(
                """
                SELECT DISTINCT intent, intent_en
                FROM pregnancy_qa_records
                WHERE batch_id = (
                    SELECT batch_id
                    FROM pregnancy_qa_records
                    GROUP BY batch_id
                    ORDER BY MAX(loaded_at) DESC, batch_id DESC
                    LIMIT 1
                )
                  AND intent_en IS NOT NULL
                  AND BTRIM(intent_en) <> ''
                ORDER BY intent_en NULLS LAST, intent
                """
            )
            return True, cursor.fetchall()


def search_records(
    terms: list[str],
    topic: tuple[str, str | None] | None,
    limit: int,
) -> tuple[int, list[tuple[object, ...]]]:
    predicates = [
        """
        batch_id = (
            SELECT batch_id
            FROM pregnancy_qa_records
            GROUP BY batch_id
            ORDER BY MAX(loaded_at) DESC, batch_id DESC
            LIMIT 1
        )
        """
    ]
    parameters: list[object] = []

    for term in terms:
        predicates.append(
            "(" + " OR ".join(f"{field} ILIKE %s ESCAPE '!'" for field in SEARCH_FIELDS) + ")"
        )
        parameters.extend([contains_pattern(term)] * len(SEARCH_FIELDS))

    if topic is not None:
        predicates.append("(intent = %s OR intent_en = %s)")
        parameters.extend(topic)

    where_clause = " AND ".join(predicates)
    with psycopg.connect(DATABASE_URL) as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                f"SELECT COUNT(*) FROM pregnancy_qa_records WHERE {where_clause}",
                parameters,
            )
            total = int(cursor.fetchone()[0])

            cursor.execute(
                f"""
                SELECT question, question_en, intent, intent_en, answer, answer_en
                FROM pregnancy_qa_records
                WHERE {where_clause}
                ORDER BY source_row_number
                LIMIT %s
                """,
                [*parameters, limit],
            )
            return total, cursor.fetchall()


def format_topic(topic: tuple[str, str | None] | None) -> str:
    if topic is None:
        return "All topics"
    _, english = topic
    return english or "English topic translation pending"


@st.cache_data(ttl=60)
def cached_topics() -> tuple[bool, list[tuple[str, str | None]]]:
    return load_topics()


st.set_page_config(
    page_title="Pregnancy Q&A Search",
    layout="centered",
)

logo_column, title_column = st.columns([1, 5], vertical_alignment="center")
with logo_column:
    st.image(
        str(Path(__file__).parent / "assets/mother-baby.svg"),
        width=84,
    )
with title_column:
    st.title("Pregnancy Q&A Search")

st.write(
    "Find pregnancy-related questions and answers by searching keywords or "
    "choosing a topic."
)
st.info(
    "This content is for general information only. It is not a diagnosis or a "
    "substitute for care from a qualified health professional. Seek urgent "
    "care for emergency symptoms."
)

has_table, topics = cached_topics()
if not has_table:
    st.warning("No dataset is loaded yet. Run the ETL DAG in Airflow first.")
    st.stop()

topic_options: list[tuple[str, str | None] | None] = [None, *topics]
with st.form("content-search"):
    search_text = st.text_input("Search keywords")
    selected_topic = st.selectbox(
        "Topic",
        topic_options,
        format_func=format_topic,
        key="topic-filter",
        disabled=not topics,
    )
    if not topics:
        st.caption("English topic filters will appear after translations are available.")
    submitted = st.form_submit_button("Search")

if submitted:
    st.session_state["search_text"] = search_text
    st.session_state["selected_topic"] = selected_topic
    st.session_state["result_limit"] = RESULT_PAGE_SIZE

query = st.session_state.get("search_text", "")
selected_topic = st.session_state.get("selected_topic")
result_limit = st.session_state.get("result_limit", RESULT_PAGE_SIZE)
terms = query.split()

if not terms and selected_topic is None:
    st.info("Enter keywords or select a topic to browse matching records.")
    st.stop()

total, records = search_records(terms, selected_topic, result_limit)
if total == 0:
    st.info("No matching results. Try different words or another topic.")
else:
    st.caption(f"{total:,} matching records")
    for question, question_en, intent, intent_en, answer, answer_en in records:
        with st.container(border=True):
            st.markdown("**Question**")
            st.text(question_en or "English translation is not available yet.")

            st.markdown("**Topic**")
            st.text(intent_en or "English translation is not available yet.")

            st.markdown("**Answer**")
            st.text(answer_en or "English translation is not available yet.")

            if not (question_en and intent_en and answer_en):
                st.caption(
                    "English translation is pending. The original Nepali "
                    "content is available below."
                )

            with st.expander("View Nepali original"):
                st.markdown("**Question in Nepali**")
                st.text(question)
                st.markdown("**Topic in Nepali**")
                st.text(intent)
                st.markdown("**Answer in Nepali**")
                st.text(answer)

    if result_limit < total and st.button("Show more results"):
        st.session_state["result_limit"] = min(result_limit + RESULT_PAGE_SIZE, total)
        st.rerun()
