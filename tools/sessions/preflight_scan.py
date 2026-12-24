"""Static allowlist of tests/tools files that never reach ``src`` (TCK-20261220-PREFLIGHT-ALLOWLIST-NO-SRC-IMPORT).

The scan only parses source with ``ast``: it never imports, executes or writes anything. A test file is allowlisted
only when its import closure over repository modules (its own imports, plus every ``conftest.py`` pytest loads for it)
never reaches ``src`` or a heavy third-party module, contains no dynamic-import construct and launches no process other
than a literal ``git``/``du``/``df``/``tar``/``sleep`` command. Anything the scan cannot resolve statically disqualifies
the file: unknown means not allowlisted. One exception: in ``tests/conftest.py`` alone, imports inside function bodies do
not count, because the runner sets ``RPG_BLOCK_SRC_IMPORT`` and that conftest then refuses any ``src`` import at run time.

Output (``--json``): ``{"allowlisted": [...], "excluded": [{"path", "reasons"}], "counts": {...}}``, sorted by path.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from collections import deque
from collections.abc import Iterator
from dataclasses import dataclass, field
from pathlib import Path

HEAVY_MODULES = frozenset(
    {"numpy", "pandas", "scipy", "torch", "tensorflow", "matplotlib", "sklearn", "networkx", "numba", "PIL", "cv2"}
)
PROCESS_POOL_MODULES = frozenset({"multiprocessing", "pty", "concurrent.futures.ProcessPoolExecutor"})
FORBIDDEN_ROOTS = frozenset({"src"}) | HEAVY_MODULES
DYNAMIC_CALLS = frozenset(
    {"import_module", "__import__", "run_module", "run_path", "importorskip", "spec_from_file_location"}
)
SYS_PATH_DIRS = ("tools", "tests", "codebase")  # where a test may point sys.path at and then import a bare name
RUNPY_CALLS = frozenset({"run_module", "run_path"})
SUBPROCESS_CALLS = frozenset({"run", "Popen", "call", "check_call", "check_output"})
SHELL_CALLS = frozenset({"getoutput", "getstatusoutput"})
OS_LAUNCH_PREFIXES = ("system", "popen", "exec", "spawn", "posix_spawn")
ASYNC_LAUNCHES = frozenset({"create_subprocess_exec", "create_subprocess_shell", "subprocess_exec", "subprocess_shell"})
ALLOWED_PROGRAMS = frozenset({"git", "du", "df", "tar", "sleep"})
GIT_HOOK_NAMES = frozenset(
    """applypatch-msg pre-applypatch post-applypatch pre-commit pre-merge-commit prepare-commit-msg commit-msg
    post-commit pre-rebase post-checkout post-merge pre-push pre-receive proc-receive post-receive post-update
    reference-transaction push-to-checkout pre-auto-gc post-rewrite sendemail-validate fsmonitor-watchman
    post-index-change""".split()
)
# Git settings that make git start a program; compared without case, as git does.
GIT_RUNS_A_PROGRAM = re.compile(
    r"core\.hookspath|core\.fsmonitor|core\.sshcommand|ext::|\balias\."
    r"|\bmerge\.[^\s=]+\.driver\b|\bdiff\.[^\s=]+\.(?:command|textconv)\b|\bfilter\.[^\s=]+\.(?:clean|smudge|process)\b"
)
ROOT_CONFTEST = Path("tests") / "conftest.py"
DEFAULT_TEST_DIR = Path("tests") / "tools"


@dataclass
class ModuleInfo:
    """What one source file imports statically and which unknown constructs it contains."""

    imports: list[str] = field(default_factory=list)
    unknowns: list[str] = field(default_factory=list)


def _resolve_relative(module: str | None, level: int, package: str) -> str:
    parts = package.split(".") if package else []
    base = parts[: len(parts) - (level - 1)] if level > 1 else parts
    return ".".join([*base, *([module] if module else [])])


def _load_time_nodes(tree: ast.AST) -> Iterator[ast.AST]:
    """Nodes that run when the module is loaded: everything except function and lambda bodies."""
    stack: list[ast.AST] = [tree]
    while stack:
        node = stack.pop()
        yield node
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            stack.extend([*node.decorator_list, node.args, *([node.returns] if node.returns else [])])
        elif isinstance(node, ast.Lambda):
            stack.append(node.args)
        else:
            stack.extend(ast.iter_child_nodes(node))


def _import_targets(node: ast.Import | ast.ImportFrom, package: str) -> list[str]:
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    target = _resolve_relative(node.module, node.level, package) if node.level else (node.module or "")
    return [target, *(f"{target}.{alias.name}" for alias in node.names if alias.name != "*")]


def _dotted(node: ast.expr, aliases: dict[str, str]) -> str:
    """The dotted name of a name or attribute chain, with import aliases resolved; empty for anything else."""
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return ""
    return ".".join([aliases.get(node.id, node.id), *reversed(parts)])


def _import_aliases(tree: ast.AST) -> dict[str, str]:
    """Local name -> imported dotted name, for every absolute import in the file."""
    aliases: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            aliases.update({alias.asname: alias.name for alias in node.names if alias.asname})
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            aliases.update({alias.asname or alias.name: f"{node.module}.{alias.name}" for alias in node.names})
    return aliases


def _program_of(node: ast.expr) -> str | None:
    """The literal first element of a command list (also for ``[...] + more``); None when it is not a literal."""
    while isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        node = node.left
    if isinstance(node, (ast.List, ast.Tuple)) and node.elts:
        first = node.elts[0]
        if isinstance(first, ast.Constant) and isinstance(first.value, str):
            return first.value
    return None


def _is_allowed_command(node: ast.Call) -> bool:
    keywords = {keyword.arg: keyword.value for keyword in node.keywords}
    if "executable" in keywords or None in keywords:
        return False
    command = node.args[0] if node.args else keywords.get("args")
    return command is not None and _program_of(command) in ALLOWED_PROGRAMS


def _launch_name(dotted: str) -> str:
    """The launcher ``dotted`` refers to (``subprocess.run``, ``os.system`` ...); empty when it is none."""
    module, _, name = dotted.rpartition(".")
    owner = module.rpartition(".")[2]
    if owner == "subprocess" and name in SUBPROCESS_CALLS | SHELL_CALLS:
        return f"subprocess.{name}"
    if owner == "os" and name.startswith(OS_LAUNCH_PREFIXES):
        return f"os.{name}"
    if name in ASYNC_LAUNCHES:
        return name
    return ""


def _annotation_nodes(tree: ast.AST) -> set[int]:
    """Ids of every node inside a type annotation: naming ``subprocess.Popen`` there launches nothing."""
    found: set[int] = set()
    for node in ast.walk(tree):
        for hint in (getattr(node, "annotation", None), getattr(node, "returns", None)):
            if isinstance(hint, ast.expr):
                found.update(id(child) for child in ast.walk(hint))
    return found


def _launch_unknowns(tree: ast.AST, aliases: dict[str, str]) -> list[str]:
    """Process launches that are not provably one of the allowed programs."""
    unknowns: list[str] = []
    called = _annotation_nodes(tree)  # not launches either
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            called.add(id(node.func))
            launch = _launch_name(_dotted(node.func, aliases))
            module, _, name = launch.partition(".")
            if launch and not (module == "subprocess" and name in SUBPROCESS_CALLS and _is_allowed_command(node)):
                unknowns.append(f"process launch not on the allowed list ({launch})")
        elif isinstance(node, (ast.Name, ast.Attribute)) and id(node) not in called:
            # ast.walk is breadth-first: a Call is visited before its func, so `called` is already filled.
            launch = _launch_name(_dotted(node, aliases))
            if launch and isinstance(node.ctx, ast.Load):
                unknowns.append(f"process launcher used as a value ({launch})")
    return unknowns


def _git_program_starts(tree: ast.AST) -> list[str]:
    """String constants naming a git hook or a setting through which git starts a program; docstrings are skipped."""
    prose = {id(node.value) for node in ast.walk(tree) if isinstance(node, ast.Expr)}
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in prose:
            text = node.value.casefold()
            name = text.rsplit("/", 1)[-1]
            setting = GIT_RUNS_A_PROGRAM.search(text)
            if name in GIT_HOOK_NAMES or text.endswith("hooks/update"):  # "update" alone is an ordinary word
                found.append(f"git may start a program (hook name {name})")
            elif setting:
                found.append(f"git may start a program (setting {setting.group(0)})")
    return found


def parse_module(path: Path, package: str, load_time_only: bool = False) -> ModuleInfo:
    """Collect dotted import targets and unknown constructs of ``path`` without executing it.

    ``load_time_only`` (the root conftest only) counts imports and dynamic imports that run at load, not those in
    function bodies; the runtime block covers the rest. Process launches are always read from the whole file.
    """
    info = ModuleInfo()
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    except (SyntaxError, UnicodeDecodeError, ValueError) as error:
        info.unknowns.append(f"unparseable source ({type(error).__name__})")
        return info
    aliases = _import_aliases(tree)
    imports_runpy = any(name == "runpy" or name.startswith("runpy.") for name in aliases.values())
    for node in _load_time_nodes(tree) if load_time_only else ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            targets = _import_targets(node, package)
            info.imports.extend(targets)
            imports_runpy = imports_runpy or "runpy" in targets
    for node in _load_time_nodes(tree) if load_time_only else ast.walk(tree):
        if isinstance(node, ast.Call):
            name = _dotted(node.func, aliases).rpartition(".")[2] or getattr(node.func, "attr", "")
            if name in DYNAMIC_CALLS and not (load_time_only and name in RUNPY_CALLS and not imports_runpy):
                info.unknowns.append(f"dynamic import ({name})")
        elif isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id == "pytest_plugins" for target in node.targets
        ):
            info.unknowns.append("pytest_plugins")
    info.unknowns.extend(_launch_unknowns(tree, aliases))
    info.unknowns.extend(_git_program_starts(tree))
    return info


def _is_process_pool(dotted: str) -> bool:
    return dotted in PROCESS_POOL_MODULES or dotted.split(".")[0] in PROCESS_POOL_MODULES


class RepoScan:
    """Import-closure scan over one repository root."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve()
        self._infos: dict[Path, ModuleInfo] = {}
        self._name_bases: dict[str, list[Path]] | None = None
        self._conftest_verdicts: dict[Path, list[str]] = {}

    def _bases_of(self, top: str) -> list[Path]:
        """Directories under `SYS_PATH_DIRS` that hold a module or package called ``top``."""
        if self._name_bases is None:
            index: dict[str, set[Path]] = {}
            for name in SYS_PATH_DIRS:
                for path in (self.root / name).rglob("*.py"):
                    index.setdefault(path.stem, set()).add(path.parent)
                    index.setdefault(path.parent.name, set()).add(path.parent.parent)
            self._name_bases = {key: sorted(value) for key, value in index.items()}
        return self._name_bases.get(top, [])

    def _module_files(self, dotted: str) -> list[Path]:
        """Every repository file ``dotted`` may execute: from the root, else from any directory a test may add to sys.path."""
        found = self._module_file(dotted, self.root)
        top = dotted.split(".")[0]
        if found or top in sys.stdlib_module_names:
            return found
        return sorted({path for base in self._bases_of(top) for path in self._module_file(dotted, base)})

    def _module_file(self, dotted: str, search_from: Path) -> list[Path]:
        """Files executed when ``dotted`` is imported from ``search_from``: the module and every parent ``__init__``."""
        files: list[Path] = []
        if not dotted:
            return files
        parts = dotted.split(".")
        for end in range(1, len(parts) + 1):
            base = search_from.joinpath(*parts[:end])
            if (base / "__init__.py").is_file():
                files.append(base / "__init__.py")
            elif end == len(parts) and base.with_suffix(".py").is_file():
                files.append(base.with_suffix(".py"))
            elif end < len(parts) and not base.is_dir():  # a directory without __init__.py is a namespace package
                break
        return files

    def _package_of(self, path: Path) -> str:
        rel = path.relative_to(self.root).with_suffix("")
        return ".".join(rel.parts[:-1])

    def _info(self, path: Path) -> ModuleInfo:
        if path not in self._infos:
            load_time_only = path == self.root / ROOT_CONFTEST
            self._infos[path] = parse_module(path, self._package_of(path), load_time_only)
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
            reasons.extend(
                f"process pool import {dotted} in {chain}" for dotted in info.imports if _is_process_pool(dotted)
            )
            for unknown in info.unknowns:
                reasons.append(f"{unknown} in {chain}")
            for dotted in info.imports:
                top = dotted.split(".")[0]
                if top in FORBIDDEN_ROOTS:
                    kind = "src" if top == "src" else f"heavy module {top}"
                    reasons.append(f"reaches {kind} via {chain} -> import {dotted}")
                    continue
                for found in self._module_files(dotted):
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
