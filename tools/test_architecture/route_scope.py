"""Local test scope for one delivery route (owner #1045 7506452892); rendered by `impact_report --route rN --format paths`.

Prints what a seat runs locally. It runs nothing and imports no `src` module. Local selection may narrow what a seat runs;
CI never narrows. The route itself is an input: this module does not choose it.

Test sets, over `tests/**/test_*.py` with fully slow-marked files dropped:
R repo-artifact, S source-scan, G golden/pinned, I importers and changed tests, D domain directories (r2, r3),
K whole scenario and integration trees for kernel-reached src (r2, r3), F whole trees for a value change (r3).
R is also picked for a test that names a changed path outside src/, S for one that names a changed path under src/.
Run the `cmd` lines; `test` lines record what was picked and why, and are not run a second time.
The GOLD_NAME and GOLD_TXT regexes are copied from the 2026-12-08 delivery-route history study; R and S were
narrowed after measuring what each of its patterns picked (the R/S measurement in this selector's ticket).
"""

import ast
import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

import yaml

from tools.agent_working_paths import AGENT_MONITORING, STAGING_ARTIFACTS, STORED_ARTIFACTS, TICKETS, posix
from tools.gate_checks.ci_workflow_test_coverage import file_is_fully_slow_marked
from tools.test_architecture import impact_report as impact

ROUTES = ("r0", "r1", "r2", "r3")

GOLD_NAME = re.compile(r'golden|characteri|pinned|snapshot|fingerprint|hash', re.I)
GOLD_TXT = re.compile(r'''tests/fixtures|["']fixtures["']|FIXTURES?_DIR|fixtures_dir''')
REPO_ARTIFACT_NAME = re.compile(r"real_corpus|no_drift|up_to_date|in_sync|_pinned")
CENSUS_PINS = ("test_mechanism_registry_completeness_check",)

DOMAIN_TEST_DIRS: Dict[str, Tuple[str, ...]] = {
    "movement": ("tests/unit/movement",),
    "combat": ("tests/unit/combat", "tests/unit/domains/combat_engagement", "tests/integration/combat"),
    "progression": ("tests/unit/progression", "tests/unit/domains/progression", "tests/unit/entity",
                    "tests/unit/entities", "tests/integration/progression", "tests/integration/entities"),
    "economy": ("tests/unit/economy", "tests/unit/resource", "tests/integration/economy"),
    "quests_guild": ("tests/unit/quest",),
}
SCENARIO_DIR = "tests/mechanic_scenarios"

# Owner #1045 7518204695 Q1: these reach behaviour through the kernel, which no import or name rule sees.
KERNEL_REACHED_SRC = ("src/engine/", "src/domains/", "src/kernel/", "src/observability/")
KERNEL_REACHED_TREES = (SCENARIO_DIR, "tests/integration")
# Owner #1045 7506642565: r3 adds these only when a value changes.
VALUE_CHANGE_PREFIXES = ("data/", "config/")
VALUE_CHANGE_TREES = ("tests/unit", "tests/integration", SCENARIO_DIR, "tests/tools")

# Bookkeeping that almost every PR changes; naming it would pick the same tests every time. The monitoring shards and
# the registry name nothing (the r0 generator check and validators cover them); a ticket or staging artifact names only itself.
NAMES_NOTHING = (posix(AGENT_MONITORING) + "/data/", "docs/REGISTRY.yaml")
NAMES_ONLY_ITSELF = (posix(TICKETS) + "/", posix(STAGING_ARTIFACTS) + "/")

NOT_SLOW = '-m "not slow and not extra_slow"'
SLOW_CORPUS_FILE = "tests/unit/worldassembly/test_corpus_diversity.py"

# `--check` of every generated view whose input is a doc, ticket, registry or session file (the doc registry is no longer one: it is not committed).
GENERATOR_CHECKS = (
    "python3 tools/mechanism_registry/mechanism_atlas_regenerate.py --check",
    "python3 tools/mechanism_registry/mechanism_capabilities_regenerate.py --check",
    "python3 tools/mechanism_registry/mechanism_wiring_map_classdef.py --check",
    "python3 tools/mechanism_registry/generate_mechanism_priority_view.py --check",
    "python3 -m tools.sessions.generate_agents --check",  # imports `tools.*`: does not run as a script
)
# Owner #1045 7518204695 Q2: the gate commands and tests/codebase run in a venv of their own. Build it, and rebuild it
# after a uv.lock change: `UV_PROJECT_ENVIRONMENT=<venv dir> uv sync --locked --no-install-project` (it keeps the lint
# group, which the health checks need). Where it is differs per host, so no tracked file names it: the env variable does,
# else an untracked file in the home directory, so every worktree on a host sees it.
SELECTOR_PYTHON_ENV = "ROUTE_SCOPE_PYTHON"
SELECTOR_CONFIG_SHOWN = "~/.config/rpg-sim/route_scope.yaml"
SELECTOR_CONFIG = Path(SELECTOR_CONFIG_SHOWN).expanduser()
SELECTOR_CONFIG_KEY = "selector_python"
NO_SELECTOR_VENV = (
    "selector venv not built: T commands and tests/codebase not runnable; "
    f"set {SELECTOR_PYTHON_ENV}, or {SELECTOR_CONFIG_KEY} in {SELECTOR_CONFIG_SHOWN}"
)
# mypy_gate prints nothing on a pass; its summary file is what proves it ran. The others print their summary.
EXTRA_GATE_FLAGS = {"codebase.gates.mypy_gate": " --summary-out <out-dir>/mypy_gate.summary.md"}

# CI's commands without its reporting flags (`--summary-out`, `--annotate`).
CHANGED_FILE_COMMAND = "git diff --name-only origin/main...HEAD > <changed-file>"
CI_GATE_COMMANDS = (
    "python3 -m codebase.gates.mypy_gate",
    "python3 -m codebase.health check --summary-for <changed-file>",
    "python3 -m codebase.structure.packages validate",
    "python3 -m codebase.structure.import_contracts ci",
)
PASS_RULE = "a pass needs rc 0 AND non-empty output ending in its summary line (mypy_gate: its --summary-out file, new each run)"

KNOWN_GAPS = (
    "imports through importlib, `python -c` or a subprocess are not followed",
    "a module reached only through tests/helpers or a fixture is not followed",
    "dynamically built paths are not seen",
    "import selection covers src/ and tools/ modules only (not codebase/)",
    "a repo-artifact test whose name does not say so, and that names no changed path, is not picked",
    "a source-reading test that neither walks, imports nor names the path is not picked",
    "bookkeeping paths do not trigger naming: monitoring data and docs/REGISTRY.yaml name nothing, tickets and staging artifacts only their own file",
    "a value change is seen only under data/ and config/: tuned constants in src/ need --value-change from the router (or the seat)",
)


def _walks_python_files(tree: ast.AST) -> bool:
    """True for an `rglob("*.py")` call: a test that reads whatever source files exist."""
    return any(
        isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "rglob"
        and any(isinstance(a, ast.Constant) and a.value == "*.py" for a in node.args)
        for node in ast.walk(tree)
    )


def content_classes(rel_path: str, text: str) -> Set[str]:
    """Which of R, S, G one test file belongs to, from its name and content alone."""
    try:
        tree: Optional[ast.AST] = ast.parse(text)
    except SyntaxError:
        tree = None
    name = Path(rel_path).name
    functions = [n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                 and n.name.startswith("test_")] if tree is not None else []
    found: Set[str] = set()
    if Path(rel_path).stem in CENSUS_PINS or any(REPO_ARTIFACT_NAME.search(n) for n in [name, *functions]):
        found.add("R")
    if tree is not None and _walks_python_files(tree):
        found.add("S")
    if GOLD_NAME.search(name) or GOLD_TXT.search(text):
        found.add("G")
    return found


def path_name_patterns(changed: Sequence[str]) -> Dict[str, "re.Pattern[str]"]:
    """Set letter -> a regex for text that names a changed path: R for paths outside src/, S for paths under it.

    A path is named by itself, by itself without its suffix, or by an ancestor directory two or more levels deep
    (`docs/mechanics`, also `docs/mechanics/*.md`). A bare top-level directory never counts, and a directory name
    followed by another file's name is not a mention of the directory. Bookkeeping paths are the exceptions
    (`NAMES_NOTHING`, `NAMES_ONLY_ITSELF`).
    """
    files: Dict[str, Set[str]] = {}
    directories: Dict[str, Set[str]] = {}
    for path in changed:
        if path.startswith(NAMES_NOTHING):
            continue
        letter = "S" if path.startswith("src/") else "R"
        parts = path.split("/")
        files.setdefault(letter, set()).add(path)
        directories.setdefault(letter, set())
        if path.startswith(NAMES_ONLY_ITSELF):
            continue
        if len(parts) > 1 and Path(path).suffix:
            files[letter].add(path[: -len(Path(path).suffix)])
        directories[letter].update("/".join(parts[:i]) for i in range(2, len(parts)))
    out: Dict[str, "re.Pattern[str]"] = {}
    for letter, names in files.items():
        alternatives = [rf"{re.escape(n)}(?![\w-])" for n in sorted(names)]
        alternatives += [rf"{re.escape(d)}(?![\w.-]|/[\w.])" for d in sorted(directories[letter])]
        out[letter] = re.compile(rf"(?<![\w-])(?:{'|'.join(alternatives)})")
    return out


def _tool_or_src_module(path: str) -> Optional[str]:
    if not path.endswith(".py") or not path.startswith(("src/", "tools/")):
        return None
    module = path[:-3].replace("/", ".")
    return module[: -len(".__init__")] if module.endswith(".__init__") else module


def _is_test_file(path: str) -> bool:
    return path.startswith("tests/") and path.endswith(".py") and Path(path).name.startswith("test_")


def domain_dirs(root: Path, changed: Sequence[str]) -> Tuple[List[str], List[str]]:
    """(test directories for the changed src modules, src paths that no directory covers)."""
    dirs: Set[str] = set()
    uncovered: List[str] = []
    for path in changed:
        module = impact.module_of(path)
        if module is None:
            continue
        owners = impact.owners_of(module)
        found: Set[str] = set()
        for owner in owners:
            if owner in DOMAIN_TEST_DIRS:
                found.update((*DOMAIN_TEST_DIRS[owner], SCENARIO_DIR))
        if not owners or "substrate" in owners:
            parts = path.split("/")[1:-1]
            if parts:
                mirror = "/".join(parts[:2]) if parts[0] == "domains" else parts[0]
                found.update((f"tests/unit/{mirror}", f"tests/integration/{mirror}"))
        found = {d for d in found if (root / d).is_dir()}
        if not found:
            uncovered.append(path)
        dirs |= found
    return sorted(dirs), uncovered


def _configured_python() -> str:
    """The config file's interpreter path, or "" when the file or the key is absent."""
    if not SELECTOR_CONFIG.is_file():
        return ""
    loaded = yaml.safe_load(SELECTOR_CONFIG.read_text(encoding="utf-8")) or {}
    return str(loaded.get(SELECTOR_CONFIG_KEY) or "")


def selector_python() -> Optional[str]:
    """The selector venv's interpreter, or None when no such file exists."""
    path = os.environ.get(SELECTOR_PYTHON_ENV, _configured_python())
    return path if path and Path(path).is_file() else None


def is_value_change(changed: Sequence[str], flag: bool = False) -> bool:
    return flag or any(p.startswith(VALUE_CHANGE_PREFIXES) for p in changed)


def tree_lines(root: Path, changed: Sequence[str], route: str, value_change: bool) -> Dict[str, Set[str]]:
    """Whole test directories (path -> set letters) that r2/r3 run in addition to files."""
    out: Dict[str, Set[str]] = {}
    if route in ("r2", "r3") and any(p.startswith(KERNEL_REACHED_SRC) for p in changed):
        for tree in KERNEL_REACHED_TREES:
            out.setdefault(tree, set()).add("K")
    if route == "r3" and is_value_change(changed, value_change):
        for tree in VALUE_CHANGE_TREES:
            out.setdefault(tree, set()).add("F")
    return {d: s for d, s in out.items() if (root / d).is_dir()}


def pytest_groups(root: Path, targets: Sequence[str]) -> List[Tuple[str, List[str]]]:
    """(group name, targets): CI's fast lanes from test.yml, else the top-level tests/ directory, so one command
    does not run the whole list in a single process."""
    lanes = [ln for ln in impact.report.parse_lanes(root / ".github" / "workflows" / "test.yml") if ln["fast"]]
    groups: Dict[str, List[str]] = {}
    for target in targets:
        top = "/".join(target.split("/")[:2])
        if top == "tests/codebase":
            name = top
        else:
            name = next((ln["lane"] for ln in lanes if impact.lane_covers(ln, target)), top)
        groups.setdefault(name, []).append(target)
    return sorted(groups.items())


def _in_selector_venv(python: str, arguments: str) -> str:
    return f"PATH={Path(python).parent}:$PATH {python} {arguments}"


def _conditions(route: str, changed: Sequence[str]) -> Dict[str, str]:
    """Set letter -> why it applies to this change; a set that does not apply is absent."""
    src = any(p.startswith("src/") for p in changed)
    tests = any(p.startswith("tests/") for p in changed)
    tools = any(p.startswith("tools/") for p in changed)
    out = {"R": "always from r1"}
    if src or tests:
        out["S"] = "src/ or tests/ changed"  # a path under src/ is named only when src/ changed
    if src:
        out["G"] = "src/ changed"
    if src or tools or any(_is_test_file(p) for p in changed):
        out["I"] = "src/, tools/ or a test file changed"
    if route in ("r2", "r3") and src:
        out["D"] = "r2/r3 and src/ changed"
    return out


def select_tests(
    root: Path, changed: Sequence[str], route: str
) -> Tuple[Dict[str, Set[str]], List[str], Dict[str, Set[str]]]:
    """(test file -> set letters, notes, test file -> letters it has only by naming a changed path) for r1 to r3."""
    conditions = _conditions(route, changed)
    index = impact.ImportIndex(root)
    picked: Dict[str, Set[str]] = {}
    named: Dict[str, Set[str]] = {}
    patterns = path_name_patterns(changed)
    notes: List[str] = []
    for rel in index.test_imports:
        try:
            text = (root / rel).read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        letters = content_classes(rel, text) & set(conditions)
        mentioned = {letter for letter, pattern in patterns.items() if pattern.search(text)} - letters
        if mentioned:
            named[rel] = mentioned
        if letters | mentioned:
            picked.setdefault(rel, set()).update(letters | mentioned)
    if "I" in conditions:
        for path in changed:
            if _is_test_file(path) and path in index.test_imports:
                picked.setdefault(path, set()).add("I")
            module = _tool_or_src_module(path)
            for rel in index.tests_importing(module) if module else []:
                picked.setdefault(rel, set()).add("I")
    if "D" in conditions:
        dirs, uncovered = domain_dirs(root, changed)
        notes += [f"no domain test directory covers {p}" for p in uncovered]
        for rel in index.test_imports:
            if any(rel.startswith(d + "/") for d in dirs):
                picked.setdefault(rel, set()).add("D")
    slow = sorted(p for p in picked if file_is_fully_slow_marked(root / p))
    notes += [f"fully slow-marked, not in this scope: {p}" for p in slow if p in changed]
    return {p: s for p, s in picked.items() if p not in slow}, notes, named


def check_commands(root: Path, changed: Sequence[str]) -> List[str]:
    """The r0 commands, which every route includes: generator checks, then the validators for changed `.md` files."""
    commands = list(GENERATOR_CHECKS)
    ticket_prefix = posix(TICKETS) + "/"
    prefixes = ("docs/", ticket_prefix, posix(STORED_ARTIFACTS) + "/", posix(STAGING_ARTIFACTS) + "/")
    for path in sorted(changed):
        if path.endswith(".md") and path.startswith(prefixes) and (root / path).is_file():
            commands.append(f"python3 tools/validate_frontmatter.py {path}")
            if path.startswith(ticket_prefix) and Path(path).name.startswith("TCK-"):
                commands.append(f"python3 tools/ticket_field_values.py {path}")
    return commands


def slow_corpus_command(changed: Sequence[str]) -> str:
    worlds = sorted({Path(p.split("/")[2]).stem for p in changed
                     if p.startswith("data/worlds/") and len(p.split("/")) > 2})
    selector = f' -k "{" or ".join(worlds)}"' if worlds else ""
    return f'pytest -n 1 -m "slow or extra_slow" {SLOW_CORPUS_FILE}{selector}'


def render_paths(root: Path, changed: Sequence[str], route: str, value_change: bool = False) -> str:
    changed = sorted(set(changed))
    lines = ["# step 0: merge current origin/main first", f"# route {route}; {PASS_RULE}"]
    lines += [f"changed {p}" for p in changed]
    commands = check_commands(root, changed)
    notes: List[str] = []
    gaps: List[str] = []
    if route == "r0":
        notes += [f"r0 was given but a Python file changed: {p}" for p in changed if p.endswith(".py")]
    else:
        files, notes, named = select_tests(root, changed, route)
        trees = tree_lines(root, changed, route, value_change)
        files = {p: s for p, s in files.items() if not any(p.startswith(d + "/") for d in trees)}
        conditions = _conditions(route, changed)
        if any("K" in s for s in trees.values()):
            conditions["K"] = "kernel-reached src changed"
        if any("F" in s for s in trees.values()):
            conditions["F"] = "value change"
        targets = {**files, **trees}
        if route == "r3":
            lines.append("# r3 = r2 list (+ whole trees and the slow corpus file on a value change)")
        lines.append(f"# {len(files)} test file(s), {len(trees)} whole tree(s)")
        for letter, why in conditions.items():
            line = f"# set {letter}: {sum(letter in s for s in targets.values())} line(s); {why}"
            if letter in ("R", "S"):
                line += f"; {sum(letter in named.get(p, ()) for p in files)} of them by naming a changed path"
            lines.append(line)
        lines += [f"test {p}  [{','.join(sorted(targets[p]))}]" for p in sorted(targets)]
        python = selector_python()
        needs_python = any(p.endswith(".py") for p in changed)
        for name, members in pytest_groups(root, sorted(targets)):
            run = f"-n 1 {NOT_SLOW} {' '.join(members)}"
            if name != "tests/codebase":
                commands.append(f"pytest {run}")
            elif python:
                commands.append(_in_selector_venv(python, f"-m pytest {run}"))
            needs_python = needs_python or name == "tests/codebase"
        if any(p.endswith(".py") for p in changed):
            commands.append(CHANGED_FILE_COMMAND)
            if python:
                for command in CI_GATE_COMMANDS:
                    arguments = command[len("python3 "):] + EXTRA_GATE_FLAGS.get(command.split()[2], "")
                    commands.append(_in_selector_venv(python, arguments))
        if needs_python and not python:
            gaps.append(NO_SELECTOR_VENV)
        if route == "r3" and is_value_change(changed, value_change):
            lines.append("# value change: the slow corpus file needs an S9 + host slot")
            commands.append(slow_corpus_command(changed))
    lines += [f"cmd {c}" for c in commands]
    lines += [f"note {n}" for n in notes]
    lines += [f"gap {g}" for g in (*gaps, *KNOWN_GAPS)]
    return "\n".join(lines) + "\n"
