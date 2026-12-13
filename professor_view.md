# CS 115: course check-in for the professor

*As of Thursday, November 20, 2026, 12:00 UTC. 47 students: active enrollments only, with 2 test accounts and 3 dropped students excluded (see "Course setup" below).*

## At a glance

- **Class average 76.03, median 75.93.**
  | Grade | 90–100 | 80–89 | 70–79 | 60–69 | below 60 |
  |---|---|---|---|---|---|
  | Students | 4 | 16 | 12 | 11 | 4 |
- **12 grades are provisional** because some of their work hasn't been graded yet. Finishing that grading is the most useful thing on this page (section 2).
- **One weak topic: recursion.** Trees also looks weak, but that's mostly one question whose answer key is probably wrong.
- **18 students meet the "needs help" definition**, 5 of them priority.

---

## 1. Topics the class is struggling with

*Definition:* a topic is **struggling** if the class earned under **70%** of its points, across all graded quiz and midterm questions on it. Raw scores are used (before late penalties, dropped quizzes included), because this measures understanding, not grades.

| Topic | Questions | Class earned | |
|---|---|---|---|
| **Recursion** | 6 (Quiz 5, midterm) | **60.3%** | **struggling** |
| Trees | 3 (+1 under review) | 77.7% (69.1% with quiz3_q4) | see section 2 |
| Arrays | 4 | 78.3% | |
| Stacks and queues | 5 | 78.7% | |
| Linked lists | 6 | 79.5% | |
| Hashing | 5 | 81.4% | |
| Big-O | 4 | 83.0% | |
| Heaps | 1 | 78.3% | too early to tell (quiz6 covers it) |

**Recursion is the clear one.** Its six questions are six of the seven hardest in the course (the other one is quiz3_q4, below):

| Question | Kind | Class earned |
|---|---|---|
| midterm_q9 | written | 53.7% (37 of 41 graded below full marks) |
| quiz5_q3 | multiple choice | 58.7% |
| midterm_q6 | multiple choice | 60.9% |
| quiz5_q1 | multiple choice | 63.0% |
| quiz5_q2 | multiple choice | 65.2% |
| quiz5_q4 | multiple choice | 67.4% |

It isn't one bad question: it shows up on the midterm (Oct 23) **and** again on Quiz 5 three weeks later, so it didn't resolve on its own. Quiz averages by date say the same thing: 82.6 → 76.0 → 66.1 → 81.7 → **66.5 (Quiz 5, recursion)**.

*Worth knowing:* Quiz 6 (heaps and sorting, Nov 27) and Assignment 4 (binary search tree, Dec 4) are topics usually taught with recursion. A short recursion review before Quiz 6 is probably worth more than anything else on this page.

---

## 2. Things in the course that look wrong

### a) Quiz 3, question 4 (trees): the answer key is very likely wrong
The key says **B**. **78%** of students chose **C**, and only 17% got "full marks", by far the hardest question in the course (the next hardest is 54%). Three independent signals:
- Students who chose C did **better** on the rest of Quiz 3 (6.60 / 8) than those who chose B (5.33 / 8). On a correct key you'd expect the reverse.
- The two staff test accounts, which get nearly everything else right, both chose C.
- It drags Quiz 3's average down to 66.1%, and trees would look like a weak topic (69.1%) when without this question it's 77.7%.

**I haven't changed anything**: that's your call. If the key should be C, **32 grades change** (27 up, 5 down, at most ±2.14 points). It's one setting to rerun (`ANSWER_KEY_OVERRIDES` in `config.py`).

### b) Grading that's overdue (12 grades are provisional)
| What | Students | Waiting since |
|---|---|---|
| Midterm question 9 (recursion, written) never graded | s1001, s1009, s1012, s1027, s1028 | Oct 21–22. Everyone else's midterm was graded Oct 25 |
| Assignment 3 not graded | s1013, s1018, s1019, s1024, s1034, s1040, s1041 | Nov 4–7. Everyone else's was graded within 2–5 days |

Under the syllabus, ungraded work is **left out**, not counted as 0. So these students' grades rest on fewer items and will move once grading is done. Two of them (s1018, s1028) are also on the needs-help list. s1034 and s1041 submitted Assignment 3 a day late, so a penalty will apply when it's graded.

### c) A batch of midterm regrades suggests a rubric problem
Five regrades were requested at the **same moment** (Nov 2, 16:00), across **four different written questions** (q7, q8, q9, q10), all with the same reason: *"Partial credit missed on part (b)"*. Each was raised by one point. 124 graded answers to those four questions got less than full marks, and only these five students asked. If part (b) was graded too harshly, **other students are probably owed the same point**. Worth a second look at part (b) for everyone.

### d) Quiz 5, question 5 is tagged "heaps" on the Recursion quiz
Heaps aren't taught until Quiz 6, two weeks later. Either it's a heaps question asked early, or the topic label is wrong. It affects topic reporting only, not grades.

### e) Course setup (the gradebook itself)
- **Two test accounts are enrolled as active students**: s9001 "Test Student" and s9002 "Sandbox TA" (staff emails). Left in, they'd rank #1 and #2 in the class and raise the averages. They're excluded everywhere here. Worth removing from the roster.
- **Regrades are stored as a second answer row** instead of replacing the first. A plain sum would double-count those 6 answers (up to +2.40 on a grade). I used the latest score, as the syllabus says, and checked it against the regrade log. Worth reporting to whoever maintains the gradebook.

Full evidence for all of these, with row IDs: `DATA_ISSUES.md`.

---

## 3. Who needs help

*Definition (written down so it can be argued with):*
- **Priority:** grade below **60**, **or** the midterm is missing.
- **Check in:** grade below **70**, **or** any assignment is missing.

Students are listed by ID only. Names are in the gradebook, and this page lives in a shared repository.

### Priority (5)
| Student | Grade | Why | Notes |
|---|---|---|---|
| s1010 | 52.30 | grade below 60 | Low across the board: quizzes 45%, assignments 58%, midterm 52% |
| s1018 | 52.90 | grade below 60 | Midterm 30%. Assignment 3 still ungraded (provisional) |
| s1017 | 55.97 | grade below 60 | Assignments 56.7%, midterm 46% |
| s1028 | 59.38 | grade below 60 | Midterm not graded yet (q9), so this grade is quizzes + assignments only (provisional) |
| s1044 | 66.13 | **missed the midterm** | 100% on quizzes, 90% on assignments. The 0 on the midterm is the whole story. Probably a conversation about a make-up, not tutoring |

### Check in (13)
| Student | Grade | Why | Notes |
|---|---|---|---|
| s1042 | 62.50 | grade below 70 | |
| s1041 | 62.90 | grade below 70 | Assignment 3 ungraded; Quiz 1 and 2 late |
| s1021 | 63.07 | grade below 70 | Midterm 52% |
| s1022 | 63.17 | grade below 70; missing Assignment 3 | Assignments 41.7% |
| s1045 | 64.07 | grade below 70 | |
| s1038 | 64.90 | grade below 70 | |
| s1025 | 65.53 | grade below 70 | Midterm 46% |
| s1008 | 68.33 | grade below 70 | Assignment 2 three days late (−30) |
| s1024 | 69.20 | grade below 70 | Assignment 3 ungraded (provisional) |
| s1039 | 69.67 | grade below 70 | Missed Quiz 2 |
| s1013 | 73.95 | missing Assignment 2 | 98% midterm but 42% assignments. Assignment 3 also ungraded |
| s1020 | 74.52 | missing Assignment 1 | |
| s1005 | 80.40 | missing Assignment 3 | 100% quizzes, 92% midterm. A strong student losing points to a missing submission |

**Two different kinds of help.** Most of this list is struggling with the material. But s1044, s1013, s1005 and s1020 do well on tests and are losing points to **missing work**. A reminder or a conversation will likely do more for them than extra teaching.

---

## What's not on this page, on purpose

- **Student names, and any ranking.** Help is decided by a written rule, not by position in the class.
- **Section C on its own.** It has 3 students, so its average would nearly reveal individual grades.
- **The what-if grades for the Quiz 3 key in student-facing pages.** Students are only told that a question is being checked.

## Where these numbers come from
`outputs/topic_summary.csv`, `outputs/question_stats.csv`, `outputs/needs_help.csv`, `outputs/grade_distribution.csv` (from `python reports.py`), plus `grades.csv`, `outputs/item_ledger.csv` and `outputs/impact.md`. The definitions above are settings in `config.py`.
