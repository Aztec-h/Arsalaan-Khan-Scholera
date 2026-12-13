# How three grades were calculated

Grades are as of **November 20, 2026, 12:00 UTC**. Each explanation is written to the student. Every number comes from `grades.csv` and `outputs/item_ledger.csv` (one row per student per item, with a note on anything unusual).

How a grade is built, in one line: **each category is points earned ÷ points possible, then quizzes count 30%, assignments 40%, the midterm 30%.** Your lowest quiz is dropped. Quiz 6 and Assignment 4 aren't due yet, so they're not in anyone's grade.

---

## s1004: 73.27

**Why it's that number:** solid work overall, but two late submissions cost you about 2.8 points.

| Category | What counts | Score | Weight |
|---|---|---|---|
| Quizzes | Quiz 1, 2, 4, 5: 8 + 8 + 8 + 8 = 32 / 40 (Quiz 3 dropped) | 80.00% | 30% |
| Assignments | 69 + 54 + 80 = 203 / 300 | 67.67% | 40% |
| Midterm | 37 / 50 | 74.00% | 30% |

0.30 × 80.00 + 0.40 × 67.67 + 0.30 × 74.00 = **73.27**

**What happened along the way:**
- **Quiz 3 was 4 days late.** It was due Oct 9 at 23:59 and submitted Oct 13 at 02:34. Each day late takes off 10% of the points, and any part of a day counts as a full day, so 10/10 became 6/10. That made it your lowest quiz, so it's the one dropped.
- **Assignment 2 was 1 day late.** It was due Oct 16 at 23:59 and submitted Oct 17 at 06:44. Under 7 hours late still counts as one day, so 64 became 54.
- **Your midterm regrade is included.** Question 7 went from 4 to 5 (regrade rg006). It's counted once, as 5.

**What lateness cost:** submitted on time, you'd have 85% on quizzes (a different 8/10 quiz would be dropped) and 71% on assignments, for a grade of **76.10**. The two late submissions cost you **2.83 points**.

**Nothing is pending.** Everything you've submitted is graded.

---

## s1012: 72.71 (will change soon)

**Why it's that number:** your midterm hasn't been fully graded yet, so for now your grade is based on quizzes and assignments only.

| Category | What counts | Score | Weight now |
|---|---|---|---|
| Quizzes | Quiz 1, 2, 3, 4: 6 + 8 + 6 + 10 = 30 / 40 (Quiz 5 dropped) | 75.00% | 30 of 70 → 42.9% |
| Assignments | 76 + 69 + 68 = 213 / 300 | 71.00% | 40 of 70 → 57.1% |
| Midterm | not counted yet | — | — |

(0.30 × 75 + 0.40 × 71) ÷ 0.70 = **72.71**

**What happened along the way:**
- **Your midterm isn't in your grade yet.** Question 9 (a written recursion question) hasn't been graded. The rule is that if any part of an item isn't graded, the whole item waits. It isn't counted as 0. Until then, the quiz and assignment weights are scaled up so they add to 100%.
- **Quiz 5 wasn't submitted, so it counts as 0.** That made it your lowest quiz, so it's the one dropped, and right now it isn't hurting your grade. But it means you've **used your drop**: Quiz 6 will count in full.

**What happens next:** on the other 9 midterm questions you have 38 / 45. Once question 9 is graded, your grade will be **between 73.70 (0 on question 9) and 76.70 (full marks)**. It goes up either way.

One question on Quiz 3 (question 4) is being checked by your professor. If its answer key changes, your grade will be recalculated.

---

## s1007: 87.27

**Why it's that number:** strong, on-time work across the board. Nothing late, missing or waiting.

| Category | What counts | Score | Weight |
|---|---|---|---|
| Quizzes | Quiz 1, 2, 4, 5: 10 + 8 + 8 + 6 = 32 / 40 (Quiz 3 dropped) | 80.00% | 30% |
| Assignments | 100 + 81 + 100 = 281 / 300 | 93.67% | 40% |
| Midterm | 43 / 50 | 86.00% | 30% |

0.30 × 80.00 + 0.40 × 93.67 + 0.30 × 86.00 = **87.27**

**What happened along the way:**
- **Quiz 3 and Quiz 5 tied for lowest at 6/10.** Only one quiz is dropped, so we dropped the earlier one (Quiz 3). Your grade is the same whichever one is dropped.
- **Assignments are your strongest area.** Two of your three are 100/100.

**Nothing is pending.** Everything you've submitted is graded.

One question on Quiz 3 (question 4) is being checked by your professor. If its answer key changes, your grade will be recalculated.

---

### How these were checked

Each grade was traced by hand from the raw rows above, and matches a second, independent calculation (`checks/recompute.py`) and the automated tests (`pytest`).

The "what lateness cost" and "between 73.70 and 76.70" figures come from recalculating with the same rules and one input changed. The data itself was not edited.
