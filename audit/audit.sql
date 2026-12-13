-- Data audit for the CS 115 gradebook export.
--
-- Each check is one query. It returns the rows that need attention, so
-- 0 rows means the check passed.
--   level ISSUE = a real data problem that affects grades or must be decided on
--   level INFO  = expected situations the grade logic has to handle (late, missing, ...)
--
-- Run with: python audit/run_audit.py
-- `getvariable('export_time')` is set by the runner from config.EXPORT_TIME.
-- To run in the DuckDB CLI instead, first run:
--   SET VARIABLE export_time = TIMESTAMP '2026-11-20 12:00:00';
--
-- Format: a header line `-- check: <id> | <level> | <description>` before each query.


-- ===================================================================
-- Integrity
-- ===================================================================

-- check: I01 | ISSUE | Duplicate primary keys in any table
SELECT 'students' AS tbl, student_id AS id, count(*) AS n FROM students GROUP BY ALL HAVING count(*) > 1
UNION ALL SELECT 'enrollments', student_id, count(*) FROM enrollments GROUP BY ALL HAVING count(*) > 1
UNION ALL SELECT 'assessments', assessment_id, count(*) FROM assessments GROUP BY ALL HAVING count(*) > 1
UNION ALL SELECT 'questions', question_id, count(*) FROM questions GROUP BY ALL HAVING count(*) > 1
UNION ALL SELECT 'responses', response_id, count(*) FROM responses GROUP BY ALL HAVING count(*) > 1
UNION ALL SELECT 'assignment_submissions', submission_id, count(*) FROM assignment_submissions GROUP BY ALL HAVING count(*) > 1
UNION ALL SELECT 'regrades', regrade_id, count(*) FROM regrades GROUP BY ALL HAVING count(*) > 1;

-- check: I02 | ISSUE | Rows pointing at a student, question or assessment that doesn't exist
SELECT 'responses.student_id' AS ref, r.response_id AS row_id FROM responses r LEFT JOIN students s USING (student_id) WHERE s.student_id IS NULL
UNION ALL SELECT 'responses.question_id', r.response_id FROM responses r LEFT JOIN questions q USING (question_id) WHERE q.question_id IS NULL
UNION ALL SELECT 'assignment_submissions.student_id', x.submission_id FROM assignment_submissions x LEFT JOIN students s USING (student_id) WHERE s.student_id IS NULL
UNION ALL SELECT 'assignment_submissions.assessment_id', x.submission_id FROM assignment_submissions x LEFT JOIN assessments a USING (assessment_id) WHERE a.assessment_id IS NULL
UNION ALL SELECT 'regrades.student_id', g.regrade_id FROM regrades g LEFT JOIN students s USING (student_id) WHERE s.student_id IS NULL
UNION ALL SELECT 'regrades.question_id', g.regrade_id FROM regrades g LEFT JOIN questions q USING (question_id) WHERE q.question_id IS NULL
UNION ALL SELECT 'questions.assessment_id', q.question_id FROM questions q LEFT JOIN assessments a USING (assessment_id) WHERE a.assessment_id IS NULL
UNION ALL SELECT 'enrollments.student_id', e.student_id FROM enrollments e LEFT JOIN students s USING (student_id) WHERE s.student_id IS NULL;

-- check: I03 | ISSUE | Students with no enrollment row
SELECT s.* FROM students s LEFT JOIN enrollments e USING (student_id) WHERE e.student_id IS NULL;

-- check: I04 | ISSUE | Enrollment status and dropped_at disagree
SELECT * FROM enrollments
WHERE (status = 'dropped') <> (dropped_at IS NOT NULL)
   OR status NOT IN ('active', 'dropped');

-- check: I05 | ISSUE | Non-student accounts enrolled as active (email not on the student domain)
SELECT s.student_id, s.name, s.email, e.section, e.status
FROM students s JOIN enrollments e USING (student_id)
WHERE e.status = 'active' AND s.email NOT LIKE '%@students.northfield.edu';

-- check: I06 | INFO | Dropped students who have coursework in the export
SELECT e.student_id, e.dropped_at,
       (SELECT count(*) FROM responses r WHERE r.student_id = e.student_id) AS responses,
       (SELECT count(*) FROM assignment_submissions x WHERE x.student_id = e.student_id) AS submissions,
       (SELECT count(*) FROM responses r WHERE r.student_id = e.student_id AND r.submitted_at > e.dropped_at)
     + (SELECT count(*) FROM assignment_submissions x WHERE x.student_id = e.student_id AND x.submitted_at > e.dropped_at) AS rows_after_drop
FROM enrollments e
WHERE e.status = 'dropped';

-- check: I07 | INFO | Active students per section (real students only; small sections matter for privacy)
SELECT e.section, count(*) AS active_students
FROM enrollments e JOIN students s USING (student_id)
WHERE e.status = 'active' AND s.email LIKE '%@students.northfield.edu'
GROUP BY ALL ORDER BY e.section;

-- check: I08 | ISSUE | Coded columns hold a value outside the allowed set (typo, wrong case, stray space, empty)
-- Filters and joins compare these exactly, so 'Quiz' or 'B ' would silently drop rows.
SELECT 'enrollments.status' AS col, status AS bad_value, count(*) AS n FROM enrollments
WHERE status IS NULL OR status NOT IN ('active', 'dropped') GROUP BY ALL
UNION ALL SELECT 'enrollments.section', section, count(*) FROM enrollments
WHERE section IS NULL OR section NOT IN ('A', 'B', 'C') GROUP BY ALL
UNION ALL SELECT 'enrollments.course_id', course_id, count(*) FROM enrollments
WHERE course_id IS NULL OR course_id <> 'cs115-f26' GROUP BY ALL
UNION ALL SELECT 'assessments.category', category, count(*) FROM assessments
WHERE category IS NULL OR category NOT IN ('quiz', 'assignment', 'midterm') GROUP BY ALL
UNION ALL SELECT 'questions.kind', kind, count(*) FROM questions
WHERE kind IS NULL OR kind NOT IN ('multiple_choice', 'written') GROUP BY ALL
UNION ALL SELECT 'questions.answer_key', answer_key, count(*) FROM questions
WHERE answer_key IS NOT NULL AND answer_key NOT IN ('A', 'B', 'C', 'D') GROUP BY ALL
UNION ALL SELECT 'questions.topic', topic, count(*) FROM questions
WHERE topic IS NULL OR topic <> lower(trim(topic)) GROUP BY ALL
UNION ALL SELECT 'responses.answer (multiple choice)', r.answer, count(*)
FROM responses r JOIN questions q USING (question_id)
WHERE q.kind = 'multiple_choice' AND (r.answer IS NULL OR r.answer NOT IN ('A', 'B', 'C', 'D')) GROUP BY ALL
UNION ALL SELECT 'assessments.points_possible', CAST(points_possible AS VARCHAR), count(*) FROM assessments
WHERE points_possible IS NULL OR points_possible <= 0 GROUP BY ALL
UNION ALL SELECT 'questions.points', CAST(points AS VARCHAR), count(*) FROM questions
WHERE points IS NULL OR points <= 0 GROUP BY ALL;


-- ===================================================================
-- Assessments and questions
-- ===================================================================

-- check: A01 | ISSUE | Question points don't add up to the item's points_possible
SELECT a.assessment_id, a.points_possible, sum(q.points) AS question_points
FROM assessments a JOIN questions q USING (assessment_id)
GROUP BY ALL HAVING sum(q.points) <> a.points_possible;

-- check: A02 | ISSUE | Quiz or midterm with no questions, or assignment with questions
SELECT a.assessment_id, a.category, count(q.question_id) AS n_questions
FROM assessments a LEFT JOIN questions q USING (assessment_id)
GROUP BY ALL
HAVING (a.category IN ('quiz', 'midterm') AND count(q.question_id) = 0)
    OR (a.category = 'assignment' AND count(q.question_id) > 0);

-- check: A03 | ISSUE | Answer key looks wrong: most students picked the same answer, and it isn't the key
WITH picks AS (
    SELECT q.question_id, q.topic, q.answer_key, r.answer, count(*) AS n,
           sum(count(*)) OVER (PARTITION BY q.question_id) AS total
    FROM responses r JOIN questions q USING (question_id)
    WHERE q.kind = 'multiple_choice'
    GROUP BY q.question_id, q.topic, q.answer_key, r.answer
)
SELECT question_id, topic, answer_key, answer AS most_common_answer, n, total,
       round(100.0 * n / total, 1) AS pct_chose_it
FROM picks
QUALIFY row_number() OVER (PARTITION BY question_id ORDER BY n DESC) = 1
    AND answer <> answer_key AND n > total / 2;

-- check: A04 | INFO | Quiz questions whose topic isn't in the quiz title (review question, or mislabelled?)
SELECT q.question_id, a.title, q.topic
FROM questions q JOIN assessments a USING (assessment_id)
WHERE a.category = 'quiz'
  AND strpos(lower(replace(a.title, ',', '')), split_part(lower(q.topic), ' ', 1)) = 0;

-- check: A05 | ISSUE | Multiple-choice question with no answer key, or written question with one
SELECT * FROM questions
WHERE (kind = 'multiple_choice' AND answer_key IS NULL)
   OR (kind = 'written' AND answer_key IS NOT NULL)
   OR kind NOT IN ('multiple_choice', 'written');


-- ===================================================================
-- Responses (quiz and midterm answers)
-- ===================================================================

-- check: R01 | ISSUE | More than one response row for the same student and question
SELECT student_id, question_id, count(*) AS n,
       list(response_id ORDER BY graded_at) AS response_ids,
       list(score ORDER BY graded_at) AS scores,
       list(graded_at ORDER BY graded_at) AS graded_at
FROM responses
GROUP BY ALL HAVING count(*) > 1
ORDER BY student_id;

-- check: R02 | ISSUE | Regrade log doesn't match the responses table (old row = old_score, newest row = new_score at regraded_at)
WITH ranked AS (
    SELECT *, row_number() OVER (PARTITION BY student_id, question_id ORDER BY graded_at DESC) AS rn_desc,
              row_number() OVER (PARTITION BY student_id, question_id ORDER BY graded_at ASC) AS rn_asc
    FROM responses
)
SELECT g.regrade_id, g.student_id, g.question_id, g.old_score, g.new_score,
       o.score AS first_score, l.score AS latest_score, l.graded_at AS latest_graded_at, g.regraded_at
FROM regrades g
LEFT JOIN ranked o ON o.student_id = g.student_id AND o.question_id = g.question_id AND o.rn_asc = 1
LEFT JOIN ranked l ON l.student_id = g.student_id AND l.question_id = g.question_id AND l.rn_desc = 1
WHERE o.score IS DISTINCT FROM g.old_score
   OR l.score IS DISTINCT FROM g.new_score
   OR l.graded_at IS DISTINCT FROM g.regraded_at;

-- check: R03 | ISSUE | One sitting with more than one submitted_at
SELECT r.student_id, q.assessment_id, count(DISTINCT r.submitted_at) AS n_times
FROM responses r JOIN questions q USING (question_id)
GROUP BY ALL HAVING count(DISTINCT r.submitted_at) > 1;

-- check: R04 | ISSUE | Partial sitting: student answered some but not all questions of an item
WITH n_q AS (SELECT assessment_id, count(*) AS n FROM questions GROUP BY ALL)
SELECT r.student_id, q.assessment_id, count(DISTINCT r.question_id) AS answered, n_q.n AS total
FROM responses r JOIN questions q USING (question_id) JOIN n_q USING (assessment_id)
GROUP BY r.student_id, q.assessment_id, n_q.n
HAVING count(DISTINCT r.question_id) <> n_q.n;

-- check: R05 | ISSUE | score and graded_at disagree (one empty, the other not)
SELECT * FROM responses WHERE (score IS NULL) <> (graded_at IS NULL);

-- check: R06 | ISSUE | Score below 0 or above the question's points
SELECT r.response_id, r.student_id, r.question_id, r.score, q.points
FROM responses r JOIN questions q USING (question_id)
WHERE r.score < 0 OR r.score > q.points;

-- check: R07 | ISSUE | Multiple-choice score disagrees with the answer key
SELECT r.response_id, r.student_id, r.question_id, r.answer, q.answer_key, r.score, q.points
FROM responses r JOIN questions q USING (question_id)
WHERE q.kind = 'multiple_choice' AND r.score IS NOT NULL
  AND r.score <> CASE WHEN r.answer = q.answer_key THEN q.points ELSE 0 END;

-- check: R08 | INFO | Ungraded responses (the whole item won't count yet, rule 4)
SELECT r.response_id, r.student_id, q.assessment_id, r.question_id, q.kind, r.submitted_at
FROM responses r JOIN questions q USING (question_id)
WHERE r.score IS NULL
ORDER BY q.assessment_id, r.student_id;


-- ===================================================================
-- Assignment submissions
-- ===================================================================

-- check: S01 | ISSUE | More than one submission for the same student and assignment
SELECT student_id, assessment_id, count(*) AS n, list(submission_id) AS submission_ids
FROM assignment_submissions GROUP BY ALL HAVING count(*) > 1;

-- check: S02 | ISSUE | score and graded_at disagree, or score out of range
SELECT x.*, a.points_possible
FROM assignment_submissions x JOIN assessments a USING (assessment_id)
WHERE (x.score IS NULL) <> (x.graded_at IS NULL)
   OR x.score < 0 OR x.score > a.points_possible;

-- check: S03 | INFO | Ungraded assignment submissions (won't count yet, rule 4)
SELECT * FROM assignment_submissions WHERE score IS NULL ORDER BY assessment_id, student_id;


-- ===================================================================
-- Regrades
-- ===================================================================

-- check: G01 | ISSUE | Regrade for a student/question with no response
SELECT g.* FROM regrades g
LEFT JOIN responses r USING (student_id, question_id)
WHERE r.response_id IS NULL;

-- check: G02 | ISSUE | Regraded before requested, or more than one regrade for the same answer
SELECT *, count(*) OVER (PARTITION BY student_id, question_id) AS n_for_answer
FROM regrades
QUALIFY regraded_at < requested_at OR count(*) OVER (PARTITION BY student_id, question_id) > 1;


-- ===================================================================
-- Time (as of the export)
-- ===================================================================

-- check: T01 | ISSUE | Timestamps after the export time, or graded before submitted
SELECT 'responses' AS tbl, response_id AS row_id, submitted_at, graded_at FROM responses
WHERE submitted_at > getvariable('export_time') OR graded_at > getvariable('export_time') OR graded_at < submitted_at
UNION ALL
SELECT 'assignment_submissions', submission_id, submitted_at, graded_at FROM assignment_submissions
WHERE submitted_at > getvariable('export_time') OR graded_at > getvariable('export_time') OR graded_at < submitted_at
UNION ALL
SELECT 'regrades', regrade_id, requested_at, regraded_at FROM regrades
WHERE regraded_at > getvariable('export_time');

-- check: T02 | ISSUE | Work submitted before the student enrolled or after they dropped
WITH work AS (
    SELECT DISTINCT r.student_id, q.assessment_id, r.submitted_at
    FROM responses r JOIN questions q USING (question_id)
    UNION ALL
    SELECT student_id, assessment_id, submitted_at FROM assignment_submissions
)
SELECT w.*, e.enrolled_at, e.dropped_at
FROM work w JOIN enrollments e USING (student_id)
WHERE w.submitted_at < e.enrolled_at OR w.submitted_at > e.dropped_at;

-- check: T03 | INFO | Late work: days late (any part of a day = 1 day), penalised under rule 2
WITH work AS (
    SELECT r.student_id, q.assessment_id, min(r.submitted_at) AS submitted_at
    FROM responses r JOIN questions q USING (question_id)
    GROUP BY ALL
    UNION ALL
    SELECT student_id, assessment_id, submitted_at FROM assignment_submissions
)
SELECT w.student_id, w.assessment_id, w.submitted_at, a.due_at,
       ceil(epoch(w.submitted_at - a.due_at) / 86400)::INT AS days_late
FROM work w JOIN assessments a USING (assessment_id)
WHERE w.submitted_at > a.due_at
ORDER BY a.due_at, w.student_id;

-- check: T04 | INFO | Missing work: active student, item past due, nothing submitted (counts as 0, rule 3)
WITH work AS (
    SELECT DISTINCT r.student_id, q.assessment_id
    FROM responses r JOIN questions q USING (question_id)
    UNION
    SELECT student_id, assessment_id FROM assignment_submissions
)
SELECT e.student_id, a.assessment_id, a.due_at
FROM enrollments e CROSS JOIN assessments a
LEFT JOIN work w ON w.student_id = e.student_id AND w.assessment_id = a.assessment_id
WHERE e.status = 'active' AND a.due_at < getvariable('export_time') AND w.student_id IS NULL
ORDER BY a.due_at, e.student_id;

-- check: T05 | INFO | Work on items not due yet at export time (rule 3 doesn't apply to these)
SELECT DISTINCT r.student_id, q.assessment_id, r.submitted_at
FROM responses r JOIN questions q USING (question_id) JOIN assessments a ON a.assessment_id = q.assessment_id
WHERE a.due_at >= getvariable('export_time')
UNION ALL
SELECT x.student_id, x.assessment_id, x.submitted_at
FROM assignment_submissions x JOIN assessments a USING (assessment_id)
WHERE a.due_at >= getvariable('export_time');

-- check: A06 | INFO | Answer-key evidence for flagged questions: how students who chose each answer did on the rest of that item
WITH flagged AS (SELECT 'quiz3_q4' AS question_id),
item AS (SELECT q.question_id, q.assessment_id FROM questions q JOIN flagged USING (question_id)),
rest AS (
    SELECT r.student_id, item.question_id AS flagged_q, sum(r.score) AS rest_score,
           sum(q.points) AS rest_points
    FROM responses r JOIN questions q USING (question_id)
    JOIN item ON item.assessment_id = q.assessment_id AND q.question_id <> item.question_id
    GROUP BY ALL
)
SELECT r.question_id, q.answer_key, r.answer, count(*) AS students,
       round(avg(rest.rest_score), 2) AS avg_score_on_rest_of_item, any_value(rest.rest_points) AS rest_points,
       list(r.student_id ORDER BY r.student_id) FILTER (WHERE r.student_id IN (SELECT student_id FROM students WHERE email NOT LIKE '%@students.northfield.edu')) AS test_accounts
FROM responses r JOIN questions q USING (question_id)
JOIN rest ON rest.student_id = r.student_id AND rest.flagged_q = r.question_id
GROUP BY ALL ORDER BY students DESC;
