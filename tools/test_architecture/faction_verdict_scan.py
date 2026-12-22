"""Every place a decision reads the faction verdict for a pair of bodies (TCK-20261218-M1-DISCLOSURE-PROBE-LISTS-THE-FACTION-HOSTILITY-DECISIONS-LEFT-FOR-MONSTER-PAIRS).

Milestone 1 closes with monster-pair faction hostility disclosed, not met (owner #1093 7836541049). ``name_switch_scan`` does not see it: the verdict compares ids and
looks up content, which that scan passes by design. This scan lists the sites instead, so a new one shows as a red.

A row is (file, symbol, callee, kind) with a count. ``callee`` is one of ``CALLEES`` (a module constant, never inferred) or ``same_faction_compare``. ``kind`` is
``call`` (the callee is called), ``ref`` (the callee is read without being called: ``filter(perceived_hostile, xs)``, ``key=relation``, ``check = svc.are_entities_hostile``)
or ``compare`` (a ``==``, ``!=``, ``is`` or ``is not`` whose two sides are both calls to a faction-id reader). ``symbol`` is the enclosing function, dotted through
nested scopes the way ``name_switch_scan`` reports them (``Class.method.inner``), or ``<module>``.

Packages: the gating ones of ``name_switch_scan.SCAN``, not a copy. A bare name counts only where the module binds it to the callee: an import of it (an alias counts under the original name, ``from x import faction_hostile as fh``) or its own
module-level ``def``. A local variable, a parameter or a comprehension target of that name does not. An attribute is counted by its name alone, so a generic name (``relation``, ``attack_allowed``) on an unrelated object over-reports; the pinned list rules such a row
out with a reason. It never narrows the matcher.

What it does not see, on purpose: dynamic dispatch, ``getattr(obj, "relation")``, a callee rebound to another name by assignment, and any package outside
``name_switch_scan.SCAN``.

``python -B -m tools.test_architecture.faction_verdict_scan --rows`` prints the rows as YAML. It parses source and imports no ``src`` module.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter
from pathlib import Path
from typing import Dict, FrozenSet, List, Optional, Sequence, Tuple

from tools.test_architecture import name_switch_scan as name_switch

REPO = Path(__file__).resolve().parents[2]

# rpg-planner's callee set (site list v1, taken at main debcc1822): the faction verdict and every wrapper that forwards it.
CALLEES: Tuple[str, ...] = (
    "faction_hostile", "relation", "perceived_hostile", "is_feeding_kill", "attack_allowed", "are_entities_hostile", "is_hostile_compat", "faction_hostile_in",
)
FACTION_ID_READERS: Tuple[str, ...] = ("get_faction_id_str",)
SAME_FACTION_COMPARE = "same_faction_compare"
_COMPARE_OPS = (ast.Eq, ast.NotEq, ast.Is, ast.IsNot)

Row = Tuple[str, str, str, str]  # file, symbol, callee, kind


def _tail(node: ast.AST) -> Optional[str]:
    """The name a call or a reference ends in: ``f`` for ``f`` and ``a.b.f``."""
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def _bound_names(tree: ast.AST, names: FrozenSet[str]) -> Dict[str, str]:
    """Local name -> original callee name, for every bare name that is the callee: an import of it (``from x import name [as alias]``, at any depth)
    or its own module-level ``def``. A local variable, a parameter or a comprehension target of the same name is not bound this way."""
    bound: Dict[str, str] = {}
    for n in ast.walk(tree):
        if isinstance(n, ast.ImportFrom):
            bound.update({a.asname or a.name: a.name for a in n.names if a.name in names})
    if isinstance(tree, ast.Module):
        bound.update({n.name: n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name in names})
    return bound


class _Visitor(ast.NodeVisitor):
    def __init__(self, rel: str, bound: Dict[str, str]):
        self.rel, self.bound = rel, bound
        self.scope: List[str] = []
        self.rows: Counter[Row] = Counter()

    def _symbol(self) -> str:
        return ".".join(self.scope) if self.scope else "<module>"

    def _scoped(self, node: ast.AST, name: str) -> None:
        self.scope.append(name)
        self.generic_visit(node)
        self.scope.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._scoped(node, node.name)

    visit_AsyncFunctionDef = visit_FunctionDef  # type: ignore[assignment]

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self._scoped(node, node.name)

    def _callee(self, node: ast.AST) -> Optional[str]:
        if isinstance(node, ast.Name):
            return self.bound.get(node.id)  # a bare name counts only when it is bound to the callee
        name = _tail(node)
        return name if name in CALLEES else None

    def _add(self, callee: str, kind: str) -> None:
        self.rows[(self.rel, self._symbol(), callee, kind)] += 1

    def visit_Call(self, node: ast.Call) -> None:
        callee = self._callee(node.func)
        if callee:
            self._add(callee, "call")
        if isinstance(node.func, ast.Attribute):  # the callee itself is not a reference, what it hangs off may be
            self.visit(node.func.value)
        elif not isinstance(node.func, ast.Name):
            self.visit(node.func)
        for child in (*node.args, *node.keywords):
            self.visit(child)

    def visit_Name(self, node: ast.Name) -> None:
        callee = self._callee(node)
        if callee and isinstance(node.ctx, ast.Load):
            self._add(callee, "ref")

    def visit_Attribute(self, node: ast.Attribute) -> None:
        callee = self._callee(node)
        if callee and isinstance(node.ctx, ast.Load):
            self._add(callee, "ref")
        self.generic_visit(node)

    def visit_Compare(self, node: ast.Compare) -> None:
        sides = [node.left, *node.comparators]
        for op, left, right in zip(node.ops, sides, sides[1:]):
            if isinstance(op, _COMPARE_OPS) and self._reads_faction_id(left) and self._reads_faction_id(right):
                self._add(SAME_FACTION_COMPARE, "compare")
        self.generic_visit(node)

    @staticmethod
    def _reads_faction_id(node: ast.AST) -> bool:
        return isinstance(node, ast.Call) and _tail(node.func) in FACTION_ID_READERS


def scan_source(source: str, rel: str) -> List[Tuple[Row, int]]:
    tree = ast.parse(source)
    visitor = _Visitor(rel, _bound_names(tree, frozenset(CALLEES)))
    visitor.visit(tree)
    return sorted(visitor.rows.items())


def scan_tree(root: Path = REPO) -> Dict[Row, int]:
    """Every row in the gating packages of ``name_switch_scan.SCAN`` under ``root/src``."""
    out: Dict[Row, int] = {}
    for path in sorted((root / "src").rglob("*.py")):
        rel = path.relative_to(root).as_posix()
        parts = rel.split("/")
        if len(parts) < 3 or parts[1] not in name_switch.SCAN:
            continue
        for row, count in scan_source(path.read_text(encoding="utf-8"), rel):
            out[row] = count
    return out


def check(scanned: Dict[Row, int], pinned: Dict[Row, int], excluded: Sequence[Row]) -> List[str]:
    """Violations of the ratchet: a new or higher site, a gone or lower row, an excluded entry that matches no site."""
    problems = [f"stale excluded entry {'/'.join(r)}: no such site any more, remove it" for r in excluded if r not in scanned]
    live = {r: n for r, n in scanned.items() if r not in set(excluded)}
    for row, n in sorted(live.items()):
        have = pinned.get(row, 0)
        if n > have:
            problems.append(f"new faction-verdict decision {'/'.join(row)}: {n} found, {have} pinned. Disclose it to rpg-planner; do not add a row to hide it")
    for row, have in sorted(pinned.items()):
        n = live.get(row, 0)
        if n < have:
            problems.append(f"{'/'.join(row)} is pinned {have} but {n} found: remove or lower the row in the same change")
    return problems


def render_rows(rows: Dict[Row, int]) -> str:
    lines = ["rows:"]
    for (file, symbol, callee, kind), count in sorted(rows.items()):
        lines += [f"- file: {file}", f"  symbol: {symbol}", f"  callee: {callee}", f"  kind: {kind}", f"  count: {count}"]
    return "\n".join(lines) + "\n"


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rows", action="store_true", help="print the rows as YAML (the default)")
    ap.add_argument("--root", type=Path, default=REPO)
    args = ap.parse_args(argv)
    print(render_rows(scan_tree(args.root)), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
