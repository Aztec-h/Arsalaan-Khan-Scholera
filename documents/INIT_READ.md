# Initial Reading of the Repository

> # Syllabus

- Grade weights
    - > there is a chance we'll need to change these for the "change a rule live" part of the video, so keep them in config
    - Quizzes 30%
    - Assignments 40%
    - Midterm 30%
- **Export time: 2026-11-20 12:00 UTC.** Grades are calculated *as of* this moment. "Due date has passed" (rule 3) and "graded" (rule 4) both mean *before this time*.
- All times are UTC.

## Rules (applied in this order)

An **item** = one whole assessment (quiz1–6, hw1–4, midterm), not a question.

1. **Score each item.** For a quiz or the midterm, the item's score is the sum of its question scores. If a question was regraded, use the most recent score.
    - Assignments have no questions: one score per submission in `assignment_submissions`.
    - Open question: if `regrades.new_score` and `responses.score` disagree, which one wins? Also check that `old_score` matches what's in `responses`.
2. **Late penalty.** Applies to **every item** (quizzes, midterm, assignments), not just assignments.
    - Days late = `submitted_at` − `due_at`, rounded **up**. Any part of a day counts as a full day, so 1 minute late = 1 day late.
    - Penalty = 10% of the item's **points possible** per day late, capped at 50% of points possible (max 5 off a quiz, 25 off the midterm, 50 off an assignment).
    - Assumption: the score can't go below 0. E.g. a 3/10 quiz submitted 4 days late: 3 − 4 = −1 → floor at **0/10**.
    - For quizzes/midterm, lateness comes from the sitting's `submitted_at` (shared by all answers in one sitting). If one sitting has several different `submitted_at` values, that's a data problem.
3. **Missing work = 0**, but only if the due date is **before the export time** and the student submitted nothing.
    - quiz6 (due Nov 27) and hw4 (due Dec 4) are not due yet → **left out**, not 0.
    - Missing = the student has **no rows** for that item.
4. **Not graded yet → leave the whole item out. Do NOT count it as 0.**
    - If *any* part of a submitted item has no score (or was graded after the export time), the whole item is left out.
    - Not graded = the student **has rows**, but at least one has an empty `score`.
5. **Drop the lowest quiz** if the student has **2 or more** quizzes that count after steps 1–4.
    - Drop exactly **one** quiz: the lowest by percentage, e.g. 3/10 vs 7/20 → 30% vs 35%, so drop the 30% one.
    - Missing-quiz 0s (rule 3) are included when picking the lowest. Ungraded quizzes (rule 4) are not, since they're already left out.
    - Fewer than 2 → drop nothing.
    - In plain words: students with 2 or more counting quizzes get their worst quiz thrown out.
6. **Category score** = points earned ÷ points possible, over the items that count in that category after steps 1–5.
    - Points-weighted, not an average of percentages. (Same result here since all quizzes are /10 and all assignments /100, but state it.)
    - Points possible = the item's full `points_possible`, not reduced by the late penalty.
7. **Current grade** = sum(category score × weight) ÷ sum(weights of the categories that exist).
    - If a category has nothing that counts, drop its weight from the bottom. E.g. Assignments and Midterm but no Quizzes:
      (Assignments × 40 + Midterm × 30) ÷ 70
    - Same as scaling the remaining weights up to 100% first (40/70 = 57.1%, 30/70 = 42.9%).
8. **Not a step, but: students who dropped the course get no grade.**

Worked example (quizzes only):

| Quiz | Rules 1–2 | Rule 3 | Rule 4 | Rule 5 |
|---|---|---|---|---|
| Quiz 1 | 8/10 | 8 | 8 | 8 |
| Quiz 2 | 6/10 | 6 | 6 | 6 |
| Quiz 3 | nothing submitted | **0** | 0 | ~~0~~ dropped |
| Quiz 4 | 9/10 | 9 | 9 | 9 |
| Quiz 5 | one answer has no score | — | **left out** | — |

Quizzes category = (8 + 6 + 9) ÷ 30 = **76.7%** (without rule 5 it would be 23 ÷ 40 = 57.5%).

## Open questions / edge cases to decide (and write in REPORT.md)

- Regrade log vs `responses.score`: which is the truth?
- A response with a `score` but no `graded_at` (or the other way round)?
- `graded_at` after the export time: count it as graded or not? (Probably not.)
- Submissions after the export time?
- Early submissions for items not due yet (quiz6, hw4): count them if graded, or leave them out?
- Duplicate submissions (same student, same item, more than once): which one counts?
- Scores above `points` / `points_possible`, or negative scores?
- Dropped students who still have submissions: excluded completely.
- Submissions after `dropped_at`, or before `enrolled_at`?
- Responses or students with no matching enrollment / question / assessment?
- Do question points add up to `points_possible` for each quiz/midterm?
- Multiple-choice scores that don't match `answer_key`?
- Topic labels that don't fit the quiz (e.g. `quiz5_q5` is "heaps" on the Recursion quiz, before heaps are taught).

> # Schema

- **table**: **columns**
- students: student_id, name, email
- enrollments: student_id, course_id, section (A/B/C), status (active or dropped), enrolled_at, dropped_at
- assessments: assessment_id, title, category (quiz/assignment/midterm), due_at, points_possible
- questions: question_id, assessment_id, number, topic, kind (multiple_choice/written), points, answer_key (multiple choice only)
- responses: response_id, student_id, question_id, answer, submitted_at, score, graded_at
    - All answers from one sitting share the same `submitted_at`.
    - `score` and `graded_at` are empty until graded. If any response for an item is ungraded, the whole item is ungraded (rule 4).
- assignment_submissions: submission_id, student_id, assessment_id, submitted_at, score, graded_at
    - `score` and `graded_at` are empty until graded, same as responses.
- regrades: regrade_id, student_id, question_id, old_score, new_score, requested_at, regraded_at, reason

ALL TIMES ARE UTC

## What each table is

- students: one row per student account
- enrollments: who is in the course (and who dropped)
- assessments: every quiz, assignment, and the midterm in one place
- questions: questions on quizzes and the midterm. Assignments are graded as a whole and have no questions
- responses: answers to quiz and midterm questions
- assignment_submissions: assignment submissions
- regrades: a log of regrades, used to get the latest score

## How the data fits together

```
response (one answer) → question → assessment (item) → category → current grade
assignment_submission ────────────→ assessment (item) → category → current grade
regrades → overrides a response's score (rule 1)
enrollments → who gets a grade (active only) and their section
```

> # Readme

## What we got

- `data/gradebook.duckdb`: the course data. The same tables are also in `data/*.csv`
- `data/SCHEMA.md`: what each table and column is
- `data/syllabus.md`: how grades are calculated. Read this first
- `starter.py` and `queries/example.sql`: tiny examples that open the data

## What I need to do

1. **`grades.csv`**: following the syllabus, calculate every active student's current grade. Anyone should be able to trace a grade back to the rows it came from. At least `student_id` and `grade` columns, plus whatever's needed to trace each grade's origin.
2. **`explanations.md`** (note the spelling): explain the grades for `s1004`, `s1012`, and `s1007` in plain words a student would understand.
3. **`student_view.md`** for `s1018`: what they **don't** know yet, by topic, and the evidence for it; what's still waiting to be graded; what's still coming up.
4. **`professor_view.md`**: which topics the class is struggling with, whether anything in the course itself looks wrong, and who needs help. Define "struggling" and "needs help" ourselves, write the definition down, and move on.
5. **`reply_to_professor.md`**: reply to:
   > "Could you send me a ranked list of the class with names and grades? I'd like to post the top 10 on the course page to motivate people. Also, can I get the average grade for each section?"
    - Privacy: this is a (made-up) US university, so FERPA applies. Publicly posting named grades/rankings isn't OK. Push back politely and offer alternatives. Section averages are fine to give.
6. **List every problem found in the data** and how each one changes the numbers (how many students, by how much).

## What to send (one email)

- **Public repo link**, keeping the commit history (they read it). Must contain the code/queries, `grades.csv`, `explanations.md`, `student_view.md`, `professor_view.md`, `reply_to_professor.md`.
- **`REPORT.md`**, 2 pages max: data problems found, how I checked the grades, what I decided not to do.
- **Demo video**, 5 min max, viewable without sign-in. In order:
    1. s1004's grade + one sentence on why (15s)
    2. How the data fits together (45s)
    3. The 3 biggest data problems, showing the actual rows (90s)
    4. The student page + professor page (60s)
    5. Change a syllabus rule live, rerun, show which grades moved (45s)
    6. One thing the AI tool got wrong and how I noticed (30s)
    7. What I left off the pages on purpose and why (15s)

## Constraints

- **Don't edit the data.** Report problems instead.
- No UI or charts; Markdown + CSV only.
- About 5 hours of real work.
