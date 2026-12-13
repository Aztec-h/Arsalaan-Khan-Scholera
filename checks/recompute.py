"""Second, independent calculation of every grade, in plain Python.

Shares no code with grades.py or sql/: it reads the CSV files in data/ (not
the DuckDB file) and applies the syllabus rules with ordinary loops. Only the
settings in config.py are shared, because they are inputs, not logic.

One deliberate difference in method: for regrades it does NOT pick the newest
response row (what the SQL does). It takes each answer's first row and then
applies the regrades log. The two methods only agree if the data is
consistent, so agreement also re-proves DATA_ISSUES #2.

Run:  python checks/recompute.py
      Compares against grades.csv and outputs/item_ledger.csv; exit code 1 on
      any mismatch.
"""

import csv
import math
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import config  # noqa: E402

DATA = config.ROOT / "data"
TOLERANCE = 0.01  # percentage points


def read(name):
    with open(DATA / f"{name}.csv", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def when(text):
    return datetime.fromisoformat(text) if text else None


def num(text):
    return float(text) if text not in ("", None) else None


def compute():
    """Return (grades, items).

    grades: {student_id: {"grade", "quiz", "assignment", "midterm"}} as 0-100
            (a category is None if nothing counts).
    items:  {(student_id, assessment_id): (status, final_points or None)}
    """
    export = datetime.fromisoformat(config.EXPORT_TIME)

    # --- Who gets a grade -------------------------------------------------
    roster = [
        e["student_id"] for e in read("enrollments")
        if e["course_id"] == config.COURSE_ID
        and e["status"] == "active"
        and not (config.EXCLUDE_TEST_ACCOUNTS and e["student_id"] in config.TEST_ACCOUNT_IDS)
    ]
    assessments = {a["assessment_id"]: a for a in read("assessments")}
    questions = {q["question_id"]: q for q in read("questions")}

    # --- Rule 1, quizzes + midterm: score each answer ---------------------
    # Group every response row by (student, question).
    rows = defaultdict(list)
    for r in read("responses"):
        if when(r["submitted_at"]) <= export:
            rows[(r["student_id"], r["question_id"])].append(r)

    regrades = {}
    for g in read("regrades"):
        if when(g["regraded_at"]) <= export:
            key = (g["student_id"], g["question_id"])
            if key not in regrades or when(g["regraded_at"]) > when(regrades[key]["regraded_at"]):
                regrades[key] = g

    def graded_score(r):
        """Score of one row, or None if not graded by the export time."""
        if r["graded_at"] and when(r["graded_at"]) <= export:
            return num(r["score"])
        return None

    def rekey(question_id, answer, score):
        new_key = config.ANSWER_KEY_OVERRIDES.get(question_id)
        if new_key is None or score is None:
            return score
        return num(questions[question_id]["points"]) if answer == new_key else 0.0

    # answers[(student, assessment)] = list of scores (None = ungraded)
    answers = defaultdict(list)
    submitted = {}
    for (sid, qid), rs in rows.items():
        aid = questions[qid]["assessment_id"]
        submitted[(sid, aid)] = max(when(r["submitted_at"]) for r in rs)
        if config.USE_LATEST_RESPONSE_ONLY:
            first = min(rs, key=lambda r: r["response_id"])
            score = graded_score(first)
            if (sid, qid) in regrades and score is not None:
                score = num(regrades[(sid, qid)]["new_score"])
            answers[(sid, aid)].append(rekey(qid, first["answer"], score))
        else:  # naive: every row counts
            for r in rs:
                answers[(sid, aid)].append(rekey(qid, r["answer"], graded_score(r)))

    raw = {}
    for key, scores in answers.items():
        if config.TREAT_UNGRADED_AS_ZERO:
            raw[key] = sum(s or 0.0 for s in scores)
        else:
            raw[key] = None if any(s is None for s in scores) else sum(scores)

    # --- Rule 1, assignments: graded as a whole ---------------------------
    latest_sub = {}
    for s in read("assignment_submissions"):
        if when(s["submitted_at"]) > export:
            continue
        key = (s["student_id"], s["assessment_id"])
        if key not in latest_sub or when(s["submitted_at"]) > when(latest_sub[key]["submitted_at"]):
            latest_sub[key] = s
    for key, s in latest_sub.items():
        submitted[key] = when(s["submitted_at"])
        raw[key] = graded_score(s)
        if raw[key] is None and config.TREAT_UNGRADED_AS_ZERO:
            raw[key] = 0.0

    # --- Rules 2-4 for every student x item ------------------------------
    items = {}
    points = {}  # points that count before the quiz drop
    for sid in roster:
        for aid, a in assessments.items():
            possible = num(a["points_possible"])
            due = when(a["due_at"])
            key = (sid, aid)
            if key not in submitted:
                if due <= export:
                    status, pts = "missing", 0.0          # rule 3
                else:
                    status, pts = "not_due", None
            elif raw[key] is None:
                status, pts = "ungraded", None            # rule 4
            else:
                late_seconds = (submitted[key] - due).total_seconds()
                days = math.ceil(late_seconds / 86400) if late_seconds > 0 else 0
                penalty = min(days * config.LATE_PENALTY_PER_DAY, config.LATE_PENALTY_CAP) * possible
                pts = raw[key] - penalty                  # rule 2
                if config.FLOOR_SCORE_AT_ZERO:
                    pts = max(pts, 0.0)
                status = "graded"
            items[key] = [status, pts]
            if pts is not None:
                points[key] = pts

    # --- Rule 5: drop the lowest quiz -------------------------------------
    if config.DROP_LOWEST_QUIZ:
        for sid in roster:
            quizzes = [aid for aid, a in assessments.items()
                       if a["category"] == "quiz" and (sid, aid) in points]
            if len(quizzes) >= config.MIN_QUIZZES_FOR_DROP and len(quizzes) > config.QUIZZES_TO_DROP:
                by_pct = sorted(quizzes, key=lambda aid: points[(sid, aid)]
                                / num(assessments[aid]["points_possible"]))
                for aid in by_pct[:config.QUIZZES_TO_DROP]:
                    del points[(sid, aid)]
                    items[(sid, aid)][1] = None  # no longer counts

    # --- Rules 6 and 7 ----------------------------------------------------
    grades = {}
    for sid in roster:
        earned, possible = defaultdict(float), defaultdict(float)
        for (s, aid), pts in points.items():
            if s == sid:
                cat = assessments[aid]["category"]
                earned[cat] += pts
                possible[cat] += num(assessments[aid]["points_possible"])
        cats = {c: (earned[c] / possible[c] if possible[c] else None) for c in config.WEIGHTS}
        used = {c: w for c, w in config.WEIGHTS.items() if cats[c] is not None}
        grade = sum(cats[c] * w for c, w in used.items()) / sum(used.values())
        grades[sid] = {"grade": grade * 100,
                       **{c: (v * 100 if v is not None else None) for c, v in cats.items()}}

    return grades, {k: tuple(v) for k, v in items.items()}


def close(a, b):
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) <= TOLERANCE


def compare_with_files():
    """Compare compute() with grades.csv and outputs/item_ledger.csv."""
    grades, items = compute()
    problems = []

    with open(config.GRADES_CSV, newline="", encoding="utf-8") as f:
        sql_grades = {r["student_id"]: r for r in csv.DictReader(f)}
    if set(sql_grades) != set(grades):
        problems.append(f"different students: only SQL {set(sql_grades) - set(grades)}, "
                        f"only recompute {set(grades) - set(sql_grades)}")
    for sid in sorted(set(sql_grades) & set(grades)):
        mine, theirs = grades[sid], sql_grades[sid]
        for col, file_col in [("grade", "grade"), ("quiz", "quiz_pct"),
                              ("assignment", "assignment_pct"), ("midterm", "midterm_pct")]:
            if not close(mine[col], num(theirs[file_col])):
                problems.append(f"{sid} {col}: recompute {mine[col]} vs grades.csv {theirs[file_col]}")

    with open(config.OUTPUT_DIR / "item_ledger.csv", newline="", encoding="utf-8") as f:
        ledger = {(r["student_id"], r["assessment_id"]): r for r in csv.DictReader(f)}
    if set(ledger) != set(items):
        problems.append(f"ledger has {len(ledger)} rows, recompute has {len(items)}")
    for key in sorted(set(ledger) & set(items)):
        status, pts = items[key]
        row = ledger[key]
        if status != row["status"] or not close(pts, num(row["final_points"])):
            problems.append(f"{key}: recompute {status} {pts} vs ledger {row['status']} {row['final_points']}")

    return grades, items, problems


def main():
    grades, items, problems = compare_with_files()
    print(f"recomputed {len(grades)} grades and {len(items)} items")
    if problems:
        print(f"MISMATCH ({len(problems)}):")
        for p in problems:
            print("  " + p)
        sys.exit(1)
    print(f"all match grades.csv and item_ledger.csv (within {TOLERANCE} points)")


if __name__ == "__main__":
    main()
