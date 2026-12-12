"""Every grading parameter in one place.

Values come from data/syllabus.md. To change a rule (e.g. for the live demo),
edit it here and rerun `python grades.py`.
"""

from pathlib import Path

# --- Paths ---------------------------------------------------------------
ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "gradebook.duckdb"
OUTPUT_DIR = ROOT / "outputs"
GRADES_CSV = ROOT / "grades.csv"

# --- Course ----------------------------------------------------------------
COURSE_ID = "cs115-f26"

# Grades are calculated as of this moment (UTC). Used for "due date has
# passed" (rule 3) and "graded yet" (rule 4).
EXPORT_TIME = "2026-11-20 12:00:00"

# --- Category weights (syllabus table) ------------------------------------
# Rule 7: if a category has nothing that counts, its weight is left out and
# the rest are scaled up to 100%.
WEIGHTS = {
    "quiz": 0.30,
    "assignment": 0.40,
    "midterm": 0.30,
}

# --- Rule 2: late penalty -------------------------------------------------
# Per day late (any part of a day = a full day), as a fraction of the item's
# points possible, capped at LATE_PENALTY_CAP of points possible.
LATE_PENALTY_PER_DAY = 0.10
LATE_PENALTY_CAP = 0.50
# Assumption (not in syllabus): a score can't go below 0 after the penalty.
FLOOR_SCORE_AT_ZERO = True

# --- Rule 5: drop the lowest quiz -----------------------------------------
DROP_LOWEST_QUIZ = True
MIN_QUIZZES_FOR_DROP = 2  # only drop if the student has at least this many counting quizzes
QUIZZES_TO_DROP = 1

# --- Data-issue decisions -------------------------------------------------
# Filled in after the data audit (Phase 1/2). Each decision becomes a toggle
# here so its impact on grades can be measured by flipping it.
