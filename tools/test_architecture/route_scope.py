"""Local test scope for one delivery route (owner #1045 7506452892); rendered by `impact_report --route rN --format paths`.

Prints what a seat runs locally. It runs nothing and imports no `src` module. Local selection may narrow what a seat runs;
CI never narrows. The route itself is an input: this module does not choose it.

Test sets, over `tests/**/test_*.py` with fully slow-marked files dropped:
R repo-artifact, S source-scan, G golden/pinned, I importers and changed tests, D domain directories (r2).
The SCAN, GOLD_NAME, REPO and GOLD_TXT regexes are copied from the 2026-12-08 delivery-route history study.
"""

import ast
import re
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

from tools.agent_working_paths import STAGING_ARTIFACTS, STORED_ARTIFACTS, TICKETS, posix
from tools.gate_checks.ci_workflow_test_coverage import file_is_fully_slow_marked
from tools.test_architecture import impact_report as impact

ROUTES = ("r0", "r1", "r2", "r3")

SCAN = re.compile(r'''["'](?:\./)?src/|rglob\(\s*["']\*\.py|inspect\.getsource|ROOT\s*/\s*["']src|REPO\w*\s*/\s*["']src|Path\(["']src''')
GOLD_NAME = re.compile(r'golden|characteri|pinned|snapshot|fingerprint|hash', re.I)
REPO = re.compile(r'''["'](?:docs|registries|agent-working|\.github|\.claude|codebase/baselines)/''')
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

NOT_SLOW = '-m "not slow and not extra_slow"'
SLOW_CORPUS_FILE = "tests/unit/worldassembly/test_corpus_diversity.py"

# `--check` of every generated view whose input is a doc, ticket, registry or session file.
GENERATOR_CHECKS = (
    "python3 tools/generate_registry.py --check",
    "python3 tools/mechanism_registry/mechanism_atlas_regenerate.py --check",
    "python3 tools/mechanism_registry/mechanism_capabilities_regenerate.py --check",
    "python3 tools/mechanism_registry/mechanism_wiring_map_classdef.py --check",
    "python3 tools/mechanism_registry/generate_mechanism_priority_view.py --check",
    "python3 -m tools.sessions.generate_agents --check",  # imports `tools.*`: does not run as a script
)
# CI's commands without its reporting flags (`--summary-out`, `--annotate`).
CHANGED_FILE_COMMAND = "git diff --name-only origin/main...HEAD > <changed-file>"
CI_GATE_COMMANDS = (
    "python3 -m codebase.gates.mypy_gate",
    "python3 -m codebase.health check --summary-for <changed-file>",
    "python3 -m codebase.structure.packages validate",
    "python3 -m codebase.structure.import_contracts ci",
)
PASS_RULE = "a pass needs rc 0 AND non-empty output ending in its summary line"

KNOWN_GAPS = (
    "imports through importlib, `python -c` or a subprocess are not followed",
    "a module reached only through tests/helpers or a fixture is not followed",
    "dynamically built paths are not seen",
    "import selection covers src/ and tools/ modules only (not codebase/)",
)


def _strings_and_calls(tree: ast.AST) -> bool:
    """AST half of the source-scan class: `src/` strings, `/ "src"` joins, `rglob("*.py")`, `inspect.getsource`."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.startswith("src/"):
            return True
        if (isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div)
                and isinstance(node.right, ast.Constant) and node.right.value == "src"):
            return True
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "rglob"
                and any(isinstance(a, ast.Constant) and a.value == "*.py" for a in node.args)):
            return True
        if (isinstance(node, ast.Attribute) and node.attr == "getsource"
                and isinstance(node.value, ast.Name) and node.value.id == "inspect"):
            return True
    return False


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
    if (Path(rel_path).stem in CENSUS_PINS or REPO.search(text)
            or any(REPO_ARTIFACT_NAME.search(n) for n in [name, *functions])):
        found.add("R")
    if SCAN.search(text) or (tree is not None and _strings_and_calls(tree)):
        found.add("S")
    if GOLD_NAME.search(name) or GOLD_TXT.search(text):
        found.add("G")
    return found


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
        module = impact._module_of(path)
        if module is None:
            continue
        owners = impact._owners_of(module)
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


def _conditions(route: str, changed: Sequence[str]) -> Dict[str, str]:
    """Set letter -> why it applies to this change; a set that does not apply is absent."""
    src = any(p.startswith("src/") for p in changed)
    tests = any(p.startswith("tests/") for p in changed)
    tools = any(p.startswith("tools/") for p in changed)
    out = {"R": "always from r1"}
    if src or tests:
        out["S"] = "src/ or tests/ changed"
    if src:
        out["G"] = "src/ changed"
    if src or tools or any(_is_test_file(p) for p in changed):
        out["I"] = "src/, tools/ or a test file changed"
    if route == "r2" and src:
        out["D"] = "r2 and src/ changed"
    return out


def select_tests(root: Path, changed: Sequence[str], route: str) -> Tuple[Dict[str, Set[str]], List[str]]:
    """(test path -> set letters, notes) for r1/r2."""
    conditions = _conditions(route, changed)
    index = impact._Index(root)
    picked: Dict[str, Set[str]] = {}
    notes: List[str] = []
    for rel in index.test_imports:
        try:
            text = (root / rel).read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for letter in content_classes(rel, text) & set(conditions):
            picked.setdefault(rel, set()).add(letter)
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
    return {p: s for p, s in picked.items() if p not in slow}, notes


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


def render_paths(root: Path, changed: Sequence[str], route: str) -> str:
    changed = sorted(set(changed))
    lines = ["# step 0: merge current origin/main first", f"# route {route}; {PASS_RULE}"]
    lines += [f"changed {p}" for p in changed]
    commands = check_commands(root, changed)
    notes: List[str] = []
    if route == "r0":
        notes += [f"r0 was given but a Python file changed: {p}" for p in changed if p.endswith(".py")]
    elif route == "r3":
        lines.append("full-path: r3 keeps today's full path; this tool does not narrow it")
        lines.append("# if this change moves a value, also run the slow corpus file (needs an S9 + host slot)")
        commands.append(slow_corpus_command(changed))
    else:
        tests, notes = select_tests(root, changed, route)
        conditions = _conditions(route, changed)
        lines.append(f"# {len(tests)} test file(s)")
        lines += [f"# set {letter}: {sum(letter in s for s in tests.values())} file(s); {why}"
                  for letter, why in conditions.items()]
        lines += [f"test {p}  [{','.join(sorted(tests[p]))}]" for p in sorted(tests)]
        if tests:
            lines.append("# test list: sed -n 's/^test \\([^ ]*\\).*/\\1/p' <this output> > <test-list-file>")
            commands.append(f"pytest -n 1 {NOT_SLOW} $(cat <test-list-file>)")
        if any(p.endswith(".py") for p in changed):
            commands += [CHANGED_FILE_COMMAND, *CI_GATE_COMMANDS]
    lines += [f"cmd {c}" for c in commands]
    lines += [f"note {n}" for n in notes]
    lines += [f"gap {g}" for g in KNOWN_GAPS]
    return "\n".join(lines) + "\n"
