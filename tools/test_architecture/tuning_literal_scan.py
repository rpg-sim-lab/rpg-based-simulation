"""Hold new tuning numbers in decision code to a ruled allowlist (design principle P7, "tuning lives in data").

A parse-only AST scan of the gating packages in ``name_switch_scan.SCAN`` (imported, never copied). It finds two shapes:

* a constant: an UPPER_CASE name (a leading underscore is allowed) bound at module or class level to an int or float literal;
* a compare literal: an int or float literal that is an operand of a comparison, or a member of a tuple, list or set operand. The exempt values are
  ``EXEMPT``: 0, 1, -1, 2, 0.5 and 100 (1.0 equals 1). The exemption is for compare literals only, so ``BASE_WEIGHT = 1.0`` is found.

An int member of an ``Enum``, ``IntEnum``, ``Flag``, ``IntFlag`` or ``StrEnum`` subclass is an identifier and is not found; a float member is.

A row is (file, symbol, value) with a count. The symbol of a constant is ``Class.NAME`` or ``NAME``; of a compare literal, the enclosing function or class, else
``<module>``. 5 and 5.0 are one value. ``tests/architecture/tuning_literal_allowlist.yaml`` gives every row a class: ``unruled``, ``law``, ``move`` or
``not_tuning``. ``tuning_literal_baseline.yaml`` beside it freezes the rows found when the probe landed; only those may be ``unruled``, and an ``unruled`` row
whose site moved names where it came from in ``renamed_from``.

Not found, on purpose (recorded limits): a number in arithmetic, passed to a call or given as an argument default; a lower-case class field default
(a dataclass field: 453 of them on c0d9f5d3f); a number inside a dict, tuple, list or set constant; ``A, B = 1, 2``; an Enum subclass of a local Enum base.
The check cannot tell who wrote a ruling, nor that a raised count on a ruled row is a new number that inherits it: review catches both.

Run ``python -m tools.test_architecture.tuning_literal_scan`` for the rows (``--json`` for JSON). ``--write-baseline SHA`` rewrites the baseline and the
allowlist from the tree and prints the digest to pin; it refuses when any row is already ruled.
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterator, List, Mapping, Optional, Sequence, Tuple, Union

import yaml

from tools.test_architecture.name_switch_scan import SCAN

REPO = Path(__file__).resolve().parents[2]
ALLOWLIST = "tests/architecture/tuning_literal_allowlist.yaml"
BASELINE = "tests/architecture/tuning_literal_baseline.yaml"
EXEMPT = frozenset({0, 1, -1, 2, 0.5, 100})
ENUM_BASES = frozenset({"Enum", "IntEnum", "Flag", "IntFlag", "StrEnum"})
CLASSES = ("unruled", "law", "move", "not_tuning")

Number = Union[int, float]
Key = Tuple[str, str, Number]


@dataclass(frozen=True)
class Literal:
    file: str
    line: int
    symbol: str
    value: Number
    shape: str  # constant | compare

    @property
    def key(self) -> Key:
        return (self.file, self.symbol, self.value)


# ------------------------------------------------------------------------------------------------------------------------------ AST
def _number(node: Optional[ast.AST]) -> Optional[Number]:
    """The int or float a node writes, with its sign; a bool is not a number."""
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        inner = _number(node.operand)
        return None if inner is None else (-inner if isinstance(node.op, ast.USub) else inner)
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    return None


def _is_enum(node: ast.ClassDef) -> bool:
    return any((base.attr if isinstance(base, ast.Attribute) else getattr(base, "id", None)) in ENUM_BASES for base in node.bases)


class _Visitor(ast.NodeVisitor):
    def __init__(self, rel: str):
        self.rel = rel
        self.scope: List[str] = []
        self.in_function = 0
        self.in_enum = False
        self.found: List[Literal] = []

    def _add(self, node: ast.expr, symbol: str, value: Number, shape: str) -> None:
        self.found.append(Literal(self.rel, node.lineno, symbol, value, shape))

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.scope.append(node.name)
        self.in_function += 1
        self.generic_visit(node)
        self.in_function -= 1
        self.scope.pop()

    visit_AsyncFunctionDef = visit_FunctionDef  # type: ignore[assignment]

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        outer, self.in_enum = self.in_enum, _is_enum(node)
        self.scope.append(node.name)
        self.generic_visit(node)
        self.scope.pop()
        self.in_enum = outer

    def _constant(self, targets: Sequence[ast.expr], value_node: Optional[ast.expr]) -> None:
        value = _number(value_node)
        if value is None or value_node is None or self.in_function or (self.in_enum and isinstance(value, int)):
            return
        for target in targets:
            if isinstance(target, ast.Name) and target.id.isupper():
                self._add(value_node, ".".join([*self.scope, target.id]), value, "constant")

    def visit_Assign(self, node: ast.Assign) -> None:
        self._constant(node.targets, node.value)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        self._constant([node.target], node.value)
        self.generic_visit(node)

    def visit_Compare(self, node: ast.Compare) -> None:
        for operand in (node.left, *node.comparators):
            for elt in operand.elts if isinstance(operand, (ast.Tuple, ast.List, ast.Set)) else [operand]:
                value = _number(elt)
                if value is not None and value not in EXEMPT:
                    self._add(elt, ".".join(self.scope) or "<module>", value, "compare")
        self.generic_visit(node)


def scan_source(source: str, rel: str) -> List[Literal]:
    visitor = _Visitor(rel)
    visitor.visit(ast.parse(source))
    return visitor.found


def scan_tree(root: Path = REPO, packages: Sequence[str] = SCAN) -> List[Literal]:
    out: List[Literal] = []
    for path in sorted((root / "src").rglob("*.py")):
        rel = path.relative_to(root).as_posix()
        parts = rel.split("/")
        if len(parts) >= 3 and parts[1] in packages:
            out.extend(scan_source(path.read_text(encoding="utf-8"), rel))
    return sorted(out, key=lambda x: (x.file, x.line, x.symbol, x.value))


def group(literals: Sequence[Literal]) -> "Counter[Key]":
    return Counter(x.key for x in literals)


# ------------------------------------------------------------------------------------------------------------------------------ the ratchet
def _key(row: Mapping) -> Key:
    return (row["file"], row["symbol"], row["value"])


def _label(key: Key) -> str:
    return f"{key[0]}:{key[1]} value {key[2]!r}"


def ledger_ids(root: Path = REPO) -> frozenset:
    ids = {entry["id"] for path in sorted((root / "docs/parity_ledger").glob("*.yaml")) for entry in yaml.safe_load(path.read_text(encoding="utf-8")) or []}
    if not ids:
        raise ValueError("no ids in docs/parity_ledger: every law row would look wrong")
    return frozenset(ids)


def _row_problems(row: Mapping, ledger: frozenset) -> Iterator[str]:
    """What a row's class requires of it."""
    where, ruling = _label(_key(row)), row.get("class")
    if ruling not in CLASSES:
        yield f"{where}: class {ruling!r} is not one of {', '.join(CLASSES)}"
    if ruling == "law":
        if row.get("ledger_id"):
            if row["ledger_id"] not in ledger:
                yield f"{where}: ledger_id {row['ledger_id']!r} is not an entry id in docs/parity_ledger"
        elif not row.get("bible"):
            yield f"{where}: a law row needs ledger_id, or bible (chapter and section) when no ledger entry exists"
    if ruling == "move" and not row.get("ticket"):
        yield f"{where}: a move row needs the move-to-data ticket"
    if ruling == "not_tuning" and not row.get("reason"):
        yield f"{where}: a not_tuning row needs a reason (index, epsilon or unit conversion)"
    if not isinstance(row.get("count"), int) or row["count"] < 1:
        yield f"{where}: count must be a positive integer"


def _count_problems(rows: Mapping[Key, Mapping], found: "Counter[Key]") -> Iterator[str]:
    """The allowlist matches the tree, row for row and count for count."""
    for key in sorted(set(rows) | set(found), key=repr):
        have = rows[key].get("count", 0) if key in rows else 0
        n = found.get(key, 0)
        if n > have:
            yield (f"new tuning literal {_label(key)}: {n} found, {have} allowed. For a new or changed value, ask rpg-planner for a ruling (law, move or not_tuning) "
                   f"and add it to {ALLOWLIST} in this PR; if the number only moved here from another symbol, set renamed_from on the row")
        elif n < have:
            yield f"stale row {_label(key)}: {n} found, the row counts {have}; lower the count or delete the row"


def _unruled_problems(rows: Mapping[Key, Mapping], found: "Counter[Key]", baseline: Mapping[Key, int]) -> Iterator[str]:
    """Unruled numbers are only the baseline's: what stays at a baseline key plus what was claimed from it never exceeds its count."""
    claimed: "Counter[Key]" = Counter()
    received: "Counter[Key]" = Counter()
    for key, row in rows.items():
        excess = row.get("count", 0) - baseline.get(key, 0)
        if row.get("class") != "unruled" or excess <= 0:
            continue
        origin = row.get("renamed_from")
        if not origin:
            yield (f"{_label(key)}: unruled, and the baseline does not hold this many. A new or changed value needs rpg-planner's ruling (law, move or not_tuning) "
                   "in this PR; a moved one needs renamed_from: {file, symbol}")
            continue
        source = (origin["file"], origin["symbol"], key[2])
        claimed[source] += excess
        received[key] += excess
        if source not in baseline:
            yield f"{_label(key)}: renamed_from {_label(source)}, which is not in the baseline"
    for source, moved in sorted(claimed.items(), key=repr):
        stayed = found.get(source, 0) - received[source]
        if source in baseline and stayed + moved > baseline[source]:
            yield (f"{_label(source)}: the baseline holds {baseline[source]}, but {stayed} are still there and {moved} are claimed by renamed_from. "
                   "The extra one is new: it needs rpg-planner's ruling")


def check(literals: Sequence[Literal], rows: Sequence[Mapping], baseline: Mapping[Key, int], ledger: frozenset) -> List[str]:
    by_key = {_key(row): row for row in rows}
    problems = [f"{_label(key)}: {n} rows for one key; merge them and add the counts" for key, n in Counter(_key(row) for row in rows).items() if n > 1]
    for row in rows:
        problems.extend(_row_problems(row, ledger))
    found = group(literals)
    problems.extend(_count_problems(by_key, found))
    problems.extend(_unruled_problems(by_key, found, baseline))
    return problems


def summary(rows: Sequence[Mapping]) -> str:
    counts = Counter(row.get("class") for row in rows)
    gaps = sum(1 for row in rows if row.get("class") == "law" and not row.get("ledger_id"))
    return "rows by class: " + ", ".join(f"{name} {counts[name]}" for name in CLASSES) + f"; law rows with no ledger entry (gaps): {gaps}"


# ------------------------------------------------------------------------------------------------------------------------------ files
def load_rows(path: Path) -> List[dict]:
    return (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("rows") or []


def load_baseline(path: Path) -> Tuple[str, dict]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return data["baseline_sha"], {_key(row): row["count"] for row in data["rows"]}


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _dump(header: Sequence[str], sha: str, rows: Sequence[Mapping]) -> str:
    lines = [f"# {line}" for line in header]
    lines += [f"baseline_sha: {sha}", "rows:"]
    lines += ["- " + yaml.safe_dump(dict(row), default_flow_style=True, sort_keys=False, width=10**6).strip() for row in rows]
    return "\n".join(lines) + "\n"


def write_baseline(root: Path, sha: str) -> str:
    """Write the baseline and an all-unruled allowlist from the tree; return the baseline digest. Refuses to overwrite a ruling."""
    allowlist = root / ALLOWLIST
    if allowlist.exists():
        ruled = [row for row in load_rows(allowlist) if row.get("class") != "unruled"]
        if ruled:
            raise ValueError(f"{len(ruled)} rows in {ALLOWLIST} are already ruled: regenerating would wipe the rulings")
    rows = [{"file": f, "symbol": s, "value": v, "count": n} for (f, s, v), n in sorted(group(scan_tree(root)).items(), key=lambda item: repr(item[0]))]
    baseline = root / BASELINE
    baseline.parent.mkdir(parents=True, exist_ok=True)
    baseline.write_text(_dump(["Frozen: the tuning literals found when the probe landed. Only these may be unruled. The test pins this file's sha256."], sha, rows), encoding="utf-8")
    header = [
        "Tuning-literal allowlist (design principle P7). A row is (file, symbol, value) with a count and a class.",
        "unruled: in the baseline, not yet ruled. law: ledger_id, or bible when no ledger entry exists. move: ticket. not_tuning: reason.",
        "A law, move or not_tuning ruling is rpg-planner's: nobody else writes one.",
        "A moved unruled row keeps its class, takes the new file and symbol, and adds renamed_from: {file, symbol} of its baseline key.",
    ]
    allowlist.write_text(_dump(header, sha, [{**row, "class": "unruled"} for row in rows]), encoding="utf-8")
    return digest(baseline)


def main(argv: Optional[Sequence[str]] = None, root: Path = REPO) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.add_argument("--json", action="store_true", help="emit JSON instead of text rows")
    ap.add_argument("--write-baseline", metavar="SHA", help="rewrite the baseline and the allowlist from the tree; SHA is the commit the tree is at")
    args = ap.parse_args(argv)
    if args.write_baseline:
        try:
            print(f"baseline sha256 to pin in the test: {write_baseline(root, args.write_baseline)}")
        except ValueError as err:
            print(f"refused: {err}", file=sys.stderr)
            return 1
        return 0
    literals = scan_tree(root)
    allowlist = root / ALLOWLIST
    classes = summary(load_rows(allowlist)) if allowlist.exists() else "no allowlist"
    if args.json:
        print(json.dumps({"total": len(literals), "rows": len(group(literals)), "literals": [asdict(x) for x in literals]}, indent=2))
    else:
        print("\n".join(f"{x.file}:{x.line}\t{x.symbol}\t{x.value!r}\t{x.shape}" for x in literals))
        print(f"# {len(literals)} literals in {len(group(literals))} rows; {classes}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
