-- 02_late_penalty: rule 2.
-- Each day late takes off LATE_PENALTY_PER_DAY of the item's possible
-- points, up to LATE_PENALTY_CAP. Any part of a day is a full day, so
-- 1 second late = 1 day = ceil(seconds late / 86400).
-- Assumption (FLOOR_SCORE_AT_ZERO): a score can't go below 0.

CREATE OR REPLACE TEMP VIEW item_late AS
WITH lateness AS (
    SELECT
        s.*,
        a.due_at,
        a.points_possible,
        CASE WHEN s.submitted_at > a.due_at
             THEN CAST(ceil(date_diff('second', a.due_at, s.submitted_at) / 86400.0) AS INTEGER)
             ELSE 0 END AS days_late
    FROM item_scores s
    JOIN assessments a USING (assessment_id)
)
SELECT
    *,
    least(days_late * getvariable('late_penalty_per_day'),
          getvariable('late_penalty_cap')) * points_possible        AS penalty,
    CASE
        WHEN raw_score IS NULL THEN NULL
        WHEN getvariable('floor_at_zero')
            THEN greatest(raw_score - least(days_late * getvariable('late_penalty_per_day'),
                                            getvariable('late_penalty_cap')) * points_possible, 0)
        ELSE raw_score - least(days_late * getvariable('late_penalty_per_day'),
                               getvariable('late_penalty_cap')) * points_possible
    END                                                             AS score_after_penalty
FROM lateness;
