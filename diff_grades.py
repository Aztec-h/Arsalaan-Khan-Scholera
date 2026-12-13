"""Compare two grades files: who moved, and by how much.

Typical use (changing a rule live):
    python grades.py --grades outputs/grades_before.csv
    # edit one line in config.py, e.g. DROP_LOWEST_QUIZ = False
    python grades.py --grades outputs/grades_after.csv
    python diff_grades.py outputs/grades_before.csv outputs/grades_after.csv
"""

import argparse
import csv
from pathlib import Path

COMPARED = ["grade", "quiz_pct", "quiz_dropped", "assignment_pct", "midterm_pct",
            "weight_used_pct", "items_missing", "items_ungraded", "late_penalty_points"]


def load(path: Path) -> dict:
    with open(path, newline="", encoding="utf-8") as f:
        return {r["student_id"]: r for r in csv.DictReader(f)}


def as_float(text: str):
    return float(text) if text else None


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare two grades.csv files.")
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    before, after = load(args.before), load(args.after)

    only_before = sorted(set(before) - set(after))
    only_after = sorted(set(after) - set(before))
    changes = []
    for sid in sorted(set(before) & set(after)):
        b, a = before[sid], after[sid]
        changed_cols = [c for c in COMPARED if b.get(c, "") != a.get(c, "")]
        if changed_cols:
            delta = as_float(a["grade"]) - as_float(b["grade"])
            changes.append((sid, b, a, delta, changed_cols))

    print(f"{len(before)} students before, {len(after)} after")
    if only_before:
        print(f"no longer graded: {', '.join(only_before)}")
    if only_after:
        print(f"newly graded:     {', '.join(f'{s} ({after[s]['grade']})' for s in only_after)}")
    print(f"{len(changes)} students changed\n")
    if not changes:
        return

    deltas = [c[3] for c in changes]
    print(f"grade change: min {min(deltas):+.2f}, max {max(deltas):+.2f}, "
          f"mean {sum(deltas) / len(deltas):+.2f} (over students who changed)")
    print(f"up: {sum(d > 0 for d in deltas)}, down: {sum(d < 0 for d in deltas)}, "
          f"grade same but details changed: {sum(d == 0 for d in deltas)}\n")

    print(f"{'student':<8} {'before':>7} {'after':>7} {'change':>7}  what changed")
    for sid, b, a, delta, cols in sorted(changes, key=lambda c: (-abs(c[3]), c[0])):
        detail = ", ".join(f"{c} {b.get(c) or '-'} -> {a.get(c) or '-'}"
                           for c in cols if c != "grade")
        print(f"{sid:<8} {b['grade']:>7} {a['grade']:>7} {delta:>+7.2f}  {detail}")


if __name__ == "__main__":
    main()
