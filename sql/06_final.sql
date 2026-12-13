-- 06_final: rule 7.
-- Grade = sum(score x weight) / sum(weights of categories that have a score).
-- Dividing by the weights actually used is the "scale the other weights up
-- so they add to 100%" step: e.g. no midterm -> divide by 0.70.

CREATE OR REPLACE TEMP VIEW grades AS
WITH cat AS (
    SELECT
        student_id,
        max(score)         FILTER (WHERE category = 'quiz')       AS quiz_score,
        max(items_counted) FILTER (WHERE category = 'quiz')       AS quizzes_counted,
        max(score)         FILTER (WHERE category = 'assignment') AS assignment_score,
        max(items_counted) FILTER (WHERE category = 'assignment') AS assignments_counted,
        max(score)         FILTER (WHERE category = 'midterm')    AS midterm_score,
        sum(score * weight) FILTER (WHERE score IS NOT NULL)      AS weighted_sum,
        sum(weight)         FILTER (WHERE score IS NOT NULL)      AS weight_used
    FROM category_scores
    GROUP BY student_id
),
items AS (
    SELECT
        student_id,
        string_agg(assessment_id, ' ' ORDER BY due_at) FILTER (WHERE dropped)             AS quiz_dropped,
        string_agg(assessment_id, ' ' ORDER BY due_at) FILTER (WHERE status = 'missing')  AS items_missing,
        string_agg(assessment_id, ' ' ORDER BY due_at) FILTER (WHERE status = 'ungraded') AS items_ungraded,
        string_agg(assessment_id, ' ' ORDER BY due_at) FILTER (WHERE days_late > 0 AND status = 'graded') AS items_late,
        sum(penalty) FILTER (WHERE counts)                                                AS late_penalty_points
    FROM ledger
    GROUP BY student_id
)
SELECT
    r.student_id,
    r.section,
    c.weighted_sum / c.weight_used AS grade,
    c.quiz_score,
    c.quizzes_counted,
    i.quiz_dropped,
    c.assignment_score,
    c.assignments_counted,
    c.midterm_score,
    c.weight_used,
    i.items_missing,
    i.items_ungraded,
    i.items_late,
    coalesce(i.late_penalty_points, 0) AS late_penalty_points
FROM roster r
JOIN cat   c USING (student_id)
JOIN items i USING (student_id);
