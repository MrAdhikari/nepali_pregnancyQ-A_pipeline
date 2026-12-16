
import pandas as pd


def investigate_duplicates(df: pd.DataFrame) -> None:

    print("\n========== DUPLICATE INVESTIGATION ==========\n")

    # A. Investigate repeated serial numbers
    duplicate_sn = df[
        df.duplicated(subset=["SN"], keep=False)
    ].sort_values("SN")

    print("1. REPEATED SERIAL NUMBERS")
    print(f"Records involved: {len(duplicate_sn)}")
    print(f"Unique duplicated SN groups: {duplicate_sn['SN'].nunique()}")

    if not duplicate_sn.empty:
        print("\nSample duplicate SN records:")
        print(duplicate_sn.head(15).to_string(index=False))

    # B. Investigate repeated questions
    question_groups = (
        df.groupby("Question")
        .agg(
            record_count=("SN", "size"),
            unique_intents=("Intent", "nunique"),
            unique_answers=("Answer", "nunique"),
        )
        .reset_index()
    )

    repeated_questions = question_groups[
        question_groups["record_count"] > 1
    ]

    conflicting_questions = repeated_questions[
        (repeated_questions["unique_intents"] > 1)
        | (repeated_questions["unique_answers"] > 1)
    ]

    print("\n2. REPEATED QUESTIONS")
    print(f"Repeated question groups: {len(repeated_questions)}")
    print(f"Repeated question records: "
          f"{repeated_questions['record_count'].sum()}")
    print(f"Questions with different intents or answers: "
          f"{len(conflicting_questions)}")

    print("\nSample conflicting questions:")
    print(
        conflicting_questions.head(10).to_string(index=False)
    )

    # C. Show actual records for conflicting questions
    if not conflicting_questions.empty:

        sample_questions = conflicting_questions["Question"].head(5)

        print("\n3. EXAMPLE QUESTION-ANSWER CONFLICTS")

        for question in sample_questions:
            print(f"\nQuestion: {question}")

            matching_rows = df[df["Question"] == question]

            print(
                matching_rows[
                    ["SN", "Intent", "Answer"]
                ].to_string(index=False)
            )

    # D. Investigate whitespace
    print("\n4. WHITESPACE INVESTIGATION")

    for column in ["Question", "Intent", "Answer"]:

        mask = (
            df[column].astype("string")
            != df[column].astype("string").str.strip()
        )

        affected = df.loc[mask, column]

        print(f"\nColumn: {column}")
        print(f"Affected records: {len(affected)}")

        for value in affected.head(5):
            print(f"Original value: {value!r}")

    # E. Investigate serial number sequence
    print("\n5. SERIAL NUMBER SEQUENCE")

    min_sn = df["SN"].min()
    max_sn = df["SN"].max()

    expected_count = max_sn - min_sn + 1
    unique_count = df["SN"].nunique()

    print(f"Minimum SN: {min_sn}")
    print(f"Maximum SN: {max_sn}")
    print(f"Expected sequence size: {expected_count}")
    print(f"Unique serial numbers: {unique_count}")
    print(f"Missing serial numbers in range: "
          f"{expected_count - unique_count}")

    print("\n========== INVESTIGATION COMPLETE ==========\n")
