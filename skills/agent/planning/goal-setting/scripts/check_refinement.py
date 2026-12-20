"""Check one finite Boolean goal decomposition. No code execution or external dependencies."""
import argparse
import ast
import hashlib
import itertools
import json
import keyword
from pathlib import Path
import sys


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if not key.strip() or key in result:
            raise ValueError(f"Empty or duplicate field: {key!r}")
        result[key] = value
    return result


def parse_json(raw):
    value = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_fields)
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object")
    return value


def predicate(expression, names):
    """Translate a small Boolean grammar to callables without evaluating Python code."""
    def build(node):
        if isinstance(node, ast.Name) and node.id in names:
            return lambda row: row[node.id]
        if isinstance(node, ast.Constant) and type(node.value) is bool:
            return lambda row: node.value
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            operand = build(node.operand)
            return lambda row: not operand(row)
        if isinstance(node, ast.BoolOp):
            parts = [build(term) for term in node.values]
            combine = all if isinstance(node.op, ast.And) else any
            return lambda row: combine(f(row) for f in parts)
        if isinstance(node, ast.Compare) and len(node.ops) == 1:
            left, right = build(node.left), build(node.comparators[0])
            if isinstance(node.ops[0], ast.Eq):
                return lambda row: left(row) == right(row)
            if isinstance(node.ops[0], ast.NotEq):
                return lambda row: left(row) != right(row)
        raise ValueError(f"Unsupported expression or undeclared variable: {expression}")

    if not isinstance(expression, str) or not expression.strip():
        raise ValueError("Use a nonempty Boolean expression")
    return build(ast.parse(expression.strip(), mode="eval").body)


def check(model, observations=None):
    required = {"variables", "goal", "children"}
    if not required <= model.keys() <= required | {"domain", "cases"}:
        raise ValueError("Expected variables, goal, children and optionally domain, cases")
    names = model["variables"]
    if (not isinstance(names, list) or not 1 <= len(names) <= 16 or
            not all(isinstance(n, str) and n.isidentifier() and n.isascii()
                    and not keyword.iskeyword(n) for n in names) or len(set(names)) != len(names)):
        raise ValueError("Use 1 to 16 distinct ASCII identifiers")
    if not isinstance(model["children"], dict) or not model["children"]:
        raise ValueError("Expected at least one named child")
    if not isinstance(model.get("cases", {}), dict):
        raise ValueError("Cases must be named expressions")
    domain = predicate(model.get("domain", "True"), names)
    goal = predicate(model["goal"], names)
    children = {k: predicate(v, names) for k, v in model["children"].items()}
    cases = {k: predicate(v, names) for k, v in model.get("cases", {}).items()}
    covered = set()
    possible = feasible = 0
    goal_can_fail = False
    first_failure = None
    for values in itertools.product((False, True), repeat=len(names)):
        row = dict(zip(names, values))
        if not domain(row):
            continue
        possible += 1
        goal_can_fail |= not goal(row)
        if not all(test(row) for test in children.values()):
            continue
        feasible += 1
        covered.update(k for k, test in cases.items() if test(row))
        if not goal(row) and first_failure is None:
            first_failure = row
    if not possible:
        return {"status": "inconsistent_domain"}
    if not feasible:
        return {"status": "inconsistent_children"}
    if not goal_can_fail:
        return {"status": "goal_already_implied_by_domain"}
    if first_failure is not None:
        return {"status": "counterexample", "witness": first_failure}
    if cases.keys() - covered:
        return {"status": "unreachable_cases", "cases": sorted(cases.keys() - covered)}
    result = {"status": "model_only", "domain_states": possible, "joint_states": feasible}
    if observations is None:
        return result
    if not cases or cases.keys() != observations.keys():
        return {"status": "unverified", "reason": "Provide exactly the named cases",
                "expected": list(cases)}
    failures = {}
    for label, case in cases.items():
        row = observations[label]
        if (not isinstance(row, dict) or set(row) != set(names) or
                not all(type(v) is bool for v in row.values())):
            return {"status": "unverified", "case": label, "reason": "Missing or invalid observations"}
        if not domain(row) or not case(row):
            return {"status": "unverified", "case": label, "reason": "Sample outside declared conditions"}
        missed = [k for k, test in children.items() if not test(row)]
        if missed or not goal(row):
            failures[label] = {"failed_children": missed, "goal_met": goal(row)}
    if failures:
        return {"status": "failed_observations", "failures": failures}
    return {**result, "status": "observations_match", "checked_cases": list(cases)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("model", type=Path)
    parser.add_argument("--expect", help="SHA-256 retained by the lead before delegation")
    parser.add_argument("--observations", type=Path, help="Facts independently measured by the lead")
    args = parser.parse_args()
    try:
        raw = args.model.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if args.observations and not args.expect:
            raise ValueError("Observations require the original model digest via --expect")
        if args.expect is not None and digest != args.expect.lower():
            result = {"status": "model_changed"}
        else:
            facts = parse_json(args.observations.read_bytes()) if args.observations else None
            result = check(parse_json(raw), facts)
        result["model_sha256"] = digest
    except (OSError, ValueError, SyntaxError, RecursionError) as exc:
        result = {"status": "unverified", "reason": str(exc)}
    print(json.dumps(result, ensure_ascii=True, indent=2))
    return 0 if result["status"] in ("model_only", "observations_match") else 1


if __name__ == "__main__":
    sys.exit(main())
