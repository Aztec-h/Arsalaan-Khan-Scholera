# Plan

Goal: grades we can defend, and **show** we checked them. Every number in any deliverable must come from a query or file in this repo.

## Tech stack

| Piece | Choice | Why |
|---|---|---|
| Environment | Python 3.12 + `venv` | One dependency; matches the README's `pip install` setup |
| Engine | DuckDB (SQL) | Data ships as `.duckdb`; SQL steps are easy for reviewers to read and trace |
| Glue | Python | Runs the SQL steps in order, writes outputs |
| Rule settings | `config.py` | Weights, penalty, cap, drop-lowest, export time in one place → live rule change = one-line edit |
| Checks | `pytest` + independent recompute | Proves the grades, not just produces them |

`requirements.txt`: `duckdb`, `pytest`.

## Repo layout

```
config.py                    # all syllabus parameters
grades.py                    # runs sql/ steps in order → outputs/
reports.py                   # evidence tables for the student + professor pages → outputs/
sql/
  00_base.sql                # roster, student x item grid, newest response row, as-of filters
  01_item_scores.sql         # rule 1: sum question scores per item
  02_late_penalty.sql        # rule 2
  03_status.sql              # rules 3 + 4: graded / missing / ungraded / not_due
  04_drop_lowest.sql         # rule 5, then the item ledger
  05_category.sql            # rule 6
  06_final.sql               # rule 7
audit/
  audit.sql                  # one query per data check, each labelled
  run_audit.py               # runs them, prints counts + offending rows
checks/
  recompute.py               # second implementation in plain Python (no SQL reuse)
  test_invariants.py         # pytest: agreement under every switch, invariants, hand traces
  impact.py                  # reruns with each decision flipped → outputs/impact.md
diff_grades.py               # compare two grades.csv files (for the live rule change)
outputs/
  item_ledger.csv            # one row per student × item: every step's value
  category_scores.csv
grades.csv                   # final, at repo root as asked
explanations.md
student_view.md
professor_view.md
reply_to_professor.md
DATA_ISSUES.md               # full list: issue, evidence rows, decision, impact
REPORT.md                    # ≤ 2 pages, summarises + links to the above
documents/                   # my working notes
```

### The traceability backbone: `outputs/item_ledger.csv`

One row per (active student, item):

`student_id, assessment_id, category, points_possible, status, raw_score, regrade_applied, submitted_at, due_at, days_late, penalty, score_after_penalty, counts, dropped, final_points, note`

- `status` ∈ `graded`, `missing`, `ungraded`, `not_due`
- `counts` = true only if it goes into the category score
- `note` = plain-English reason (e.g. "dropped as lowest quiz", "3 days late, −3")

From this file alone you can rebuild any grade by hand. `explanations.md` and the student page are written from it.

### `grades.csv` columns

`student_id, section, quiz_pct, quiz_items_counted, quiz_dropped, assignment_pct, assignment_items_counted, midterm_pct, weights_used, grade, items_ungraded, items_missing, late_penalty_points`

## Phases

### 0. Setup (≈15 min)
- `python -m venv .venv`, install requirements, add `.venv/` to `.gitignore` (already there).
- Create the folders above, empty files where useful.
- **Commit:** `Set up project structure`

### 1. Data audit (≈1–1.5 h): **before** writing any grade logic
Run one query per check. For each finding record: what, evidence (row IDs), how many rows/students, decision.

**Integrity**
- [ ] Duplicate IDs in every table
- [ ] Orphans: responses/submissions/regrades/enrollments pointing at missing students, questions, assessments
- [ ] Students with no enrollment; enrollments with no student
- [ ] Students enrolled twice / in two sections
- [ ] Dropped students: do they have work? Do `status` and `dropped_at` agree?

**Assessments & questions**
- [ ] Question points sum = `points_possible` per quiz/midterm
- [ ] Every quiz/midterm has questions; assignments have none
- [ ] Topic labels make sense for each quiz (e.g. `quiz5_q5` "heaps")
- [ ] Missing or odd `answer_key`

**Responses**
- [ ] Duplicate answers (same student + question)
- [ ] One sitting = one `submitted_at` per student per item?
- [ ] Partial sittings (student answered some questions, not all)
- [ ] `score` without `graded_at` or the other way round
- [ ] `score` < 0 or > question `points`
- [ ] Multiple-choice: `score` agrees with `answer = answer_key`?
- [ ] `graded_at` before `submitted_at`; graded or submitted after the export time
- [ ] Submissions for items not due yet

**Assignment submissions**
- [ ] Duplicate submissions per student + item: which counts?
- [ ] Score out of range; score/graded_at mismatch
- [ ] Late submissions: distribution, anything absurdly late

**Regrades**
- [ ] `old_score` matches `responses.score`?
- [ ] Is `new_score` already in `responses`, or not applied?
- [ ] Multiple regrades for the same question → latest by `regraded_at`
- [ ] `regraded_at` after the export time; regrade for a response that doesn't exist

**Output:** `DATA_ISSUES.md` table + `audit/` queries.
**Commit:** `Data audit: findings and evidence queries`

### 2. Decisions (≈15 min)
For every open question in `INIT_READ.md` and every audit finding: write the decision and the reason in `DATA_ISSUES.md`. Code follows decisions, not the other way round.
**Commit:** `Record handling decisions for data issues`

### 3. Grade pipeline (≈1.5 h)
- One SQL file per rule, run in order by `grades.py`; each creates a view/table.
- Every parameter read from `config.py`.
- Writes `item_ledger.csv`, `category_scores.csv`, `grades.csv`.
- Make each data-issue decision a **toggle** in config where possible (e.g. `APPLY_REGRADES = True`) → lets us measure the impact of each decision.
- **Commits:** one per rule or small group of rules.

### 4. Verification (≈45 min)
- [ ] `checks/recompute.py`: rewrite the calculation in plain Python from the CSVs, no shared code. All grades match to 0.01.
- [ ] `test_invariants.py`:
    - every active student has exactly one grade; no dropped student appears
    - 0 ≤ every pct ≤ 100
    - weights used sum to 100%
    - at most 1 quiz dropped per student, only when ≥ 2 counted
    - no `not_due` or `ungraded` item has `counts = true`
    - no penalty > 50% of points possible; no score < 0
    - ledger rows = active students × items
- [ ] Hand-trace s1004, s1012, s1007 from raw rows → must match `grades.csv`.
- [ ] Impact table: run with each toggle flipped → how many students move, max change. Goes into `DATA_ISSUES.md` / REPORT.
- [ ] Log anything the AI got wrong (needed for the video).
- **Commit:** `Add independent recompute and invariant tests`

### 5. Pages (≈1 h)
- **`explanations.md`**: per student: final grade → three category scores → anything unusual (late, dropped quiz, regrade, missing, ungraded) in plain words.
- **`student_view.md` (s1018)**: weak topics with evidence (question IDs, scores); what's waiting to be graded; what's coming up (quiz6 Nov 27, hw4 Dec 4). Encouraging tone, no class comparisons or other students' data.
- **`professor_view.md`**: topic performance (% of points earned per topic, quiz + midterm); course problems (mislabelled topics, keys that look wrong, questions nearly everyone missed); who needs help, with a written definition (e.g. grade < 70% *or* ≥ 2 missing items *or* falling trend).
- **`reply_to_professor.md`**: decline public named ranking (FERPA), offer alternatives (private feedback, anonymous distribution, opt-in recognition); give section averages (with n per section, and the median).
- **Commit:** per page.

### 6. Report + video prep (≈30 min)
- **`REPORT.md`** (≤ 2 pages): summary; data problems table (issue · evidence · decision · impact); how I checked; decisions and assumptions; what I didn't do / next.
- Video: pick the rule to change live (e.g. drop-lowest off, or the late cap), rehearse `python grades.py` + `python diff_grades.py`.
- **Commit:** `Add report`

## Definition of done

- [ ] `python grades.py` runs from a clean clone after `pip install -r requirements.txt`
- [ ] `pytest` passes; recompute matches
- [ ] Every deliverable file exists with the exact README filename
- [ ] Every number in the Markdown pages can be found in `outputs/` or a query
- [ ] Data unchanged (`git diff data/` empty)
- [ ] Repo public, history intact
