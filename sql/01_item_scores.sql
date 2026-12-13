-- 01_item_scores: rule 1, "score each item".
-- One row per item a student actually submitted (quiz/midterm sitting or
-- assignment submission). Items with no work are handled in 03_status.

-- Quizzes and the midterm: item score = sum of its question scores.
-- If any question is still ungraded the item is not graded (rule 4 applies
-- in 03_status), so raw_score is left empty rather than a partial sum.
-- (Measuring switch TREAT_UNGRADED_AS_ZERO: blanks count as 0 instead, i.e.
-- what a naive SUM does. Only used to measure the cost of getting rule 4 wrong.)
CREATE OR REPLACE TEMP VIEW question_item_scores AS
SELECT
    ru.student_id,
    q.assessment_id,
    max(ru.submitted_at)                                        AS submitted_at,
    count(DISTINCT ru.question_id)                              AS questions_answered,
    count(*) FILTER (WHERE ru.score_used IS NULL)               AS questions_ungraded,
    CASE WHEN count(*) FILTER (WHERE ru.score_used IS NULL) = 0
              OR getvariable('ungraded_as_zero')
         THEN coalesce(sum(ru.score_used), 0) END              AS raw_score,
    string_agg(ru.question_id, ' ' ORDER BY q.number)
        FILTER (WHERE ru.score_used IS NULL)                    AS ungraded_questions,
    string_agg(DISTINCT ru.question_id, ' ')
        FILTER (WHERE ru.key_overridden)                        AS rekeyed_questions,
    count(*) FILTER (WHERE ru.rows_for_question > 1)            AS questions_with_extra_rows
FROM responses_used ru
JOIN questions q USING (question_id)
GROUP BY ru.student_id, q.assessment_id;

-- Assignments: graded as a whole. If a student ever submitted twice, the
-- latest submission counts (assumption; the audit found no duplicates).
CREATE OR REPLACE TEMP VIEW assignment_item_scores AS
SELECT
    student_id,
    assessment_id,
    submitted_at,
    CASE WHEN graded_at <= getvariable('export_time') THEN score
         WHEN getvariable('ungraded_as_zero')         THEN 0 END AS raw_score,
    CASE WHEN graded_at <= getvariable('export_time') THEN NULL
         ELSE assessment_id END                                  AS ungraded_questions
FROM assignment_submissions
WHERE submitted_at <= getvariable('export_time')
QUALIFY row_number() OVER (PARTITION BY student_id, assessment_id
                           ORDER BY submitted_at DESC, submission_id DESC) = 1;

-- Both kinds in one shape, plus which regrades fed into the item.
CREATE OR REPLACE TEMP VIEW item_scores AS
WITH regrade_ids AS (
    SELECT g.student_id, q.assessment_id,
           string_agg(g.regrade_id || ' ' || g.question_id || ' ' || g.old_score || '->' || g.new_score,
                      '; ' ORDER BY g.regrade_id) AS regrades
    FROM regrades_used g
    JOIN questions q USING (question_id)
    GROUP BY ALL
)
SELECT
    s.student_id, s.assessment_id, s.submitted_at, s.raw_score,
    s.raw_score IS NOT NULL       AS is_graded,
    s.ungraded_questions,
    s.rekeyed_questions,
    s.questions_with_extra_rows,
    rg.regrades
FROM question_item_scores s
LEFT JOIN regrade_ids rg USING (student_id, assessment_id)
UNION ALL BY NAME
SELECT
    a.student_id, a.assessment_id, a.submitted_at, a.raw_score,
    a.raw_score IS NOT NULL       AS is_graded,
    a.ungraded_questions,
    NULL AS rekeyed_questions,
    0    AS questions_with_extra_rows,
    NULL AS regrades
FROM assignment_item_scores a;
