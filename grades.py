"""Compute CS 115 grades as of the export time.

Runs the SQL steps in sql/ in order (one file per syllabus rule) against
data/gradebook.duckdb, read-only, and writes:

    grades.csv                     one row per active student
    outputs/item_ledger.csv        one row per student x item, every step shown
    outputs/category_scores.csv    one row per student x category

Run:  python grades.py
      python grades.py --grades outputs/grades_alt.csv   (write grades elsewhere,
                                                          e.g. to compare a rule change)
All settings live in config.py.
"""

import argparse
from pathlib import Path

import duckdb

import config

SQL_DIR = config.ROOT / "sql"


def connect() -> duckdb.DuckDBPyConnection:
    """Open the data read-only and load every setting from config.py."""
    assert abs(sum(config.WEIGHTS.values()) - 1.0) < 1e-9, "weights must add to 100%"

    con = duckdb.connect(str(config.DB_PATH), read_only=True)
    variables = {
        "export_time": f"TIMESTAMP '{config.EXPORT_TIME}'",
        "course_id": f"'{config.COURSE_ID}'",
        "late_penalty_per_day": repr(config.LATE_PENALTY_PER_DAY),
        "late_penalty_cap": repr(config.LATE_PENALTY_CAP),
        "floor_at_zero": str(config.FLOOR_SCORE_AT_ZERO).lower(),
        "drop_lowest_quiz": str(config.DROP_LOWEST_QUIZ).lower(),
        "min_quizzes_for_drop": str(config.MIN_QUIZZES_FOR_DROP),
        "quizzes_to_drop": str(config.QUIZZES_TO_DROP),
        "exclude_test_accounts": str(config.EXCLUDE_TEST_ACCOUNTS).lower(),
        "use_latest_response_only": str(config.USE_LATEST_RESPONSE_ONLY).lower(),
        "ungraded_as_zero": str(config.TREAT_UNGRADED_AS_ZERO).lower(),
    }
    for name, value in variables.items():
        con.execute(f"SET VARIABLE {name} = {value}")

    # Small settings tables (temp: the data file itself is never written).
    make_table(con, "cfg_weights", "category VARCHAR, weight DOUBLE",
               list(config.WEIGHTS.items()))
    make_table(con, "cfg_test_accounts", "student_id VARCHAR",
               [(s,) for s in config.TEST_ACCOUNT_IDS])
    make_table(con, "cfg_key_overrides", "question_id VARCHAR, answer_key VARCHAR",
               list(config.ANSWER_KEY_OVERRIDES.items()))
    return con


def make_table(con, name: str, columns: str, rows: list) -> None:
    """Create a TEMP table from config values (may be empty)."""
    con.execute(f"CREATE TEMP TABLE {name} ({columns})")
    if rows:
        marks = ", ".join("?" * len(rows[0]))
        con.executemany(f"INSERT INTO {name} VALUES ({marks})", rows)


def build(con: duckdb.DuckDBPyConnection) -> None:
    """Run sql/00_*.sql, 01_*.sql, ... in order. Each one creates TEMP views."""
    for path in sorted(SQL_DIR.glob("[0-9][0-9]_*.sql")):
        try:
            con.execute(path.read_text(encoding="utf-8"))
        except duckdb.Error as e:
            raise SystemExit(f"{path.name} failed: {e}")


GRADES_SELECT = """
SELECT
    student_id,
    section,
    round(grade * 100, 2)            AS grade,
    round(quiz_score * 100, 2)       AS quiz_pct,
    quizzes_counted,
    quiz_dropped,
    round(assignment_score * 100, 2) AS assignment_pct,
    assignments_counted,
    round(midterm_score * 100, 2)    AS midterm_pct,
    round(weight_used * 100)::INT    AS weight_used_pct,
    items_missing,
    items_ungraded,
    items_late,
    round(late_penalty_points, 2)    AS late_penalty_points
FROM grades
ORDER BY student_id
"""

LEDGER_SELECT = """
SELECT
    student_id, assessment_id, category, points_possible, status,
    raw_score, regrades,
    strftime(submitted_at, '%Y-%m-%d %H:%M:%S') AS submitted_at,
    strftime(due_at, '%Y-%m-%d %H:%M:%S')       AS due_at,
    days_late,
    round(penalty, 2)             AS penalty,
    round(score_after_penalty, 2) AS score_after_penalty,
    counts, dropped,
    round(final_points, 2)        AS final_points,
    note
FROM ledger
ORDER BY student_id, due_at, assessment_id
"""

CATEGORY_SELECT = """
SELECT
    student_id, category, round(weight * 100)::INT AS weight_pct,
    items_counted,
    round(points_earned, 2) AS points_earned,
    points_possible,
    round(score * 100, 2)   AS score_pct
FROM category_scores
ORDER BY student_id, category
"""


def export(con: duckdb.DuckDBPyConnection, select: str, path: Path) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    target = str(path).replace("'", "''")
    con.execute(f"COPY ({select}) TO '{target}' (HEADER, DELIMITER ',')")
    return con.execute(f"SELECT count(*) FROM ({select})").fetchone()[0]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--grades", type=Path, default=config.GRADES_CSV,
                        help="where to write grades.csv (default: repo root)")
    args = parser.parse_args()

    con = connect()
    build(con)

    n_grades = export(con, GRADES_SELECT, args.grades)
    n_ledger = export(con, LEDGER_SELECT, config.OUTPUT_DIR / "item_ledger.csv")
    n_cat = export(con, CATEGORY_SELECT, config.OUTPUT_DIR / "category_scores.csv")

    print(f"grades:          {n_grades:>4} students  -> {args.grades}")
    print(f"item ledger:     {n_ledger:>4} rows      -> {config.OUTPUT_DIR / 'item_ledger.csv'}")
    print(f"category scores: {n_cat:>4} rows      -> {config.OUTPUT_DIR / 'category_scores.csv'}")


if __name__ == "__main__":
    main()
