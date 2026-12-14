# Report: making the CS 115 gradebook explain itself

**Demo video (4:57):** https://youtu.be/5iexAVBis2U

Grades are as of the export, **2026-11-20 12:00 UTC**: 47 students (active enrollments, minus 2 test accounts and 3 dropped students). Class average **76.03**. 12 grades are provisional because some work isn't graded yet.

## How to run

```
pip install -r requirements.txt
python audit/run_audit.py      # 32 data checks: what's wrong with the data, with row evidence
python grades.py               # grades.csv + outputs/item_ledger.csv (one row per student x item)
python checks/recompute.py     # independent recompute: must match every grade and item
pytest                         # 25 tests
python checks/impact.py        # how much each data decision moves the grades
python reports.py              # evidence tables for the student and professor pages
```

**How the data flows.** Question scores (latest row, so regrades apply) are summed per item (rule 1), then penalised for lateness (rule 2). Every student × item pair gets exactly one status: graded, **missing** (0, rule 3), **ungraded** (left out, rule 4) or not due. Then the lowest quiz is dropped (5), category = points ÷ possible (6), and the weighted grade is divided by the weights present (7). One file per rule in `sql/`; every setting and data decision in `config.py`. `outputs/item_ledger.csv` shows every step with a plain-English note, so any grade can be rebuilt by hand.

## Data problems found

The data was not edited. Each decision is handled in code, and where it's a choice, it's a switch in `config.py`. "Impact" comes from rerunning the whole pipeline with that switch flipped (`outputs/impact.md`). Evidence and row IDs are in `DATA_ISSUES.md`.

| # | Problem | Decision | How it changes the numbers |
|---|---|---|---|
| 1 | Two staff test accounts (s9001, s9002) enrolled as active students | Exclude | Left in: they rank **#1 and #2**, push 2 real students out of a top 10, and lift the class average 76.03 → 76.90 |
| 2 | Regrades stored as a **second response row** (6 answers) | Use the latest row (rule 1); cross-checked against the regrade log | Summing rows: 5 grades too high, by up to **+2.40**. The 6th (s1028) is hidden only because their midterm is ungraded |
| 3 | quiz3_q4 answer key (B) very likely wrong: 78% chose C, the stronger students chose C, both test accounts chose C | Grade as recorded; flag to the professor (only they can change a key) | Key = C: **32 grades** change (27 up, 5 down, up to ±2.14). Not 46, because rule 5 reshuffles dropped quizzes |
| 4 | midterm_q9 never graded for 5 students (4 weeks) | Rule 4: midterm left out, weights rescaled to 70 | Counting the blank as 0 instead moves all 5 (−7.50 to **+0.99**, so not even in one direction) |
| 5 | Assignment 3 not graded for 7 students (2 weeks) | Rule 4: left out | Counting it as 0 would cut all 7 grades by 5.60 to **11.53** |
| 6 | Section C has only 3 students | Not reported on its own | Privacy, not grades |
| 7 | quiz5_q5 tagged "heaps" on the Recursion quiz, before heaps are taught | Keep the tag, flag it | Topic reporting only |
| 8 | 5 regrades at the same moment, same reason ("part (b)"), across 4 questions | Flag: likely a rubric issue | 124 graded answers to those questions got less than full marks; some may be owed a point |
| 9 | Dropped students have coursework | Exclude (syllabus) | None once excluded |

Expected, not errors: 19 late items, 9 missing items, and quiz6/hw4 not due yet. 21 of the 32 audit checks passed clean, which is also evidence (e.g. every multiple-choice score matches its key; every sitting is complete).

## How I checked the grades

1. **The audit came first** (`audit/`). It produced independent lists of late, missing and ungraded work *before* any grade code existed. The pipeline's statuses must equal those lists, and they do (a test).
2. **A second calculation** (`checks/recompute.py`) in plain Python. It reads the CSVs, not the database, shares no code, and handles regrades a different way (first row plus the regrade log, instead of the newest row). It matches all **47 grades and all 517 items**.
3. **Agreement under 11 settings.** The two calculations also agree with every switch flipped (no drop, other penalties, equal weights, each data decision). So the live rule change and the impact numbers are verified, not just the defaults.
4. **One test plants an error** (a different penalty in the recompute only) and checks that the comparison catches it. A check that can't fail proves nothing.
5. **Invariants** for any data: grades 0–100; one ledger row per student × item; at most one dropped quiz, and it's the lowest; ungraded and not-due items never count; penalties ≤ 50%; no dropped or test students graded.
6. **Hand traces** from raw rows: s1004 (73.27), s1012 (72.71), s1001 (90.38), s1044 (66.13). Each covers a different mix of rules.

## Decisions and assumptions

- **"Most recent score"** = the latest graded row. This is proven against the regrade log, not assumed.
- **A score can't go below 0** after a penalty. The 50% cap means this never triggers.
- **Lowest-quiz ties:** drop the earlier quiz. The grade is identical either way.
- **A missing quiz can be the dropped quiz.** Rule 3 runs before rule 5. It applies to 4 students.
- **Defensive rules that never trigger here** (the audit shows none): duplicate submissions → latest counts; work graded after the export → ungraded.
- **Definitions** (README: "pick one, write it down"), all in `config.py`: *struggling topic* = class earned < 70% of its points; *student topic level* = "not yet" < 50%, "shaky" 50–74%, "solid" ≥ 75% (min. 2 questions); *needs help* = priority if grade < 60 or missed the midterm, check in if grade < 70 or an assignment is missing. Topic evidence uses raw scores (it measures understanding, not the grade) and leaves out quiz3_q4 while it's under review.

## What I left out, on purpose

- **No ranked list and no top 10** (`reply_to_professor.md`). Posting it would breach FERPA, and today it would have been wrong: the test accounts were #1 and #2, and 12 grades are provisional. I offered a postable distribution, opt-in recognition, and the private needs-help list.
- **No names in any page.** Student IDs only, because the repo is public. No class comparisons or rank on the student page (s1018 is 46th of 47, which helps nobody).
- **No section C average.** n = 3.
- **No "your grade would go up if the key changes"** on student pages until the professor decides. Students are only told a question is being checked.
- **I didn't change the answer key or fill in grades.** Those are the professor's calls. The switches show what each would do.

## What I'd do next

- Rerun once midterm_q9 and Assignment 3 are graded. The 12 provisional grades will settle.
- Ask the professor about quiz3_q4 and part (b) of the written midterm questions, then flip the switches.
- Turn the audit into a check that runs on every new export before grades are published.

## Where the AI got it wrong (and how I noticed)

- **The answer-key impact.** The AI's estimate was "about ±1.5, no change where quiz 3 was dropped". Rerunning the pipeline showed −2.14 to +2.14, and some dropped-quiz students *do* change, because the drop moves to another quiz. That's why every decision is a switch, not a hand estimate.
- **Smaller numbers:** first drafts had test-account grades as "97–99%", quiz3_q4 counts that included test and dropped accounts, and "9 of 47 points" on the student page (the ledger says 7). Every number was rerun with a query before it went in.
