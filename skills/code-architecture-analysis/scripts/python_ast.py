"""List Python imports, definitions and syntactic call candidates without importing code."""

import argparse
import ast
import json
from pathlib import Path
import tokenize


class Evidence(ast.NodeVisitor):
    def __init__(self):
        self.scope = []
        self.records = []

    def record(self, node, kind, target):
        self.records.append({
            "kind": kind, "line": node.lineno,
            "scope": ".".join(self.scope) or "<module>", "target": target,
        })

    def visit_FunctionDef(self, node):
        self.record(node, "function", node.name)
        for part in (*node.decorator_list, node.args, node.returns):
            if part is not None:
                self.visit(part)
        self.scope.append(node.name)
        for statement in node.body:
            self.visit(statement)
        self.scope.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        self.record(node, "class", node.name)
        for part in (*node.decorator_list, *node.bases, *node.keywords):
            self.visit(part)
        self.scope.append(node.name)
        for statement in node.body:
            self.visit(statement)
        self.scope.pop()

    def visit_Import(self, node):
        self.record(node, "import", ast.unparse(node))

    visit_ImportFrom = visit_Import

    def visit_Call(self, node):
        self.record(node, "call_candidate", ast.unparse(node.func))
        self.generic_visit(node)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="+")
    args = parser.parse_args()
    results = []
    failed = False
    for path in args.files:
        try:
            with tokenize.open(path) as source:
                tree = ast.parse(source.read(), filename=str(path))
            evidence = Evidence()
            evidence.visit(tree)
            results.append({"file": str(path), "records": evidence.records})
        except (OSError, SyntaxError, UnicodeError) as error:
            results.append({"file": str(path), "error": str(error)})
            failed = True
    print(json.dumps(results, indent=2))
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
