"""Check a frozen patrol sweep against its planned scope."""

import argparse
import json
from pathlib import Path
import sys

OUTCOMES = {"checked", "excluded", "unreadable"}

def text_field(value):
    return isinstance(value, str) and bool(value.strip())

def check(sweep):
    """Check coverage of one frozen patrol sweep without contacting its host."""
    if not isinstance(sweep, dict) or not text_field(sweep.get("round")):
        raise ValueError("round must be a nonempty string")
    planned = sweep.get("planned")
    observations = sweep.get("observations")
    if not isinstance(planned, list) or not all(text_field(key) for key in planned):
        raise ValueError("planned must be a list of nonempty registered IDs")
    if len(set(planned)) != len(planned):
        raise ValueError("planned contains duplicate registered IDs")
    if not isinstance(observations, list):
        raise ValueError("observations must be a list")
    expected = set(planned)
    accepted = {}
    invalid = []
    repeats = []
    encountered = set()
    for row in observations:
        if not isinstance(row, dict) or not text_field(row.get("id")):
            invalid.append({"reason": "missing_id"})
            continue
        key = row["id"]
        if key in encountered:
            repeats.append(key)
            continue
        encountered.add(key)
        if key not in expected:
            invalid.append({"id": key, "reason": "outside_plan"})
        elif row.get("round") != sweep["round"]:
            invalid.append({"id": key, "reason": "wrong_round"})
        elif not text_field(row.get("outcome")) or row["outcome"] not in OUTCOMES:
            invalid.append({"id": key, "reason": "invalid_outcome"})
        elif not text_field(row.get("evidence")):
            invalid.append({"id": key, "reason": "missing_evidence"})
        elif row["outcome"] != "checked" and not text_field(row.get("reason")):
            invalid.append({"id": key, "reason": "missing_reason"})
        else:
            accepted[key] = row["outcome"]
    missing = [key for key in planned if key not in accepted]
    accounted = not (missing or invalid or repeats)
    unreadable = [key for key in planned if accepted.get(key) == "unreadable"]
    return {
        "round": sweep["round"], "planned_count": len(planned),
        "checked": [key for key in planned if accepted.get(key) == "checked"],
        "excluded": [key for key in planned if accepted.get(key) == "excluded"],
        "unreadable": unreadable, "missing": missing, "invalid": invalid,
        "duplicate_observations": repeats, "scope_accounted_for": accounted,
        "eligible_targets_checked": accounted and not unreadable,
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path)
    args = parser.parse_args()
    try:
        result = check(json.loads(args.snapshot.read_text(encoding="utf-8-sig")))
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["eligible_targets_checked"] else 1

if __name__ == "__main__":
    sys.exit(main())
