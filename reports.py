"""Evidence tables for the student and professor pages.

Builds on the grade pipeline (same roster, same trusted response rows: no
test accounts, no dropped students, regrades applied) and writes:

    outputs/topic_summary.csv      class: share of points earned per topic
    outputs/question_stats.csv     class: every question, how it went
    outputs/student_topics.csv     per student x topic: earned, level, misses
    outputs/needs_help.csv         who needs help, and why
    outputs/section_summary.csv    section averages (small groups withheld)
    outputs/grade_distribution.csv how many students in each 10-point band (no names)

Topic evidence uses raw question scores (no late penalty, dropped quizzes
included): it measures what a student knows, not what counts for the grade.
Questions not graded yet, and questions under review (config), are left out.
Definitions (thresholds) live in config.py.

Run: python reports.py   (after python grades.py, or on its own)
"""

import duckdb

import config
import grades


def setup(con: duckdb.DuckDBPyConnection) -> None:
    grades.make_table(con, "cfg_under_review", "question_id VARCHAR",
                      [(q,) for q in config.QUESTIONS_UNDER_REVIEW])
    for name, value in {
        "topic_not_yet": config.TOPIC_NOT_YET,
        "topic_solid": config.TOPIC_SOLID,
        "class_struggling": config.CLASS_STRUGGLING,
        "help_priority": config.NEEDS_HELP_PRIORITY,
        "help_check_in": config.NEEDS_HELP_CHECK_IN,
        "min_group": config.MIN_GROUP_SIZE,
        "topic_min_questions": config.TOPIC_MIN_QUESTIONS,
    }.items():
        con.execute(f"SET VARIABLE {name} = {value!r}")

    # One row per (real active student, graded question), with the topic.
    con.execute("""
        CREATE OR REPLACE TEMP VIEW answer_evidence AS
        SELECT ru.student_id, q.question_id, q.assessment_id, q.number, q.topic, q.kind,
               q.points, q.answer_key, ru.answer, ru.score_used AS score,
               q.question_id IN (SELECT question_id FROM cfg_under_review) AS under_review
        FROM responses_used ru
        JOIN questions q USING (question_id)
        JOIN roster USING (student_id)
        WHERE ru.score_used IS NOT NULL
    """)


QUESTION_STATS = """
WITH picks AS (
    SELECT question_id, answer, count(*) AS n
    FROM answer_evidence WHERE kind = 'multiple_choice'
    GROUP BY question_id, answer
    QUALIFY row_number() OVER (PARTITION BY question_id ORDER BY n DESC, answer) = 1
)
SELECT a.question_id, a.assessment_id, a.topic, a.kind, a.points,
       count(*)                                 AS students_graded,
       round(100 * sum(a.score) / sum(a.points), 1) AS pct_points_earned,
       any_value(a.answer_key)                  AS answer_key,
       any_value(p.answer)                      AS most_common_answer,
       round(100 * any_value(p.n) / count(*), 1) AS pct_chose_most_common,
       bool_or(a.under_review)                  AS under_review
FROM answer_evidence a
LEFT JOIN picks p USING (question_id)
GROUP BY a.question_id, a.assessment_id, a.topic, a.kind, a.points
ORDER BY pct_points_earned, a.question_id
"""

TOPIC_SUMMARY = """
SELECT topic,
       count(DISTINCT question_id) FILTER (WHERE NOT under_review) AS questions,
       string_agg(DISTINCT assessment_id, ' ' ORDER BY assessment_id) AS appears_in,
       round(100 * sum(score) FILTER (WHERE NOT under_review)
                 / sum(points) FILTER (WHERE NOT under_review), 1) AS pct_points_earned,
       round(100 * sum(score) / sum(points), 1)                     AS pct_incl_under_review,
       sum(score) FILTER (WHERE NOT under_review)
           / sum(points) FILTER (WHERE NOT under_review) < getvariable('class_struggling') AS struggling
FROM answer_evidence
GROUP BY topic
ORDER BY pct_points_earned, topic
"""

STUDENT_TOPICS = """
SELECT student_id, topic,
       count(*)                AS questions,
       sum(score)              AS points_earned,
       sum(points)             AS points_possible,
       round(100 * sum(score) / sum(points), 1) AS pct,
       CASE WHEN count(*) < getvariable('topic_min_questions')           THEN 'too little evidence'
            WHEN sum(score) / sum(points) <  getvariable('topic_not_yet') THEN 'not yet'
            WHEN sum(score) / sum(points) >= getvariable('topic_solid')   THEN 'solid'
            ELSE 'shaky' END   AS level,
       string_agg(question_id || ' ' || score || '/' || points, ', ' ORDER BY assessment_id, number)
           FILTER (WHERE score < points) AS questions_missed
FROM answer_evidence
WHERE NOT under_review
GROUP BY student_id, topic
ORDER BY student_id, pct, topic
"""

NEEDS_HELP = """
SELECT student_id, section, round(grade * 100, 2) AS grade,
       CASE WHEN grade < getvariable('help_priority')
                 OR coalesce(items_missing, '') LIKE '%midterm%'   THEN 'priority'
            ELSE 'check in' END AS tier,
       concat_ws('; ',
           CASE WHEN grade < getvariable('help_priority')
                THEN 'grade below ' || round(getvariable('help_priority') * 100) END,
           CASE WHEN grade >= getvariable('help_priority') AND grade < getvariable('help_check_in')
                THEN 'grade below ' || round(getvariable('help_check_in') * 100) END,
           CASE WHEN coalesce(items_missing, '') LIKE '%midterm%' THEN 'missed the midterm' END,
           CASE WHEN regexp_matches(coalesce(items_missing, ''), 'hw[0-9]')
                THEN 'missing assignment: ' || array_to_string(
                        list_filter(string_split(items_missing, ' '), lambda x: x LIKE 'hw%'), ' ') END
       ) AS reasons,
       items_ungraded IS NOT NULL AS grade_provisional,
       items_ungraded,
       round(quiz_score * 100, 1)       AS quiz_pct,
       round(assignment_score * 100, 1) AS assignment_pct,
       round(midterm_score * 100, 1)    AS midterm_pct
FROM grades
WHERE grade < getvariable('help_check_in')
   OR regexp_matches(coalesce(items_missing, ''), 'hw[0-9]|midterm')
ORDER BY tier DESC, grade, student_id
"""

SECTION_SUMMARY = """
SELECT section, students,
       CASE WHEN students >= getvariable('min_group') THEN mean   END AS mean_grade,
       CASE WHEN students >= getvariable('min_group') THEN median END AS median_grade,
       students >= getvariable('min_group') AS reported,
       provisional_students
FROM (
    SELECT section, count(*) AS students,
           round(avg(grade) * 100, 2) AS mean, round(median(grade) * 100, 2) AS median,
           count(*) FILTER (WHERE items_ungraded IS NOT NULL) AS provisional_students
    FROM grades GROUP BY section
    UNION ALL
    SELECT 'all', count(*), round(avg(grade) * 100, 2), round(median(grade) * 100, 2),
           count(*) FILTER (WHERE items_ungraded IS NOT NULL)
    FROM grades
)
ORDER BY section = 'all', section
"""

GRADE_DISTRIBUTION = """
SELECT band, count(g.student_id) AS students
FROM (VALUES (1, '90-100', 0.9, 1.01), (2, '80-89', 0.8, 0.9), (3, '70-79', 0.7, 0.8),
             (4, '60-69', 0.6, 0.7), (5, 'below 60', 0.0, 0.6)) AS b(ord, band, lo, hi)
LEFT JOIN grades g ON g.grade >= b.lo AND g.grade < b.hi
GROUP BY b.ord, band
ORDER BY b.ord
"""

OUTPUTS = {
    "question_stats.csv": QUESTION_STATS,
    "topic_summary.csv": TOPIC_SUMMARY,
    "student_topics.csv": STUDENT_TOPICS,
    "needs_help.csv": NEEDS_HELP,
    "section_summary.csv": SECTION_SUMMARY,
    "grade_distribution.csv": GRADE_DISTRIBUTION,
}


def main() -> None:
    con = grades.connect()
    grades.build(con)
    setup(con)
    for name, select in OUTPUTS.items():
        n = grades.export(con, select, config.OUTPUT_DIR / name)
        print(f"{name:<22} {n:>4} rows -> {config.OUTPUT_DIR / name}")


if __name__ == "__main__":
    main()
