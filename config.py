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
DROP_LOWEST_QUIZ = False
MIN_QUIZZES_FOR_DROP = 2  # only drop if the student has at least this many counting quizzes
QUIZZES_TO_DROP = 1

# Assumption (not in syllabus): when two quizzes tie for lowest %, drop the
# one due first. The grade is the same either way (all quizzes are worth the
# same points), only which quiz is labelled "dropped" changes.

# --- Data-issue decisions (see DATA_ISSUES.md) ----------------------------
# Each decision is a toggle so its effect on grades can be measured by
# flipping it and rerunning.

# Issue 1: s9001 "Test Student" and s9002 "Sandbox TA" are staff/test
# accounts enrolled as active students. True = no grade for them.
EXCLUDE_TEST_ACCOUNTS = True
TEST_ACCOUNT_IDS = ["s9001", "s9002"]

# Issue 2: six regrades were stored as a second response row instead of
# updating the first. True = keep only the newest row per student+question
# (rule 1: "use the most recent score"). False = add up every row, which is
# what a naive SUM does and over-counts those six students.
USE_LATEST_RESPONSE_ONLY = True

# Issue 3: quiz3_q4's key (B) looks wrong; 78% of students chose C.
# Changing a key is the professor's call, so we grade as recorded.
# To see the effect of a corrected key, set e.g. {"quiz3_q4": "C"}.
ANSWER_KEY_OVERRIDES = {}

# --- Reporting definitions (reports.py; the pages quote its outputs) -----
# The README: "There's no single right definition of struggling or needs
# help. Pick one, write it down." These are those definitions.

# Questions left out of topic evidence while their key is in doubt (#3).
QUESTIONS_UNDER_REVIEW = ["quiz3_q4"]

# Topic level for one student, by share of that topic's points earned.
TOPIC_NOT_YET = 0.50    # below this: "not yet"
TOPIC_SOLID = 0.75      # at or above this: "solid"; in between: "shaky"
TOPIC_MIN_QUESTIONS = 2 # fewer graded questions than this: "too little evidence"

# A topic the class is struggling with: the class earned under this share.
CLASS_STRUGGLING = 0.70

# Needs help (grades are 0-1):
#   priority  - grade below NEEDS_HELP_PRIORITY, or the midterm is missing
#   check in  - grade below NEEDS_HELP_CHECK_IN, or any assignment is missing
NEEDS_HELP_PRIORITY = 0.60
NEEDS_HELP_CHECK_IN = 0.70

# Never report an average over fewer students than this (privacy, #6).
MIN_GROUP_SIZE = 5

# Issues 4 + 5: midterm_q9 (5 students) and hw3 (7 students) are not graded
# yet. Rule 4 says leave the item out. This switch exists only to MEASURE the
# cost of getting that wrong: True = blanks count as 0 (a naive SUM). Keep False.
TREAT_UNGRADED_AS_ZERO = False
