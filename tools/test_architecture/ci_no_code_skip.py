"""No-code and draft skip routing for the heavy lanes of .github/workflows/test.yml.

TCK-20261218-CI-SKIP-HEAVY-JOBS-ON-NO-CODE-AND-DRAFT-PRS.

Two parts:

1. `classify(paths)`: a pull request is "no-code" when EVERY changed path matches the allowlist below.
   The CLI (`python3 -m tools.test_architecture.ci_no_code_skip`, changed paths on stdin) prints
   `run_code_lanes=<bool>`. Any error, or an empty path list, prints `true` (fail open, same shape as
   the other changed-files outputs).

2. `find_doc_readers(path)`: an AST detector for test files that read an allowlisted path at runtime.
   On a no-code PR the skipped lanes do not run, so such a test would never see the docs edit that can
   break it. Those files are pinned in `DOC_READER_PINS` (one path per line) and run in unit-infra on
   no-code and draft PRs. `tests/architecture/test_ci_no_code_doc_reader_pins.py` uses this same
   detector, so the pin list and the guard cannot disagree.

Limits: the detector is syntactic. A path built far from the call (a module constant used in another
module) is missed; the main-push full run is the backstop (accepted miss rate, owner #1045 7505730069).
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path
from typing import Iterable, List, Optional, Sequence

NO_CODE_RE = re.compile(
    r"^(?:"
    r"docs/(?!(?:mechanics|engine|parity_ledger|world_rules)/)"
    r"|agent-working/"
    r"|\.claude/"
    r"|registries/(?:tag|layer)_registry\.jsonl$"
    r"|(?!CLAUDE\.md$)[^/]+\.md$"
    r")"
)

# Path prefixes a test may read at runtime that a no-code PR can change (same set as NO_CODE_RE).
READ_PREFIXES = ("docs/", "agent-working/", ".claude/", "registries/tag_registry.jsonl",
                 "registries/layer_registry.jsonl")
KEPT_DOC_DIRS = ("docs/mechanics/", "docs/engine/", "docs/parity_ledger/", "docs/world_rules/")

DOC_READER_PINS = Path(__file__).with_name("ci_doc_reader_pins.txt")

# Jobs (by test.yml job id) that skip on no-code PRs, and the test directories each one runs are read
# from test.yml itself. `unit-infra` keeps its docs and tools steps, so those two are not skippable.
SKIPPABLE_JOBS = (
    "unit-core-world", "unit-gameplay", "unit-infra", "integration", "api-cli-engine",
    "simulation-quality", "perf-cert-arena", "scenario-lane", "migration-lanes",
)
KEPT_RUNNING_DIRS = ("tests/unit/docs", "tests/unit/tools")


def is_no_code(path: str) -> bool:
    return bool(NO_CODE_RE.match(path))


def classify(paths: Iterable[str]) -> bool:
    """True when the heavy lanes must run: any path outside the allowlist, or no paths at all."""
    cleaned = [p.strip() for p in paths if p.strip()]
    if not cleaned:
        return True
    return not all(is_no_code(p) for p in cleaned)


def main(argv: Optional[Sequence[str]] = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if "--pins" in argv:
        repo = Path(__file__).resolve().parents[2]
        roots = skippable_test_roots((repo / ".github/workflows/test.yml").read_text(encoding="utf-8"))
        print("\n".join(doc_readers_in(repo, roots)))
        return 0
    try:
        run = classify(sys.stdin.read().splitlines())
    except Exception as exc:  # fail open
        print(f"::warning::no-code classifier error, failing open ({exc})", file=sys.stderr)
        run = True
    print(f"run_code_lanes={'true' if run else 'false'}")
    return 0


# ── doc-reader detector ──────────────────────────────────────────────────────

_READ_CALLS = {"open", "Path", "PurePath", "read_text", "read_bytes", "glob", "rglob", "join",
               "load", "safe_load", "exists", "is_file", "is_dir", "iterdir", "stat"}


def _head_literal(node: ast.AST) -> Optional[str]:
    """Leading string literal of a Constant, JoinedStr or `/`/`+` chain, else None."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr) and node.values:
        return _head_literal(node.values[0])
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Div, ast.Add)):
        return _head_literal(node.left)
    return None


def _div_operands(node: ast.AST) -> List[str]:
    """String-literal operands of a `/` chain, in order."""
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return _div_operands(node.left) + _div_operands(node.right)
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    return []


def _is_read_prefix(text: str) -> bool:
    if text.startswith(KEPT_DOC_DIRS):
        return False
    return text.startswith(READ_PREFIXES)


def _call_name(call: ast.Call) -> str:
    fn = call.func
    if isinstance(fn, ast.Name):
        return fn.id
    if isinstance(fn, ast.Attribute):
        return fn.attr
    return ""


def _function_reads_allowlisted_path(func: ast.AST) -> bool:
    """A literal with an allowlisted head, and a read-ish call, in the same function (any depth)."""
    has_literal = False
    has_read = False
    for node in ast.walk(func):
        if isinstance(node, (ast.Constant, ast.JoinedStr, ast.BinOp)):
            head = _head_literal(node)
            if head is not None and _is_read_prefix(head):
                has_literal = True
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            # `ROOT / "docs" / "guides" / "x.md"`: a bare allowlisted directory name as a join operand.
            if _div_operands(node)[:1] in (["docs"], ["agent-working"], [".claude"]) or any(
                o in ("docs", "agent-working", ".claude") for o in _div_operands(node)
            ):
                nxt = _div_operands(node)
                if not any(o in ("mechanics", "engine", "parity_ledger", "world_rules") for o in nxt):
                    has_literal = True
        if isinstance(node, ast.Call) and _call_name(node) in _READ_CALLS:
            has_read = True
    return has_literal and has_read


def find_doc_readers(path: Path) -> bool:
    """True when `path` (a test file) reads an allowlisted path at runtime."""
    try:
        text = path.read_text(encoding="utf-8")
        # Cheap text pre-filter: most files never name an allowlisted directory, so skip their AST parse.
        if not any(w in text for w in ("docs", "agent-working", ".claude", "registries")):
            return False
        tree = ast.parse(text)
    except (SyntaxError, UnicodeDecodeError, OSError):
        return False
    funcs: List[ast.AST] = [
        n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    # Module-level constants feed functions that read them: treat the module as one scope too.
    top = ast.Module(
        body=[n for n in tree.body if not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))],
        type_ignores=[],
    )
    return any(_function_reads_allowlisted_path(f) for f in funcs) or _function_reads_allowlisted_path(top)


def skippable_test_roots(workflow_text: str) -> List[str]:
    """tests/... paths named in the pytest steps of the skippable jobs, read from test.yml."""
    import yaml

    jobs = yaml.safe_load(workflow_text)["jobs"]
    roots: List[str] = []
    for job_id in SKIPPABLE_JOBS:
        for step in jobs[job_id].get("steps", []):
            run = step.get("run", "")
            if "pytest" not in run:
                continue
            # The base-branch collect-only step names the same paths; duplicates are harmless.
            for token in re.findall(r"tests/[A-Za-z0-9_./-]+", run):
                token = token.rstrip("/")
                if token not in roots and not token.startswith(KEPT_RUNNING_DIRS):
                    roots.append(token)
    return roots


def doc_readers_in(repo: Path, roots: Iterable[str]) -> List[str]:
    found: List[str] = []
    for root in roots:
        p = repo / root
        files = [p] if p.is_file() else sorted(p.rglob("test_*.py")) if p.is_dir() else []
        for f in files:
            if find_doc_readers(f):
                rel = str(f.relative_to(repo))
                if rel not in found:
                    found.append(rel)
    return sorted(found)


def read_pins() -> List[str]:
    if not DOC_READER_PINS.exists():
        return []
    return [ln.strip() for ln in DOC_READER_PINS.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#")]


if __name__ == "__main__":
    raise SystemExit(main())
