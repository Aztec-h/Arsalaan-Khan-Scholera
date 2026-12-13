-- 05_category: rule 6.
-- Category score = points earned / points possible, over the items that
-- count. A category with nothing counting has no score (NULL), not 0.

CREATE OR REPLACE TEMP VIEW category_scores AS
SELECT
    r.student_id,
    w.category,
    w.weight,
    count(l.assessment_id)                       AS items_counted,
    sum(l.final_points)                          AS points_earned,
    sum(l.points_possible)                       AS points_possible,
    sum(l.final_points) / sum(l.points_possible) AS score
FROM roster r
CROSS JOIN cfg_weights w
LEFT JOIN ledger l
       ON l.student_id = r.student_id
      AND l.category   = w.category
      AND l.counts
GROUP BY r.student_id, w.category, w.weight;
