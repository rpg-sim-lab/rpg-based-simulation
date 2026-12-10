"""Pick a change's delivery route (R0-R3) from its diff and say why, report-only.

TCK-20261208-DELIVERY-ROUTE-SELECT-REPORT-ONLY. The route is the heaviest trigger that fires; triggers, caps and
levels are data (`delivery_routes.yaml`). Every file is read with `git show <rev>:<path>`, never from the working
tree, so a local run and the CI run of the same commits agree. Nothing here blocks: the exit code is 0 unless
`--expect` names a lighter route than the computed one (3) or the data file is unusable (2).

A read that fails is reported in `unknown`, and the route is then a lower bound ("at least R<n>").
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Callable, Iterable, Optional

import yaml

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.append(str(_REPO_ROOT))
from tools.agent_working_paths import TICKETS, posix  # noqa: E402
from tools.delivery.pr_status import CommandResult, default_run_command  # noqa: E402
from tools.gate_checks.changed_files import is_excluded  # noqa: E402
from tools.generate_registry import _strip_frontmatter, parse_body_section  # noqa: E402
from tools.mechanism_registry.registry import parse_implemented_by_entry  # noqa: E402

CONFIG_PATH = Path(__file__).resolve().with_name("delivery_routes.yaml")
ROUTES = ("R0", "R1", "R2", "R3")
INFO = "info"
TRIGGER_NAMES = ("parity_symbol_pair", "mechanisms", "test_weakening")  # the triggers whose level is data
TRIGGER_LEVELS = {"r3": "R3", "r2": "R2", "info": INFO}
MECHANISMS_PATH = "registries/mechanisms.yaml"
LEDGER_DIR = "docs/parity_ledger/"
JUDGEMENT_NOTE = ("Whether the Covers class is the right generalisation and whether the second input differs in kind "
                  "is for the reviewer.")
GREP_LIMIT_NOTE = "A test that builds a module's path from parts is not found by these patterns."

_SRC_PATH_RE = re.compile(r"src/[A-Za-z0-9_/]+\.py")
_BACKTICK_SYMBOL_RE = re.compile(r"`([A-Za-z_][A-Za-z0-9_.]*)(?:\(\))?`")
_COLON_SYMBOL_RE = re.compile(r"(?::\d+(?:-\d+)?)?::([A-Za-z_][A-Za-z0-9_.]*)")
_HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", re.MULTILINE)
_COVERS_RE = re.compile(r"^\s*(?:[-*]\s+)?Covers:[ \t]*\S", re.MULTILINE)
_SKIP_MARKERS = frozenset({"skip", "skipif", "xfail"})
_DEF_NODES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)

Spans = list  # of (first_line, last_line)


@dataclass(frozen=True)
class Options:
    """How a computation reads and what it adds; the defaults are the CLI's."""

    run_command: Callable = default_run_command
    config: Optional[dict] = None  # None: the shipped data file
    with_details: bool = True  # False: skip the checks and the test grep (the one-line hooks do not print them)


class RouteError(RuntimeError):
    """The diff itself could not be read, so no route can be computed."""


@dataclass(frozen=True)
class Reason:
    """One trigger that fired: the route it asks for (or `info`), its name and what it saw."""

    level: str
    trigger: str
    detail: str

    def text(self) -> str:
        """The reason as one line."""
        return f"{self.level}: {self.trigger} {self.detail}".rstrip()


@dataclass(frozen=True)
class Change:
    """One changed path of the diff, with its added plus deleted line count."""

    path: str
    old_path: str
    status: str  # A, M, D, R, C, T
    lines: int


@dataclass
class RouteResult:
    """The computed route with everything the report prints."""
    route: str
    reasons: list = field(default_factory=list)
    unknown: list = field(default_factory=list)
    checks: dict = field(default_factory=dict)
    grep: list = field(default_factory=list)  # [{"module", "patterns", "hits"}]
    selector: str = "r0"

    @property
    def label(self) -> str:
        """The route, as a lower bound when a trigger could not be read."""
        return f"at least {self.route}" if self.unknown else self.route


def load_config(path: Path = CONFIG_PATH) -> dict:
    """Read the route data file; a missing key raises ValueError instead of taking a default."""
    data = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    required = {"caps": ("r1_src", "r1_files", "r3_src"), "triggers": TRIGGER_NAMES, "routes": ROUTES}
    for key in ("r0_prefixes", "r3_prefixes", "r3_files", "r2_prefixes", *required):
        if not isinstance(data, dict) or key not in data:
            raise ValueError(f"{path}: missing key {key!r}")
    for key, names in required.items():
        missing = [n for n in names if n not in data[key]]
        if missing:
            raise ValueError(f"{path}: {key} is missing {missing}")
    bad = {name: data["triggers"][name] for name in TRIGGER_NAMES if data["triggers"][name] not in TRIGGER_LEVELS}
    if bad:
        raise ValueError(f"{path}: triggers must be one of {sorted(TRIGGER_LEVELS)}, got {bad}")
    config: dict = data
    return config


def trigger_level(config: dict, name: str) -> str:
    """The level a data-driven trigger asks for: `R3`, `R2`, or `info` (printed, never changes the route)."""
    return TRIGGER_LEVELS[config["triggers"][name]]


def heaviest(reasons: Iterable[Reason]) -> str:
    """The heaviest route any reason asks for; `info` reasons never count."""
    return max((r.level for r in reasons if r.level in ROUTES), key=ROUTES.index, default="R0")


# --------------------------------------------------------------------------- path and size triggers


def src_layer(path: str) -> str:
    """The layer of a src path; each `src/domains/<x>` is its own."""
    parts = path.split("/")
    if len(parts) > 3 and parts[1] == "domains":
        return "/".join(parts[:3])
    return "/".join(parts[:2]) if len(parts) > 2 else "src"


def _is_migration(path: str) -> bool:
    return "migration" in path.rsplit("/", 1)[-1] or "/migrations/" in path


def _path_reasons(path: str, config: dict) -> list:
    out = []
    if path.startswith(tuple(config["r3_prefixes"])):
        out.append(Reason("R3", "path", path))
    elif path in config["r3_files"]:
        out.append(Reason("R3", "durable state", path))
    elif _is_migration(path) and not path.startswith(tuple(config["r0_prefixes"])):
        out.append(Reason("R3", "migration", path))
    if path.startswith(tuple(config["r2_prefixes"])):
        out.append(Reason("R2", "path", path))
    return out


def _size_reasons(src_py: list, src_lines: int, config: dict) -> list:
    caps, out = config["caps"], []
    if src_lines > caps["r3_src"]:
        out.append(Reason("R3", "src lines", f"{src_lines} > {caps['r3_src']}"))
    elif src_lines > caps["r1_src"]:
        out.append(Reason("R2", "src lines", f"{src_lines} > {caps['r1_src']}"))
    if len(src_py) > caps["r1_files"]:
        out.append(Reason("R2", "src files", f"{len(src_py)} > {caps['r1_files']}"))
    layers = sorted({src_layer(p) for p in src_py})
    if len(layers) > 1:
        out.append(Reason("R2", "src layers", ", ".join(layers)))
    return out


def path_and_size_reasons(paths: list, src_lines: int, config: dict) -> list:
    """The triggers that need only the changed path names and the src line count (the replay fixture uses this)."""
    out = [r for p in paths for r in _path_reasons(p, config)]
    out += _size_reasons([p for p in paths if p.startswith("src/") and p.endswith(".py")], src_lines, config)
    other = [p for p in paths if not p.startswith(tuple(config["r0_prefixes"]))]
    if other:
        out.append(Reason("R1", "non-doc change", other[0]))
    return out


# --------------------------------------------------------------------------- git reads


class Repo:
    """The git reads one route computation needs, between the merge base and the head."""

    def __init__(self, root: Path, base: Optional[str], head: str, run_command: Callable) -> None:
        self.root, self.head, self._run = Path(root), head, run_command
        merge_base = self.git("merge-base", base or "origin/main", head)
        if merge_base is None or not merge_base.strip():
            raise RouteError(f"no merge base of {base or 'origin/main'} and {head}")
        self.base = merge_base.strip()

    def git(self, *args: str) -> Optional[str]:
        """Stdout of one git command in the root, or None when it failed."""
        result: CommandResult = self._run(["git", "-C", str(self.root), *args])
        return result.stdout if result.returncode == 0 else None

    def show(self, rev: str, path: str) -> Optional[str]:
        """A file's text at a revision, or None."""
        return self.git("show", f"{rev}:{path}")

    def changes(self) -> list:
        """Every changed path but run bookkeeping, with renames followed."""
        names = self.git("diff", "--name-status", "-z", "-M", self.base, self.head)
        stats = self.git("diff", "--numstat", "-z", "-M", self.base, self.head)
        if names is None or stats is None:
            raise RouteError(f"git diff {self.base}..{self.head} failed")
        counts = parse_numstat(stats)
        return [Change(path, old, status, counts.get(path, 0))
                for status, old, path in parse_name_status(names) if not is_excluded(path)]

    def hunks(self, change: Change) -> "tuple[Spans, Spans]":
        """(old-side, new-side) changed line ranges of one file; a failed read raises RouteError."""
        diff = self.git("diff", "-U0", "-M", self.base, self.head, "--", change.old_path, change.path)
        if diff is None:
            raise RouteError(f"git diff of {change.path} failed")
        return parse_hunks(diff)


def parse_name_status(text: str) -> list:
    """(status letter, old path, new path) from `git diff --name-status -z`."""
    tokens, out, i = [t for t in text.split("\0") if t], [], 0
    while i < len(tokens):
        status = tokens[i][0]
        width = 3 if status in "RC" else 2
        out.append((status, tokens[i + 1], tokens[i + width - 1]))
        i += width
    return out


def parse_numstat(text: str) -> dict:
    """New path -> added plus deleted lines from `git diff --numstat -z` (binary files count 0)."""
    tokens, out, i = text.split("\0"), {}, 0
    while i < len(tokens) and tokens[i]:
        added, deleted, path = tokens[i].split("\t", 2)
        i += 1
        if not path:  # a rename: the old and new paths follow as their own tokens
            path, i = tokens[i + 1], i + 2
        out[path] = sum(int(n) for n in (added, deleted) if n.isdigit())
    return out


def parse_hunks(diff: str) -> "tuple[Spans, Spans]":
    """(old-side, new-side) ranges; a pure deletion keeps its position on the new side, a pure insertion has none old."""
    old, new = [], []
    for match in _HUNK_RE.finditer(diff):
        a, b, c, d = (int(g) if g is not None else 1 for g in match.groups())
        if b:
            old.append((a, a + b - 1))
        new.append((c, c + max(d, 1) - 1))
    return old, new


def _parse(source: Optional[str]) -> Optional[ast.Module]:
    if source is None:
        return None
    try:
        return ast.parse(source)
    except (SyntaxError, ValueError):
        return None


def symbol_spans(tree: ast.Module) -> dict:
    """Every def and class name -> its line ranges, decorators included."""
    spans: dict = {}
    for node in ast.walk(tree):
        if isinstance(node, _DEF_NODES):
            first = min([node.lineno, *(d.lineno for d in node.decorator_list)])
            spans.setdefault(node.name, []).append((first, node.end_lineno or node.lineno))
    return spans


def overlaps(a: Spans, b: Spans) -> bool:
    """Whether any line range of one list meets any of the other."""
    return any(x0 <= y1 and y0 <= x1 for x0, x1 in a for y0, y1 in b)


# --------------------------------------------------------------------------- parity-cited symbols


def evidence_citations(evidence: str) -> "tuple[dict, dict]":
    """(backtick symbols, `path::symbol` symbols) per src path; each path owns the text up to the next path."""
    backtick: dict = {}
    colon: dict = {}
    hits = list(_SRC_PATH_RE.finditer(evidence))
    for i, hit in enumerate(hits):
        segment = evidence[hit.end(): hits[i + 1].start() if i + 1 < len(hits) else len(evidence)]
        names = {s.split(".")[-1] for s in _BACKTICK_SYMBOL_RE.findall(segment) if not s.startswith("src/")}
        if names:
            backtick.setdefault(hit.group(0), set()).update(names)
        match = _COLON_SYMBOL_RE.match(segment)
        if match:
            colon.setdefault(hit.group(0), set()).add(match.group(1).rstrip(".").split(".")[-1])
    return backtick, colon


def _values_of(data: object, key: str) -> Iterable:
    if isinstance(data, dict):
        if key in data:
            yield data[key]
        for value in data.values():
            yield from _values_of(value, key)
    elif isinstance(data, list):
        for value in data:
            yield from _values_of(value, key)


def ledger_citations(repo: Repo) -> "tuple[dict, dict]":
    """The citations of every parity ledger as it was at the merge base."""
    listing = repo.git("ls-tree", "--name-only", repo.base, LEDGER_DIR)
    if listing is None:
        raise RouteError("parity ledger list not readable")
    backtick: dict = {}
    colon: dict = {}
    for name in (n for n in listing.split() if n.endswith(".yaml")):
        text = repo.show(repo.base, name)
        if text is None:
            raise RouteError(f"{name} not readable")
        for evidence in _values_of(yaml.safe_load(text), "v2_evidence"):
            for found, into in zip(evidence_citations(str(evidence or "")), (backtick, colon)):
                for path, names in found.items():
                    into.setdefault(path, set()).update(names)
    return backtick, colon


def _symbols_touched(repo: Repo, change: Change, cited: set) -> list:
    """The cited symbols this file's hunks fall in, on the new side (head) or the old side (base)."""
    if change.status == "D":
        return sorted(cited)
    old_hunks, new_hunks = repo.hunks(change)
    sides = [(repo.head, change.path, new_hunks)]
    if change.status != "A":
        sides.append((repo.base, change.old_path, old_hunks))
    touched: set = set()
    for rev, path, hunks in sides:
        tree = _parse(repo.show(rev, path))
        if tree is None:
            raise RouteError(f"{path} not readable or not parseable at {rev[:12]}")
        spans = symbol_spans(tree)
        touched.update(name for name in cited if overlaps(spans.get(name, []), hunks))
    return sorted(touched)


def parity_reasons(repo: Repo, changes: list, config: dict) -> list:
    """R3 for a hunk inside a backtick-cited symbol; the `parity_symbol_pair` level for a symbol cited only as
    `path::symbol` (R3 in v2)."""
    src = [c for c in changes if c.path.startswith("src/") and c.path.endswith(".py")]
    if not src:
        return []
    backtick, colon = ledger_citations(repo)
    out = []
    for change in src:
        cited = backtick.get(change.old_path, set()) | backtick.get(change.path, set())
        only_colon = (colon.get(change.old_path, set()) | colon.get(change.path, set())) - cited
        if cited:
            out += [Reason("R3", "parity-cited symbol", f"{s} in {change.path}")
                    for s in _symbols_touched(repo, change, cited)]
        if only_colon:
            level = trigger_level(config, "parity_symbol_pair")
            out += [Reason(level, "parity path::symbol pair", f"{s} in {change.path}")
                    for s in _symbols_touched(repo, change, only_colon)]
    return out


# --------------------------------------------------------------------------- mechanisms, tests, public symbols


def mechanism_paths(text: str) -> set:
    """Every path any mechanism lists in `implemented_by`."""
    return {parse_implemented_by_entry(str(entry))[0]
            for entries in _values_of(yaml.safe_load(text), "implemented_by") for entry in (entries or [])}


def mechanism_reasons(repo: Repo, changes: list, config: dict) -> list:
    """Changed files a mechanism lists in `implemented_by` (base or head), at the `mechanisms` level (R2 in v2)."""
    bound: set = set()
    for rev in (repo.base, repo.head):
        text = repo.show(rev, MECHANISMS_PATH)
        if text is None:
            raise RouteError(f"{MECHANISMS_PATH} not readable at {rev[:12]}")
        bound |= mechanism_paths(text)
    level = trigger_level(config, "mechanisms")
    return [Reason(level, "mechanism implemented_by", c.path)
            for c in changes if c.path in bound or c.old_path in bound]


def _is_test_function(node: ast.AST) -> bool:
    return isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test")


def test_strength(tree: ast.Module) -> "tuple[int, int, int]":
    """(assert statements, test functions, skip/xfail uses) of one test file."""
    asserts = tests = skips = 0
    for node in ast.walk(tree):
        asserts += isinstance(node, ast.Assert)
        tests += _is_test_function(node)
        skips += isinstance(node, ast.Attribute) and node.attr in _SKIP_MARKERS
    return asserts, tests, skips


def _weakening_in(repo: Repo, change: Change) -> list:
    empty = ast.Module(body=[], type_ignores=[])
    before = empty if change.status == "A" else _parse(repo.show(repo.base, change.old_path))
    after = empty if change.status == "D" else _parse(repo.show(repo.head, change.path))
    if before is None or after is None:
        raise RouteError(f"{change.path} not readable or not parseable")
    old, new = test_strength(before), test_strength(after)
    if change.status == "D":
        return [f"deleted test file {change.path}"] if old[0] or old[1] else []
    found = []
    if new[0] < old[0]:
        found.append(f"{old[0] - new[0]} fewer assert(s) in {change.path}")
    if new[1] < old[1]:
        found.append(f"{old[1] - new[1]} fewer test function(s) in {change.path}")
    if new[2] > old[2]:
        found.append(f"added skip/xfail in {change.path}")
    return found


def weakening_reasons(repo: Repo, changes: list, config: dict) -> list:
    """Test files with fewer asserts or tests, deleted, or gaining skip/xfail, at the `test_weakening` level (R2 in v2)."""
    level = trigger_level(config, "test_weakening")
    tests = [c for c in changes if c.path.startswith("tests/") and c.path.endswith(".py")]
    return [Reason(level, "test weakening", detail) for c in tests for detail in _weakening_in(repo, c)]


def _public_names(tree: ast.Module) -> set:
    return {n.name for n in tree.body if isinstance(n, _DEF_NODES) and not n.name.startswith("_")}


def new_symbol_reasons(repo: Repo, changes: list) -> list:
    """R2 for a top-level public def or class a src file did not have at the base."""
    out = []
    for c in changes:
        if not (c.path.startswith("src/") and c.path.endswith(".py")) or c.status == "D":
            continue
        after = _parse(repo.show(repo.head, c.path))
        before = None if c.status == "A" else _parse(repo.show(repo.base, c.old_path))
        if after is None or (before is None and c.status != "A"):
            raise RouteError(f"{c.path} not readable or not parseable")
        added = _public_names(after) - (_public_names(before) if before else set())
        out += [Reason("R2", "new public symbol", f"{name} in {c.path}") for name in sorted(added)]
    return out


# --------------------------------------------------------------------------- tests naming a changed module


def module_name(path: str) -> str:
    """The dotted module of a .py path; a package for `__init__.py`."""
    parts = path[: -len(".py")].split("/")
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


def grep_patterns(path: str) -> dict:
    """Patterns for a test naming this module: dotted name, from-import, file path. Never the bare stem."""
    module = module_name(path)
    patterns = {"dotted": rf"\b{re.escape(module)}\b", "path": re.escape(path)}
    if "." in module:
        package, leaf = module.rsplit(".", 1)
        patterns["from"] = rf"from {re.escape(package)} import (\([^)]*|[^(#\n]*)\b{re.escape(leaf)}\b"
    return patterns


def test_hits(repo: Repo, path: str) -> list:
    """Files under tests/ at head that match one of the module's patterns."""
    patterns = grep_patterns(path)
    module = module_name(path)
    needles = ["-e", module, "-e", path]
    if "." in module:
        needles += ["-e", f"from {module.rsplit('.', 1)[0]} import"]
    listing = repo.git("grep", "-l", "-F", *needles, repo.head, "--", "tests/")
    hits = []
    for entry in (listing or "").splitlines():  # git grep exits 1 with no match: no candidates
        name = entry.split(":", 1)[1]
        text = repo.show(repo.head, name) or ""
        if any(re.search(p, text) for p in patterns.values()):
            hits.append(name)
    return hits


def grep_report(repo: Repo, changes: list) -> list:
    """Patterns and test hits for each changed module under src/ or tools/."""
    changed = [c.path for c in changes if c.path.startswith(("src/", "tools/")) and c.path.endswith(".py")]
    return [{"module": module_name(p), "patterns": grep_patterns(p), "hits": test_hits(repo, p)} for p in changed]


# --------------------------------------------------------------------------- the anti-quick-fix checks


def closing_tickets(changes: list) -> list:
    """Ticket files this diff puts under done/."""
    done = posix(TICKETS / "done") + "/"
    return [c.path for c in changes
            if c.path.startswith(done) and c.path.rsplit("/", 1)[-1].startswith("TCK-")
            and (c.status == "A" or (c.status == "R" and not c.old_path.startswith(done)))]


def covers_check(repo: Repo, changes: list) -> str:
    """Whether every closing ticket's Approach has a non-empty `Covers:` line."""
    tickets = closing_tickets(changes)
    if not tickets:
        return "not applicable (no closing ticket in the diff)"
    missing = []
    for path in tickets:
        approach = parse_body_section(_strip_frontmatter(repo.show(repo.head, path) or ""), "Approach")
        if not _COVERS_RE.search(approach):
            missing.append(path.rsplit("/", 1)[-1])
    return f"not met (no Covers: line in {', '.join(missing)})" if missing else "met"


def _test_functions(tree: Optional[ast.Module]) -> dict:
    """Qualified name -> node for every test function."""
    found: dict = {}
    if tree is None:
        return found
    scopes: list = [("", tree.body)] + [(f"{n.name}.", n.body) for n in tree.body if isinstance(n, ast.ClassDef)]
    for prefix, body in scopes:
        found.update({prefix + n.name: n for n in body if _is_test_function(n)})
    return found


def changed_tests(repo: Repo, changes: list) -> list:
    """Test functions under tests/ that are new or differ from the base."""
    out = []
    for c in changes:
        if not (c.path.startswith("tests/") and c.path.endswith(".py")) or c.status == "D":
            continue
        before = _test_functions(None if c.status == "A" else _parse(repo.show(repo.base, c.old_path)))
        for name, node in _test_functions(_parse(repo.show(repo.head, c.path))).items():
            if name not in before or ast.dump(before[name]) != ast.dump(node):
                out.append(node)
    return out


def changed_functions(repo: Repo, changes: list) -> set:
    """Names of non-test functions whose body or decorators a hunk touches."""
    names: set = set()
    for c in changes:
        if not c.path.endswith(".py") or c.path.startswith("tests/") or c.status == "D":
            continue
        tree = _parse(repo.show(repo.head, c.path))
        if tree is None:
            continue
        hunks = repo.hunks(c)[1]
        functions = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
        names.update(n for n, spans in symbol_spans(tree).items() if n in functions and overlaps(spans, hunks))
    return names


def _parametrize_cases(node: "ast.FunctionDef | ast.AsyncFunctionDef") -> list:
    """Case count of each `parametrize` decorator; None where the cases are not a literal list."""
    counts = []
    for dec in node.decorator_list:
        if isinstance(dec, ast.Call) and getattr(dec.func, "attr", "") == "parametrize" and len(dec.args) > 1:
            values = dec.args[1]
            counts.append(len(values.elts) if isinstance(values, (ast.List, ast.Tuple)) else None)
    return counts


def _literal_calls(node: ast.AST, functions: set) -> dict:
    """Function name -> the distinct all-literal argument lists it is called with."""
    calls: dict = {}
    for call in (n for n in ast.walk(node) if isinstance(n, ast.Call)):
        name = getattr(call.func, "id", getattr(call.func, "attr", ""))
        arguments = [*call.args, *(k.value for k in call.keywords)]
        if name not in functions or not arguments:
            continue
        try:
            for argument in arguments:
                ast.literal_eval(argument)
        except ValueError:
            continue
        calls.setdefault(name, set()).add(ast.dump(ast.Tuple(elts=arguments, ctx=ast.Load())) +
                                          ",".join(k.arg or "**" for k in call.keywords))
    return calls


def inputs_check(tests: list, functions: set) -> str:
    """Whether a changed test exercises two distinct inputs."""
    if not functions:
        return "not applicable (no changed function)"
    if not tests:
        return "not met (no new or changed test)"
    not_literal = False
    for node in tests:
        cases = _parametrize_cases(node)
        not_literal = not_literal or None in cases
        if any(n is not None and n >= 2 for n in cases):
            return "met"
        if any(len(args) >= 2 for args in _literal_calls(node, functions).values()):
            return "met"
    return "not met (cases not literal)" if not_literal else "not met (one input)"


def quick_fix_checks(repo: Repo, changes: list, route: str) -> dict:
    """The three script-checkable anti-quick-fix results; all not applicable on R0."""
    if route == "R0":
        return {name: "not applicable (R0)" for name in ("covers", "test", "inputs")}
    tests = changed_tests(repo, changes)
    return {"covers": covers_check(repo, changes),
            "test": "met" if tests else "not met (no new or changed test)",
            "inputs": inputs_check(tests, changed_functions(repo, changes))}


# --------------------------------------------------------------------------- the route


def compute(root: Path = _REPO_ROOT, base: Optional[str] = None, head: str = "HEAD",
            options: Options = Options()) -> RouteResult:
    """The route of `base...head`. Raises RouteError when the diff itself cannot be read."""
    config = options.config or load_config()
    repo = Repo(root, base, head, options.run_command)
    changes = repo.changes()
    paths = [c.path for c in changes]
    reasons = path_and_size_reasons(paths, sum(c.lines for c in changes if c.path.startswith("src/")), config)
    unknown = []
    triggers = {"parity": lambda: parity_reasons(repo, changes, config),
                "mechanisms": lambda: mechanism_reasons(repo, changes, config),
                "test weakening": lambda: weakening_reasons(repo, changes, config),
                "new public symbol": lambda: new_symbol_reasons(repo, changes)}
    for name, trigger in triggers.items():
        try:
            reasons += trigger()
        except Exception as exc:  # noqa: BLE001 - one unreadable trigger is reported as unknown, not as no hit
            unknown.append(f"{name}: {type(exc).__name__}: {exc}")
    route = heaviest(reasons)
    result = RouteResult(route, reasons, unknown, selector=config["routes"][route]["selector"])
    if options.with_details:
        try:
            result.checks = quick_fix_checks(repo, changes, route)
            result.grep = grep_report(repo, changes)
        except Exception as exc:  # noqa: BLE001 - the route stands; the failed extra is reported
            result.unknown.append(f"checks: {type(exc).__name__}: {exc}")
    return result


def route_line(result: RouteResult, shown: int = 3) -> str:
    """The one-line form for a PR body: `Route: R2 (script: <reasons>)`."""
    counted = sorted((r for r in result.reasons if r.level in ROUTES),
                     key=lambda r: ROUTES.index(r.level), reverse=True)
    parts = [f"{r.trigger} {r.detail}" for r in counted[:shown]] or ["only docs, ticket or monitoring paths"]
    text = "; ".join(parts) + (f", +{len(counted) - shown} more" if len(counted) > shown else "")
    if result.unknown:
        text += f"; unknown: {', '.join(u.split(':', 1)[0] for u in result.unknown)}"
    return f"Route: {result.label} (script: {text})"


def render_text(result: RouteResult) -> str:
    """The human-readable report."""
    lines = [f"route: {result.label} (test selector: {result.selector})"]
    lines += [r.text() for r in result.reasons]
    lines += [f"unknown: {u}" for u in result.unknown]
    lines += [f"check {name}: {state}" for name, state in result.checks.items()]
    if result.checks and result.route != "R0":
        lines.append(JUDGEMENT_NOTE)
    for item in result.grep:
        lines.append(f"tests naming {item['module']}: {', '.join(item['hits']) or 'none'}")
        lines += [f"  pattern ({kind}): {pattern}" for kind, pattern in item["patterns"].items()]
    if result.grep:
        lines.append(GREP_LIMIT_NOTE)
    return "\n".join(lines)


def main(argv: Optional[list] = None) -> int:
    """Print the route; exit 3 when heavier than `--expect`, 2 on an unusable data file."""
    parser = argparse.ArgumentParser(description="Report the delivery route of the commits on this branch.")
    parser.add_argument("--base", help="ref to take the merge base with (default: origin/main)")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--expect", choices=ROUTES, help="exit 3 when the computed route is heavier than this")
    args = parser.parse_args(argv)
    try:
        result = compute(args.root, args.base, args.head)
    except RouteError as exc:
        print(json.dumps({"route": None, "unknown": [str(exc)]}) if args.json else f"route: unknown ({exc})")
        return 0
    except (OSError, ValueError, yaml.YAMLError) as exc:
        print(f"route data file unusable: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(asdict(result), indent=1) if args.json else render_text(result))
    return 3 if args.expect and ROUTES.index(result.route) > ROUTES.index(args.expect) else 0


if __name__ == "__main__":
    sys.exit(main())
