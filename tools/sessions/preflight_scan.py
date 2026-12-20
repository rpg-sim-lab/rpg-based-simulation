"""Static allowlist of tests/tools files that never reach ``src`` (TCK-20261220-PREFLIGHT-ALLOWLIST-NO-SRC-IMPORT).

The scan only parses source with ``ast``: it never imports, executes or writes anything. A test file is allowlisted
only when its import closure over repository modules (its own imports, plus every ``conftest.py`` pytest loads for it)
never reaches ``src`` or a heavy third-party module and contains no dynamic-import construct. Anything the scan cannot
resolve statically disqualifies the file: unknown means not allowlisted.

Output (``--json``): ``{"allowlisted": [...], "excluded": [{"path", "reasons"}], "counts": {...}}``, sorted by path.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path

HEAVY_MODULES = frozenset(
    {"numpy", "pandas", "scipy", "torch", "tensorflow", "matplotlib", "sklearn", "networkx", "numba", "PIL", "cv2"}
)
FORBIDDEN_ROOTS = frozenset({"src"}) | HEAVY_MODULES
DYNAMIC_CALLS = frozenset({"import_module", "__import__", "run_module", "run_path", "importorskip"})
SUBPROCESS_CALLS = frozenset({"run", "Popen", "call", "check_call", "check_output"})
DEFAULT_TEST_DIR = Path("tests") / "tools"


@dataclass
class ModuleInfo:
    """What one source file imports statically and which unknown constructs it contains."""

    imports: list[str] = field(default_factory=list)
    unknowns: list[str] = field(default_factory=list)


def _call_name(node: ast.Call) -> str:
    func = node.func
    if isinstance(func, ast.Attribute):
        return func.attr
    if isinstance(func, ast.Name):
        return func.id
    return ""


def _launches_python(node: ast.Call) -> bool:
    for child in ast.walk(node):
        if isinstance(child, ast.Attribute) and child.attr == "executable":
            return True
        if isinstance(child, ast.Constant) and isinstance(child.value, str):
            text = child.value.strip()
            if text.startswith(("python", "-m")) or text == "-c" or text.endswith(".py"):
                return True
    return False


def _resolve_relative(module: str | None, level: int, package: str) -> str:
    parts = package.split(".") if package else []
    base = parts[: len(parts) - (level - 1)] if level > 1 else parts
    return ".".join([*base, *([module] if module else [])])


def parse_module(path: Path, package: str) -> ModuleInfo:
    """Collect dotted import targets and unknown constructs of ``path`` without executing it."""
    info = ModuleInfo()
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (SyntaxError, UnicodeDecodeError, ValueError) as error:
        info.unknowns.append(f"unparseable source ({type(error).__name__})")
        return info
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            info.imports.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            target = _resolve_relative(node.module, node.level, package) if node.level else (node.module or "")
            info.imports.append(target)
            info.imports.extend(f"{target}.{alias.name}" for alias in node.names if alias.name != "*")
        elif isinstance(node, ast.Call):
            name = _call_name(node)
            if name in DYNAMIC_CALLS:
                info.unknowns.append(f"dynamic import ({name})")
            elif name in SUBPROCESS_CALLS and _launches_python(node):
                info.unknowns.append(f"subprocess launches python ({name})")
        elif isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "pytest_plugins" for target in node.targets
        ):
            info.unknowns.append("pytest_plugins")
    return info


class RepoScan:
    """Import-closure scan over one repository root."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self._infos: dict[Path, ModuleInfo] = {}
        self._conftest_verdicts: dict[Path, list[str]] = {}

    def _module_file(self, dotted: str) -> list[Path]:
        """Repository files executed when ``dotted`` is imported: the module and every parent package ``__init__``."""
        files: list[Path] = []
        if not dotted:
            return files
        parts = dotted.split(".")
        for end in range(1, len(parts) + 1):
            base = self.root.joinpath(*parts[:end])
            if (base / "__init__.py").is_file():
                files.append(base / "__init__.py")
            elif end == len(parts) and base.with_suffix(".py").is_file():
                files.append(base.with_suffix(".py"))
            elif end < len(parts):
                break
        return files

    def _package_of(self, path: Path) -> str:
        rel = path.relative_to(self.root).with_suffix("")
        return ".".join(rel.parts[:-1])

    def _info(self, path: Path) -> ModuleInfo:
        if path not in self._infos:
            self._infos[path] = parse_module(path, self._package_of(path))
        return self._infos[path]

    def _verdict(self, roots: list[Path]) -> list[str]:
        """Reasons the closure of ``roots`` is not clean; empty means clean."""
        reasons: list[str] = []
        parent: dict[Path, Path | None] = {root: None for root in roots}
        queue: deque[Path] = deque(roots)
        while queue:
            current = queue.popleft()
            info = self._info(current)
            chain = self._chain(parent, current)
            for unknown in info.unknowns:
                reasons.append(f"{unknown} in {chain}")
            for dotted in info.imports:
                top = dotted.split(".")[0]
                if top in FORBIDDEN_ROOTS:
                    kind = "src" if top == "src" else f"heavy module {top}"
                    reasons.append(f"reaches {kind} via {chain} -> import {dotted}")
                    continue
                for found in self._module_file(dotted):
                    if found not in parent:
                        parent[found] = current
                        queue.append(found)
        return sorted(set(reasons))

    def _chain(self, parent: dict[Path, Path | None], node: Path) -> str:
        names: list[str] = []
        walker: Path | None = node
        while walker is not None:
            names.append(walker.relative_to(self.root).as_posix())
            walker = parent[walker]
        return " -> ".join(reversed(names))

    def _conftests_for(self, test_file: Path) -> list[Path]:
        found: list[Path] = []
        directory = test_file.parent
        while True:
            candidate = directory / "conftest.py"
            if candidate.is_file():
                found.append(candidate)
            if directory == self.root or directory == directory.parent:
                break
            directory = directory.parent
        return sorted(found)

    def classify(self, test_file: Path) -> list[str]:
        """Reasons ``test_file`` is excluded: its own closure, plus any conftest.py it runs under."""
        own = self._verdict([test_file])
        return sorted(set(own + self.conftest_reasons(test_file)))

    def conftest_reasons(self, test_file: Path) -> list[str]:
        """Reasons contributed by the conftest.py files pytest loads for ``test_file``."""
        conftest_reasons: list[str] = []
        for conftest in self._conftests_for(test_file):
            rel = conftest.relative_to(self.root).as_posix()
            if conftest not in self._conftest_verdicts:
                self._conftest_verdicts[conftest] = self._verdict([conftest])
            conftest_reasons.extend(f"conftest {rel}: {reason}" for reason in self._conftest_verdicts[conftest])
        return conftest_reasons

    def scan(self, test_dir: Path = DEFAULT_TEST_DIR) -> dict[str, object]:
        """Classify every ``*.py`` test file under ``test_dir`` (``conftest.py`` and helpers included as roots only)."""
        allowlisted: list[str] = []
        excluded: list[dict[str, object]] = []
        base = self.root / test_dir
        for path in sorted(p for p in base.rglob("test_*.py") if "__pycache__" not in p.parts):
            rel = path.relative_to(self.root).as_posix()
            own = self._verdict([path])
            reasons = sorted(set(own + self.conftest_reasons(path)))
            if reasons:
                excluded.append({"path": rel, "reasons": reasons, "own_closure_clean": not own})
            else:
                allowlisted.append(rel)
        return {
            "allowlisted": allowlisted,
            "excluded": excluded,
            "counts": {
                "allowlisted": len(allowlisted),
                "excluded": len(excluded),
                "excluded_only_by_conftest": sum(1 for entry in excluded if entry["own_closure_clean"]),
            },
        }


def reason_histogram(result: dict[str, object]) -> dict[str, int]:
    """Count excluded files per reason kind, each file once per kind (for a human summary)."""
    counts: dict[str, int] = {}
    excluded = result["excluded"]
    assert isinstance(excluded, list)
    for entry in excluded:
        kinds = {str(reason).split(" via ")[0].split(" in ")[0] for reason in entry["reasons"]}
        for kind in kinds:
            counts[kind] = counts.get(kind, 0) + 1
    return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))


def main(argv: list[str] | None = None) -> int:
    """CLI: print the scan result as JSON (``--summary`` prints counts only)."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--test-dir", type=Path, default=DEFAULT_TEST_DIR)
    parser.add_argument("--summary", action="store_true", help="print counts and top reasons only")
    args = parser.parse_args(argv)
    result = RepoScan(args.root).scan(args.test_dir)
    if args.summary:
        result = {"counts": result["counts"], "top_reasons": reason_histogram(result)}
    json.dump(result, sys.stdout, indent=2, sort_keys=True)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
