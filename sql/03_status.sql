-- 03_status: rules 3 and 4. Every (student, item) gets exactly one status:
--
--   graded    submitted and fully graded           -> counts, score after penalty
--   missing   nothing submitted, due date passed   -> counts as 0     (rule 3)
--   not_due   nothing submitted, not due yet       -> left out
--   ungraded  submitted, some part not graded yet  -> left out, not 0 (rule 4)
--
-- "Missing" means no rows at all; "ungraded" means rows exist with an empty
-- score. Keeping them apart is what stops an ungraded item becoming a 0.

CREATE OR REPLACE TEMP VIEW item_status AS
SELECT
    si.student_id,
    si.assessment_id,
    si.title,
    si.category,
    si.due_at,
    si.points_possible,
    l.submitted_at,
    l.raw_score,
    coalesce(l.days_late, 0)            AS days_late,
    CASE WHEN l.is_graded THEN l.penalty ELSE 0 END AS penalty,
    l.score_after_penalty,
    l.ungraded_questions,
    l.rekeyed_questions,
    coalesce(l.questions_with_extra_rows, 0) AS questions_with_extra_rows,
    l.regrades,
    CASE
        WHEN l.student_id IS NULL AND si.due_at <= getvariable('export_time') THEN 'missing'
        WHEN l.student_id IS NULL                                            THEN 'not_due'
        WHEN NOT l.is_graded                                                 THEN 'ungraded'
        ELSE 'graded'
    END AS status
FROM student_items si
LEFT JOIN item_late l USING (student_id, assessment_id);

-- Points each item carries into rules 5-6, before any quiz is dropped.
CREATE OR REPLACE TEMP VIEW item_points AS
SELECT
    *,
    CASE status WHEN 'graded' THEN score_after_penalty
                WHEN 'missing' THEN 0 END        AS item_points,
    status IN ('graded', 'missing')              AS eligible
FROM item_status;
