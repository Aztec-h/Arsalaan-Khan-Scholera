# Data issues

Every problem found in the export, the rows that show it, what I decided, and how it changes the numbers.

- Evidence comes from `audit/audit.sql` (check IDs in brackets). Rerun with `python audit/run_audit.py --md`; full output in `outputs/audit_results.md`.
- The data is **not edited**. Every decision is made in code and, where possible, is a toggle in `config.py` so its effect can be measured.
- **Impact** numbers come from `python checks/impact.py` (full output in `outputs/impact.md`): the whole pipeline is rerun with one decision flipped and compared with the real grades. Changes are in grade points (0–100).

As of export time **2026-11-20 12:00 UTC**. 52 accounts: 47 real active students, 3 dropped, 2 test accounts.

## Summary

| # | Problem | Rows | Decision | Impact |
|---|---|---|---|---|
| 1 | Test accounts enrolled as active students | 2 accounts | Exclude | If graded: 99.40 and 95.20, ranks **1 and 2**, pushing 2 real students out of the top 10; class average 76.03 → 76.90 |
| 2 | Regrades stored as extra response rows | 6 answers, 12 rows | Use the newest row per answer | Adding all rows: 5 grades too high (3 by +2.40, 2 by +0.60); the 6th (s1028) hits once their midterm is graded |
| 3 | quiz3_q4 answer key is very likely wrong | 51 answers | Grade as recorded, flag to the professor | With key C: 32 grades change (27 up, 5 down), up to ±2.14; class average 76.03 → 76.76 |
| 4 | midterm_q9 never graded for 5 students | 5 answers | Midterm left out for them (rule 4) | Weights rescaled to 70 for them. Counting blanks as 0 instead would move all 5 (−7.50 to +0.99) |
| 5 | hw3 not graded for 7 students | 7 submissions | hw3 left out for them (rule 4) | Counting hw3 as 0 instead would cut all 7 grades by 5.60 to 11.53 |
| 6 | Section C has only 3 students | 3 students | Don't report Section C's average on its own | Privacy, not grades |
| 7 | quiz5_q5 tagged "heaps" on the Recursion quiz | 1 question | Keep the label, flag it | Topic analysis only |
| 8 | Batch of regrades with the same reason | 5 regrades | No change, flag it | Other students may be owed points |
| 9 | Dropped students have coursework | 3 students | Exclude | None if excluded |

Expected situations the rules already cover (not data errors): 19 late items (rule 2), 9 missing items (rule 3), quiz6 and hw4 not due yet.

---

## 1. Test accounts enrolled as active students [I05]

| student_id | name | email | section |
|---|---|---|---|
| s9001 | Test Student | test.student@scholera-inc.com | A |
| s9002 | Sandbox TA | ta-sandbox@scholera-inc.com | B |

- `status = active`, but the emails are on `scholera-inc.com`, not the student domain, and the names say what they are.
- They have full coursework: every submission timestamped at exactly 23:59:00 three days early, 100 on every assignment, 10/10 on most quizzes.
- **Decision:** exclude them from grades, section averages, rankings, and topic analysis.
- **Impact:** if graded, s9001 gets 99.40 (rank 1 of 49) and s9002 95.20 (rank 2), pushing s1032 and s1007 out of the top 10. No real student's grade changes, but the class average goes 76.03 → 76.90, Section A 75.87 → 76.81, Section B 76.15 → 77.06. Toggle: `EXCLUDE_TEST_ACCOUNTS`.

## 2. Regrades are stored as extra response rows [R01, R02]

For each of the 6 regrades in `regrades`, `responses` holds **two** rows for the same student and question: the original score and the regraded score.

| student | question | original row | regrade row | regrade log |
|---|---|---|---|---|
| s1004 | midterm_q7 | r000896: 4 (Oct 25) | r001877: 5 (Nov 4) | rg006: 4 → 5 |
| s1011 | midterm_q9 | r000968: 1 | r001876: 2 (Nov 3) | rg005: 1 → 2 |
| s1013 | midterm_q8 | r000987: 4 | r001874: 5 | rg003: 4 → 5 |
| s1028 | midterm_q10 | r001139: 4 | r001875: 5 | rg004: 4 → 5 |
| s1036 | midterm_q8 | r001217: 4 | r001873: 5 | rg002: 4 → 5 |
| s1039 | midterm_q7 | r001246: 1 | r001872: 2 | rg001: 1 → 2 |

- The log and the table agree: the old row = `old_score`, the newest row = `new_score`, `graded_at` = `regraded_at` [R02 passes].
- **Decision:** per student and question, use the row with the newest `graded_at` (rule 1: "use the most recent score").
- **Impact:** summing all rows counts both scores (s1004 would get 4 + 5 = 9 on a 5-point question). 5 grades come out too high: s1004, s1013, s1036 by +2.40 (4 extra midterm points), s1011 and s1039 by +0.60. s1028 is not affected *yet* only because their midterm is ungraded (issue 4); it would be the moment q9 is graded. Using the oldest row instead would ignore the regrade and be 1 point too low. Toggle: `USE_LATEST_RESPONSE_ONLY`.
- **Cross-check:** `checks/recompute.py` does not pick the newest row; it takes the first row and applies the `regrades` log. Both methods give identical grades for all 47 students.

## 3. quiz3_q4 answer key is very likely wrong [A03, A06]

`quiz3_q4` (trees) has key **B**, but most students answered **C** (all 51 answers, including dropped and test accounts; among the 46 real active students who took quiz 3: C = 36, B = 8, A = 1, D = 1):

| answer | students | avg on the other 4 quiz3 questions (/8) |
|---|---|---|
| C | 40 | **6.60** |
| B (key) | 9 | 5.33 |
| A | 1 | 4.00 |
| D | 1 | 2.00 |

- Students who picked C did **better** on the rest of the quiz than those who picked the key. On a correct key you'd expect the opposite.
- Both test accounts, which have near-perfect multiple-choice scores everywhere else, answered C and lost the points.
- It's the hardest question in the course by far (17% "correct"; every other multiple-choice question is 59% or higher).
- **Decision:** grade as recorded. The syllabus says to use the recorded scores, and only the professor can change a key. Flag it on the professor page; the toggle `ANSWER_KEY_OVERRIDES = {"quiz3_q4": "C"}` shows what would change if the key were C.
- **Impact:** with key C, 36 real students gain 2 points on quiz 3 and 8 lose 2, but only **32 grades** change (27 up, 5 down, at most ±2.14), because of rule 5: where quiz 3 was the dropped quiz, a gain can move the drop to another quiz or change nothing, and a loss can make quiz 3 the new dropped quiz. Class average 76.03 → 76.76. It also makes "trees" look like a weak topic when it may not be.

## 4. midterm_q9 never graded for 5 students [R08]

| response | student | question | submitted |
|---|---|---|---|
| r000868 | s1001 | midterm_q9 (recursion, written) | Oct 22 |
| r000948 | s1009 | midterm_q9 | Oct 21 |
| r000978 | s1012 | midterm_q9 | Oct 21 |
| r001128 | s1027 | midterm_q9 | Oct 21 |
| r001138 | s1028 | midterm_q9 | Oct 22 |

- All other midterm answers were graded on Oct 25. These 5 are still blank at export, almost 4 weeks later.
- **Decision:** rule 4. The whole midterm doesn't count yet for these 5, so they have no midterm category, and rule 7 scales quizzes and assignments up to 100% (30 → 42.9%, 40 → 57.1%).
- **Impact:** their grade rests on quizzes and assignments only and can move noticeably once q9 is graded. `s1012` is one of the three students to explain. Flag to the professor as overdue grading.
- **What getting rule 4 wrong would cost:** counting the blank q9 as 0 (toggle `TREAT_UNGRADED_AS_ZERO`, for measuring only) moves all 5: s1027 −7.50, s1009 −4.27, s1028 −1.01, s1001 −0.71, and s1012 **+0.99**. A partial midterm can raise a grade when it's stronger than the student's other categories, so the error isn't even always in the same direction.

## 5. hw3 not graded for 7 students [S03]

`sub01596` s1013, `sub01601` **s1018**, `sub01602` s1019, `sub01606` s1024, `sub01616` s1034, `sub01622` s1040, `sub01623` s1041.

- The other 40 hw3 submissions were graded 2–5 days after submission. These 7 had been waiting 12–16 days at export.
- **Decision:** rule 4, so hw3 doesn't count yet for these 7. Their assignment score uses hw1–hw2 only.
- **Impact:** s1018's student page has to say hw3 is still waiting. s1034 and s1041 were also late on hw3 (1 day), so a penalty will apply once it's graded.
- **What getting rule 4 wrong would cost:** counting hw3 as 0 would cut all 7 grades by 5.60 to 11.53 (s1040 85.60 → 74.07; s1018 52.90 → 44.77).

## 6. Section C has only 3 students [I07]

Real active students per section: A = 24, B = 20, C = 3 (s1045, s1046, s1047).

- **Decision:** the professor asked for section averages. With 3 students, a "section average" almost identifies each student's grade, so report A and B, and either combine C with another section or show it only with a note.
- **Impact:** privacy, not grades. Also, the test accounts sit in A and B and would skew those averages (issue 1).

## 7. quiz5_q5 tagged "heaps" on the Recursion quiz [A04]

- Quiz 5 is "Recursion" (due Nov 13). Heaps aren't covered until Quiz 6 "Heaps and sorting" (due Nov 27).
- The other off-title questions look like normal review: `quiz2_q5` (arrays on Linked lists), `quiz4_q5` (big-o on Hashing).
- **Decision:** keep the label (no editing data). Flag it: either the question is mis-tagged, or students were tested on heaps before it was taught.
- **Impact:** topic analysis only. One question's points shift between "heaps" and "recursion".

## 8. One batch of regrades with the same reason [R01]

- rg001–rg005 were all requested at 2026-11-02 16:00 and regraded at 2026-11-03 16:00, with reason "Partial credit missed on part (b)". They cover midterm q7, q8, q9 and q10.
- That looks like a rubric problem on part (b) of the written questions, fixed only for the students who asked.
- **Decision:** no change (no evidence about who else is affected). Flag to the professor: other students may be owed the same partial credit.
- **Impact:** possibly unfair to students who didn't ask; can't be measured from this data.

## 9. Dropped students have coursework [I06]

s1100 (dropped Oct 12), s1101 (Oct 13), s1102 (Oct 14) have 10–15 responses and 1 submission each, all **before** they dropped [T02 passes].

- **Decision:** exclude completely: no grade (syllabus), and left out of averages and topic analysis.
- **Impact:** none if excluded. If not, they'd show up as missing every later item.

---

## Expected situations (not errors)

### Late work: 19 items [T03]
Penalty = 10% of points possible per day, any part of a day = 1 day, capped at 50%. Applies to quizzes and the midterm too.

| item | late students (days) |
|---|---|
| quiz1 | s1013 (1), s1041 (3) |
| hw1 | s1025 (1), s1034 (3) |
| quiz2 | s1041 (3) |
| quiz3 | **s1004 (4)**: 10/10 becomes 6/10 |
| hw2 | s1002 (1), s1003 (1), **s1004 (1)**, s1008 (3), s1017 (1), s1022 (1) |
| quiz4 | s1009 (2), s1020 (1) |
| hw3 | s1029 (1), s1031 (1), s1034 (1, ungraded), s1035 (2), s1041 (1, ungraded) |

No submission falls within 2 minutes of a deadline, so there are no ambiguous boundary cases.

### Missing work: 9 items, counted as 0 [T04]
s1020 hw1 · s1026 quiz2 · s1039 quiz2 · s1033 quiz3 · s1013 hw2 · **s1044 midterm** · s1005 hw3 · s1022 hw3 · **s1012 quiz5**

- A missing quiz is likely to be that student's dropped quiz (rule 5).
- s1044's missing midterm is 0 on 30% of the grade. They're a clear "needs help" case.
- s1012 has both a missing quiz5 (probably dropped) and an ungraded midterm (issue 4).

### Not due yet at export
quiz6 (due Nov 27) and hw4 (due Dec 4). No submissions exist for either [T05], so they're left out for everyone.

## Checks that passed

No duplicate IDs · every coded column (status, section, category, kind, answer key, multiple-choice answers, topic) holds only allowed values, with no typos, case differences or stray spaces · no orphan rows · every student has one enrollment · status and `dropped_at` agree · question points add up to `points_possible` · every multiple-choice question has a key and every score matches it · no scores out of range · `score` and `graded_at` always both set or both empty · one `submitted_at` per sitting · no partial sittings · no duplicate assignment submissions · no timestamps after the export time · nothing graded before it was submitted · no work before enrolling or after dropping.
