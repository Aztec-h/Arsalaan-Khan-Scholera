-- 04_drop_lowest: rule 5, then build the ledger.
-- Among quizzes that count after rules 1-4 (graded or missing-as-0; not
-- ungraded, not not-due), drop the lowest by percentage, but only if the
-- student has at least MIN_QUIZZES_FOR_DROP of them. A missing 0 can be the
-- dropped one. Ties: the quiz due first is dropped (grade is the same).

CREATE OR REPLACE TEMP VIEW item_dropped AS
WITH quiz_rank AS (
    SELECT
        student_id,
        assessment_id,
        row_number() OVER (PARTITION BY student_id
                           ORDER BY item_points / points_possible, due_at, assessment_id) AS rank_low,
        count(*)     OVER (PARTITION BY student_id) AS quizzes_counting
    FROM item_points
    WHERE category = 'quiz' AND eligible
)
SELECT
    p.*,
    coalesce(
        getvariable('drop_lowest_quiz')
        AND qr.quizzes_counting >= getvariable('min_quizzes_for_drop')
        AND qr.quizzes_counting >  getvariable('quizzes_to_drop')
        AND qr.rank_low         <= getvariable('quizzes_to_drop'),
        false) AS dropped
FROM item_points p
LEFT JOIN quiz_rank qr USING (student_id, assessment_id);

-- The ledger: one row per (student, item) with every step's value and a
-- plain-English note. Any grade can be rebuilt by hand from this table.
CREATE OR REPLACE TEMP VIEW ledger AS
SELECT
    student_id,
    assessment_id,
    category,
    points_possible,
    status,
    raw_score,
    regrades,
    submitted_at,
    due_at,
    days_late,
    penalty,
    score_after_penalty,
    eligible AND NOT dropped                       AS counts,
    dropped,
    CASE WHEN eligible AND NOT dropped THEN item_points END AS final_points,
    concat_ws('; ',
        CASE status
            WHEN 'missing'  THEN 'missing: due date passed, nothing submitted, counts as 0'
            WHEN 'not_due'  THEN 'not due yet (due ' || strftime(due_at, '%b %-d') || '), left out'
            WHEN 'ungraded' THEN 'submitted but not fully graded (' || ungraded_questions || '), left out'
        END,
        CASE WHEN days_late > 0 THEN
            days_late || (CASE WHEN days_late = 1 THEN ' day' ELSE ' days' END) || ' late'
            || CASE WHEN status = 'graded' THEN ', -' || printf('%g', penalty) || ' points' ELSE '' END
        END,
        CASE WHEN status = 'graded' AND ungraded_questions IS NOT NULL
             THEN 'not fully graded (' || ungraded_questions || '), blanks counted as 0 (TREAT_UNGRADED_AS_ZERO)' END,
        CASE WHEN regrades IS NOT NULL THEN 'regrade used: ' || regrades END,
        CASE WHEN questions_with_extra_rows > 0 AND regrades IS NULL
             THEN questions_with_extra_rows || ' question(s) with extra response rows' END,
        CASE WHEN rekeyed_questions IS NOT NULL THEN 'rescored with corrected key: ' || rekeyed_questions END,
        CASE WHEN dropped THEN 'dropped as lowest quiz' END
    ) AS note
FROM item_dropped;
