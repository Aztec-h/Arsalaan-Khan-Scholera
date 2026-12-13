"""Tests for the grade pipeline. Run: pytest

Three kinds of test:
1. Agreement: the SQL pipeline and the independent Python recompute give the
   same grade and the same item status for every student, under the real
   settings AND under every switch flipped (so the switches are tested too).
2. Invariants: things that must be true for any data, e.g. grades between
   0 and 100, at most one dropped quiz, an ungraded item never counts.
3. Known answers: grades traced by hand from the raw rows.
"""

import pytest

import config
import grades
from checks import recompute


def run_sql():
    """Run the SQL pipeline in memory; return (grades by student, ledger rows)."""
    con = grades.connect()
    grades.build(con)

    def rows(sql):
        cur = con.execute(sql)
        cols = [d[0] for d in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

    by_student = {g["student_id"]: g for g in rows("SELECT * FROM grades")}
    ledger = rows("SELECT * FROM ledger")
    return by_student, ledger


@pytest.fixture
def sql():
    return run_sql()


# --- 1. Agreement --------------------------------------------------------

SCENARIOS = {
    "real settings": {},
    "keep test accounts": {"EXCLUDE_TEST_ACCOUNTS": False},
    "sum every response row": {"USE_LATEST_RESPONSE_ONLY": False},
    "ungraded counted as 0": {"TREAT_UNGRADED_AS_ZERO": True},
    "quiz3_q4 key = C": {"ANSWER_KEY_OVERRIDES": {"quiz3_q4": "C"}},
    "no quiz drop": {"DROP_LOWEST_QUIZ": False},
    "drop needs 5 quizzes": {"MIN_QUIZZES_FOR_DROP": 5},
    "penalty 5%/day": {"LATE_PENALTY_PER_DAY": 0.05},
    "cap 20%": {"LATE_PENALTY_CAP": 0.20},
    "no floor at 0": {"FLOOR_SCORE_AT_ZERO": False},
    "equal weights": {"WEIGHTS": {"quiz": 1 / 3, "assignment": 1 / 3, "midterm": 1 / 3}},
}


@pytest.mark.parametrize("settings", SCENARIOS.values(), ids=SCENARIOS.keys())
def test_sql_and_recompute_agree(monkeypatch, settings):
    for name, value in settings.items():
        monkeypatch.setattr(config, name, value)
    sql_grades, ledger = run_sql()
    py_grades, py_items = recompute.compute()

    assert set(sql_grades) == set(py_grades)
    for sid, g in sql_grades.items():
        assert g["grade"] * 100 == pytest.approx(py_grades[sid]["grade"], abs=1e-6), sid
        for cat, col in [("quiz", "quiz_score"), ("assignment", "assignment_score"),
                         ("midterm", "midterm_score")]:
            if g[col] is None:
                assert py_grades[sid][cat] is None, (sid, cat)
            else:
                assert g[col] * 100 == pytest.approx(py_grades[sid][cat], abs=1e-6), (sid, cat)

    assert len(ledger) == len(py_items)
    for row in ledger:
        status, pts = py_items[(row["student_id"], row["assessment_id"])]
        assert row["status"] == status, row
        assert (row["final_points"] is None) == (pts is None), row
        if pts is not None:
            assert row["final_points"] == pytest.approx(pts), row


def test_comparison_catches_a_planted_error(monkeypatch, sql):
    """The agreement test is only worth something if it can fail: change a
    rule in the recompute alone and the grades must disagree."""
    sql_grades, _ = sql
    monkeypatch.setattr(config, "LATE_PENALTY_PER_DAY", 0.20)
    py_grades, _ = recompute.compute()
    differ = [s for s in sql_grades
              if abs(sql_grades[s]["grade"] * 100 - py_grades[s]["grade"]) > 0.01]
    assert differ, "a different late penalty should change someone's grade"


# --- 2. Invariants -------------------------------------------------------

def test_one_grade_per_active_student_and_nobody_else(sql):
    con = grades.connect()
    active = {r[0] for r in con.execute(
        "SELECT student_id FROM enrollments WHERE status = 'active'").fetchall()}
    dropped = {r[0] for r in con.execute(
        "SELECT student_id FROM enrollments WHERE status = 'dropped'").fetchall()}
    graded = set(sql[0])
    assert graded == active - set(config.TEST_ACCOUNT_IDS)
    assert not graded & dropped
    assert not graded & set(config.TEST_ACCOUNT_IDS)


def test_ledger_is_every_student_times_every_item_once(sql):
    by_student, ledger = sql
    keys = [(r["student_id"], r["assessment_id"]) for r in ledger]
    assert len(keys) == len(set(keys))
    n_items = grades.connect().execute("SELECT count(*) FROM assessments").fetchone()[0]
    assert len(keys) == len(by_student) * n_items


def test_grades_and_categories_between_0_and_100(sql):
    for g in sql[0].values():
        assert 0 <= g["grade"] <= 1
        for col in ("quiz_score", "assignment_score", "midterm_score"):
            assert g[col] is None or 0 <= g[col] <= 1


def test_weights_used_match_categories_present(sql):
    for g in sql[0].values():
        present = [cat for cat, col in [("quiz", "quiz_score"), ("assignment", "assignment_score"),
                                        ("midterm", "midterm_score")] if g[col] is not None]
        assert g["weight_used"] == pytest.approx(sum(config.WEIGHTS[c] for c in present))


def test_only_graded_or_missing_items_count(sql):
    for r in sql[1]:
        if r["status"] in ("ungraded", "not_due"):
            assert not r["counts"] and r["final_points"] is None, r
        if r["counts"]:
            assert r["final_points"] is not None, r
        if r["status"] == "missing" and r["counts"]:
            assert r["final_points"] == 0, r


def test_late_penalty_capped_and_score_not_negative(sql):
    for r in sql[1]:
        assert r["penalty"] <= config.LATE_PENALTY_CAP * r["points_possible"] + 1e-9, r
        if r["days_late"] == 0:
            assert r["penalty"] == 0, r
        if r["score_after_penalty"] is not None:
            assert r["score_after_penalty"] >= 0, r


def test_at_most_one_quiz_dropped_and_it_is_the_lowest(sql):
    by_student = {}
    for r in sql[1]:
        by_student.setdefault(r["student_id"], []).append(r)
    for sid, rows in by_student.items():
        dropped = [r for r in rows if r["dropped"]]
        assert len(dropped) <= config.QUIZZES_TO_DROP, sid
        assert all(r["category"] == "quiz" for r in dropped), sid
        eligible = [r for r in rows if r["category"] == "quiz" and r["status"] in ("graded", "missing")]
        if len(eligible) >= config.MIN_QUIZZES_FOR_DROP:
            assert len(dropped) == 1, sid
            pct = lambda r: (r["score_after_penalty"] or 0) / r["points_possible"]
            assert pct(dropped[0]) == min(pct(r) for r in eligible), sid
        else:
            assert not dropped, sid


def test_items_not_due_yet_are_left_out(sql):
    for r in sql[1]:
        if r["assessment_id"] in ("quiz6", "hw4"):
            assert r["status"] == "not_due" and not r["counts"], r


# --- 3. Known answers (traced by hand from the raw rows) -----------------

@pytest.mark.parametrize("student, expected", [
    ("s1004", 73.27),  # quiz3 4 days late (10 -> 6) and dropped; hw2 1 day late; regrade rg006
    ("s1012", 72.71),  # quiz5 missing -> 0 -> dropped; midterm ungraded -> weights / 0.70
    ("s1001", 90.38),  # midterm ungraded -> weights / 0.70
    ("s1044", 66.13),  # midterm missing -> 0 on 30% of the grade
])
def test_hand_traced_grades(sql, student, expected):
    assert round(sql[0][student]["grade"] * 100, 2) == expected


def test_audit_lists_match_statuses(sql):
    """The audit listed missing and ungraded work before the pipeline existed."""
    got = {(r["student_id"], r["assessment_id"], r["status"]) for r in sql[1]
           if r["status"] in ("missing", "ungraded")}
    missing = {("s1020", "hw1"), ("s1026", "quiz2"), ("s1039", "quiz2"), ("s1033", "quiz3"),
               ("s1013", "hw2"), ("s1044", "midterm"), ("s1005", "hw3"), ("s1022", "hw3"),
               ("s1012", "quiz5")}
    ungraded = ({(s, "midterm") for s in ("s1001", "s1009", "s1012", "s1027", "s1028")}
                | {(s, "hw3") for s in ("s1013", "s1018", "s1019", "s1024", "s1034", "s1040", "s1041")})
    assert got == {(s, a, "missing") for s, a in missing} | {(s, a, "ungraded") for s, a in ungraded}
