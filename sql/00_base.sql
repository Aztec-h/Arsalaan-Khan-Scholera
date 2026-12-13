-- 00_base: who gets a grade, which items exist, and which rows we trust.
--
-- Settings come from config.py via grades.py:
--   variables  getvariable('export_time'), ('course_id'), ...
--   tables     cfg_weights, cfg_test_accounts, cfg_key_overrides
-- Nothing in data/ is changed: every step is a TEMP view.

-- Roster: active students only ("Students who dropped the course don't get
-- a grade"), minus test/staff accounts (DATA_ISSUES #1, toggle).
CREATE OR REPLACE TEMP VIEW roster AS
SELECT e.student_id, s.name, e.section
FROM enrollments e
JOIN students s USING (student_id)
WHERE e.course_id = getvariable('course_id')
  AND e.status = 'active'
  AND NOT (getvariable('exclude_test_accounts')
           AND e.student_id IN (SELECT student_id FROM cfg_test_accounts));

-- Every (student, item) pair. The ledger has exactly one row for each, so
-- nothing can silently go missing: an item with no work still gets a row.
CREATE OR REPLACE TEMP VIEW student_items AS
SELECT r.student_id, a.assessment_id, a.title, a.category, a.due_at, a.points_possible
FROM roster r
CROSS JOIN assessments a;

-- Responses as of the export time, one row per student + question.
-- DATA_ISSUES #2: six regrades were stored as a second row. Rule 1 says use
-- the most recent score, so keep the newest graded row (toggle: when off,
-- every row is kept and summed, i.e. the naive over-count).
-- A score graded after the export time is treated as "not graded yet".
CREATE OR REPLACE TEMP VIEW responses_used AS
WITH as_of AS (
    SELECT r.response_id, r.student_id, r.question_id, r.answer, r.submitted_at,
           CASE WHEN r.graded_at <= getvariable('export_time') THEN r.score END AS score,
           CASE WHEN r.graded_at <= getvariable('export_time') THEN r.graded_at END AS graded_at
    FROM responses r
    WHERE r.submitted_at <= getvariable('export_time')
),
ranked AS (
    SELECT *,
           row_number() OVER (PARTITION BY student_id, question_id
                              ORDER BY graded_at DESC NULLS LAST, response_id DESC) AS rn,
           count(*)     OVER (PARTITION BY student_id, question_id) AS rows_for_question
    FROM as_of
)
SELECT ranked.*,
       -- DATA_ISSUES #3: optional answer-key correction (off by default).
       CASE
           WHEN k.question_id IS NOT NULL AND ranked.score IS NOT NULL
               THEN CASE WHEN ranked.answer = k.answer_key THEN q.points ELSE 0 END
           ELSE ranked.score
       END AS score_used,
       k.question_id IS NOT NULL AS key_overridden
FROM ranked
JOIN questions q USING (question_id)
LEFT JOIN cfg_key_overrides k USING (question_id)
WHERE rn = 1 OR NOT getvariable('use_latest_response_only');

-- Regrades that happened by the export time, for labelling in the ledger.
CREATE OR REPLACE TEMP VIEW regrades_used AS
SELECT *
FROM regrades
WHERE regraded_at <= getvariable('export_time');
