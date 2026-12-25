"""Re-key the file-level code-health rows of ``event_shapers.py`` to the modules they moved into.

``codebase.health move`` re-keys symbol rows only; these are the rows with no symbol, the ast-grep ``<module>`` row and the
jscpd row. Every new ceiling is the value measured by the scan, and no (tool, rule) sum over the old and new files rises.
Run from the repo root: python3 rekey.py <scan-dir>
"""
import collections
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, ".")
from codebase.health import scan
from codebase.health.registry import load_rows, write_rows

REGISTRY = Path("codebase/baselines/code_health_exceptions.jsonl")
OLD = "src/observability/event_shapers.py"
NEW = "src/observability/shapers/"


def ours(path):
    return path == OLD or path.startswith(NEW)


def file_level(symbol):
    return symbol is None or symbol == "<module>" or symbol.startswith("dup:")


rows = load_rows(REGISTRY)
findings = scan.collect_findings(Path(sys.argv[1]), Path(".").resolve(), "src", scan.ALL_TOOLS)
moved = [f for f in findings if ours(f.file) and file_level(f.symbol)]
old_rows = {(r.tool, r.rule): r for r in rows if r.file == OLD and file_level(r.symbol)}
sums = collections.Counter()
for f in moved:
    sums[(f.tool, f.rule)] += f.value
for key, total in sums.items():
    assert key in old_rows and total <= old_rows[key].ceiling, (key, total)

kept = [r for r in rows if not (r.file == OLD and file_level(r.symbol))]
for f in moved:
    source = old_rows[(f.tool, f.rule)]
    kept.append(replace(source, file=f.file, symbol=f.symbol, value=f.value, ceiling=f.value))
write_rows(REGISTRY, kept)
for key, row in sorted(old_rows.items()):
    where = ", ".join(f"{f.file.removeprefix('src/observability/')} {f.value}" for f in moved if (f.tool, f.rule) == key)
    print(f"{key[0]} {key[1]}: {row.ceiling} -> {sums[key]} ({where or 'row removed'})")
