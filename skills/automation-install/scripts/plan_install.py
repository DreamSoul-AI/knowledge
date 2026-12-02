"""Check a proposed weekly automation schedule without touching the scheduler."""

import argparse
import json
from pathlib import Path


MINUTES_PER_WEEK = 7 * 24 * 60


def required_text(data, key):
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{key} must be a nonempty string")
    return value


def list_field(data, key):
    value = data.get(key)
    if not isinstance(value, list):
        raise ValueError(f"{key} must be a list")
    return value


def keys_field(data, key):
    values = list_field(data, key)
    if any(not isinstance(value, str) or not value.strip() for value in values):
        raise ValueError(f"{key} must contain nonempty strings")
    return set(values)


def number(value, key, lower, upper):
    if type(value) is not int or not lower <= value <= upper:
        raise ValueError(f"{key} must be an integer in [{lower}, {upper}]")
    return value


def parse_item(item, existing):
    if not isinstance(item, dict):
        raise ValueError("each task must be an object")

    scope = required_text(item, "scope")
    item_id = required_text(item, "id") if existing else f"planned:{scope}"
    state = required_text(item, "state") if existing else "active"
    if state not in {"active", "paused", "unknown"}:
        raise ValueError(f"{scope}: invalid state {state}")

    result = {
        "id": item_id,
        "scope": scope,
        "state": state,
        "resources": keys_field(item, "resources"),
        "writes": keys_field(item, "writes"),
    }
    if existing and "starts" not in item and "duration" not in item:
        result["minutes"] = None
        return result

    starts = sorted(number(start, "starts", 0, MINUTES_PER_WEEK - 1)
                    for start in list_field(item, "starts"))
    if not starts or len(starts) != len(set(starts)):
        raise ValueError(f"{scope}: starts must be nonempty and unique")
    duration = number(item.get("duration"), "duration", 1, MINUTES_PER_WEEK)
    minutes = {(start + offset) % MINUTES_PER_WEEK
               for start in starts for offset in range(duration)}
    result["starts"] = starts
    result["minutes"] = minutes
    if not existing:
        result["slack"] = number(item.get("slack", 0), "slack", 0, MINUTES_PER_WEEK - 1)
        result["overlaps_itself"] = len(minutes) < len(starts) * duration
    return result


def decision(candidate, installed):
    same = [item for item in installed if item["scope"] == candidate["scope"]]
    if same:
        active = [item for item in same if item["state"] == "active"]
        if any(item["writes"] != candidate["writes"] or item["state"] == "unknown"
               for item in same) or len(active) > 1:
            return {"action": "needs-check", "reason": "existing-binding",
                    "task_ids": [item["id"] for item in same]}
        if active:
            return {"action": "reuse", "task_ids": [active[0]["id"]]}
        return {"action": "keep-paused", "task_ids": [item["id"] for item in same]}

    writers = [item["id"] for item in installed if candidate["writes"] & item["writes"]]
    if writers:
        return {"action": "writer-conflict", "task_ids": writers}

    if candidate["overlaps_itself"]:
        return {"action": "no-slot", "reason": "duration-exceeds-cadence"}

    reservations = [item for item in installed
                    if item["state"] != "paused" and candidate["resources"] & item["resources"]]
    unknown = [item["id"] for item in reservations
               if item["minutes"] is None or item["state"] == "unknown"]
    if unknown:
        return {"action": "needs-check", "reason": "resource-schedule", "task_ids": unknown}

    busy = set().union(*(item["minutes"] for item in reservations))
    for delay in range(candidate["slack"] + 1):
        if busy and any((minute + delay) % MINUTES_PER_WEEK in busy for minute in candidate["minutes"]):
            continue
        starts = sorted((start + delay) % MINUTES_PER_WEEK for start in candidate["starts"])
        return {"action": "create", "starts": starts, "shift_minutes": delay}
    return {"action": "no-slot", "task_ids": [item["id"] for item in reservations]}


def plan(data):
    if not isinstance(data, dict):
        raise ValueError("inventory must be an object")
    timezone = required_text(data, "timezone")
    installed = [parse_item(item, existing=True) for item in list_field(data, "existing")]
    candidates = [parse_item(item, existing=False) for item in list_field(data, "requested")]
    if len({item["id"] for item in installed}) != len(installed):
        raise ValueError("existing task ids must be unique")
    if len({item["scope"] for item in candidates}) != len(candidates):
        raise ValueError("combine duplicate requested scopes before planning")
    decisions = []
    for candidate in candidates:
        result = decision(candidate, installed)
        decisions.append({"scope": candidate["scope"], **result})
        if result["action"] == "create":
            delay = result["shift_minutes"]
            minutes = {(minute + delay) % MINUTES_PER_WEEK for minute in candidate["minutes"]}
            installed.append({**candidate, "minutes": minutes})
    return {"timezone": timezone, "decisions": decisions}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    args = parser.parse_args()
    try:
        data = json.loads(args.inventory.read_text(encoding="utf-8-sig"))
        result = plan(data)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Invalid inventory: {exc}\n")
    print(json.dumps(result, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
