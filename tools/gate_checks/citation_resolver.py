#!/usr/bin/env python3
"""Report-only citation resolver (TCK-20261116-DOC-CITATION-RESOLVER-REPORT-ONLY).

Checks that the files and symbols the authoritative documents cite in backticks still exist, and (comments mode) that
the repo paths cited in `src/` and `tools/` comments and docstrings do. It reads and never edits; a finding is for the
owner of the cited document or code. Every finding exits 0, and a crash prints one ERROR line and exits 0.

Grammar (one table in `plan.md`): a repo path, `path::symbol`, `path::Class::test[param]`, `path:LINE` (the line is
never checked), a dotted `module.Symbol`, a `--flag`, a symbol span directly after a path span in the form
`path (symbol)`, and a bare `::Class::test` fragment (attached to the nearest path before it on its line).

Symbols come from `ast`, never from a regex over source lines: every `def`, `async def` and `class` at any depth
(decorators ignored), class-body and module assignments (dataclass fields, enum members, constants). A bare name
resolves at any depth in the file; a qualified `A.b` resolves only if that nesting exists.

Classes of result: RESOLVED, DEAD_PATH, DEAD_SYMBOL, GENERATED (path not tracked and ignored by git or in a short
fixed list: listed on its own, never merged into the dead rate), SKIPPED (glob or placeholder), NO_PATH (a fragment
with no path before it), UNCHECKED (symbol in a non-Python file), UNPARSED (a Python file that does not parse).
"""
from __future__ import annotations

import argparse
import ast
import fnmatch
import io
import json
import os
import re
import subprocess
import sys
import tokenize
from dataclasses import dataclass, field
from pathlib import Path

ROOTS = ("src", "tools", "tests", ".claude", ".github", "registries", "docs", "frontend", "scripts", "agent-working")
_ROOT_ALT = "|".join(re.escape(r) for r in ROOTS)
GENERATED_GLOBS = ("data/runs/*", "reports/*", "graphify-out/*", "agent-working/agent-monitoring/data/*", "*.db",
                   "*.sqlite", ".venv/*", "*__pycache__*")
RESOLVED, DEAD_PATH, DEAD_SYMBOL, GENERATED = "RESOLVED", "DEAD_PATH", "DEAD_SYMBOL", "GENERATED"
SKIPPED, NO_PATH, UNCHECKED, UNPARSED = "SKIPPED", "NO_PATH", "UNCHECKED", "UNPARSED"
STATUSES = (RESOLVED, DEAD_PATH, DEAD_SYMBOL, GENERATED, SKIPPED, NO_PATH, UNCHECKED, UNPARSED)
DOC_SET_DIRS = ("docs/engine", "docs/mechanics", "docs/world_rules")
DOC_SET_FILES = ("docs/guidelines/intentional_divergences.md",)
LEDGER_DIR = "docs/parity_ledger"

_SPAN = re.compile(r"(`+)(.+?)\1")
_HEAD = re.compile(
    rf"^(?P<path>(?:{_ROOT_ALT})/[A-Za-z0-9_./\-]*)(?:::(?P<sym>\S*?))?(?::(?P<l1>\d+)(?:-(?P<l2>\d+))?)?$")
_MODULE = re.compile(r"^(?:src|tools|tests)(?:\.[A-Za-z_][A-Za-z0-9_]*)+$")
_FLAG = re.compile(rf"^(?:(?P<path>(?:{_ROOT_ALT})/\S+\.py)\s+)?(?P<flag>--[a-z][a-z0-9-]*)(?:[ =].*)?$")
_BARE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.]*(?:\(\))?$")
_PARAM = re.compile(r"\[.*\]$")
_GAP_PAREN = re.compile(r"^\s*\(\s*$")
_COMMENT_PATH = re.compile(
    rf"(?<![\w/.\-])(?P<path>(?:{_ROOT_ALT})/[A-Za-z0-9_./\-]*[A-Za-z0-9_/])"
    r"(?:::(?P<sym>[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*(?:::[\w\[\]\-]+)*))?(?::(?P<l1>\d+)(?:-(?P<l2>\d+))?)?")


@dataclass(frozen=True)
class Citation:
    kind: str  # path | symbol | pytest | module | flag | fragment | skipped
    raw: str
    doc: str = ""
    where: str = ""  # line number (docs, comments) or entry id (ledger)
    path: str = ""
    parts: tuple = ()  # symbol parts: ("Class", "method") for pytest/symbol, () for none
    flag: str = ""
    module: str = ""
    reason: str = ""

    @property
    def location(self) -> str:
        return f"{self.doc}:{self.where}" if self.where else self.doc


# --------------------------------------------------------------------------- tree access


class Repo:
    """The tree the resolver reads: tracked files, directories derived from them, and an ignored-path test."""

    def __init__(self, root: Path, files, ignored=None):
        self.root = Path(root)
        self.files = frozenset(files)
        dirs = set()
        for f in self.files:
            parts = f.split("/")
            dirs.update("/".join(parts[:i]) for i in range(1, len(parts)))
        self.dirs = frozenset(dirs)
        self._ignored = ignored or (lambda path: False)

    @classmethod
    def from_walk(cls, root: Path, ignored_globs=()):
        root = Path(root)
        files = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and ".git/" not in p.as_posix()]
        return cls(root, files, lambda path: any(fnmatch.fnmatch(path, g) for g in ignored_globs))

    @classmethod
    def from_git(cls, root: Path):
        root = Path(root)
        out = subprocess.run(["git", "ls-files", "-z"], cwd=str(root), capture_output=True, text=True, check=True).stdout
        files = [f for f in out.split("\0") if f]
        cache: dict[str, bool] = {}

        def ignored(path: str) -> bool:
            if path not in cache:
                res = subprocess.run(["git", "check-ignore", "-q", "--", path], cwd=str(root), capture_output=True)
                cache[path] = res.returncode == 0
            return cache[path]

        return cls(root, files, ignored)

    def exists(self, path: str) -> bool:
        return path in self.files or path.rstrip("/") in self.dirs

    def is_generated(self, path: str) -> bool:
        return any(fnmatch.fnmatch(path, g) for g in GENERATED_GLOBS) or self._ignored(path)

    def nearest_parent(self, path: str) -> str:
        parts = path.rstrip("/").split("/")[:-1]
        while parts and "/".join(parts) not in self.dirs:
            parts.pop()
        return "/".join(parts) + "/" if parts else "./"

    def read(self, path: str) -> "str | None":
        try:
            return (self.root / path).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return None


# --------------------------------------------------------------------------- symbols (ast, never a regex over source)


class FileSymbols:
    """Names defined in one Python file, at any depth. `qual` holds qualified forms, `bare` the plain names."""

    def __init__(self, tree: ast.AST):
        self.qual: set[str] = set()
        self.bare: set[str] = set()
        self.kinds: dict[str, str] = {}
        self.flags: set[str] = set()
        self._visit(getattr(tree, "body", []), (), True)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "add_argument":
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and arg.value.startswith("--"):
                        self.flags.add(arg.value)

    def _add(self, stack, name, kind):
        qual = ".".join((*stack, name))
        self.qual.add(qual)
        self.bare.add(name)
        self.kinds.setdefault(qual, kind)

    def _targets(self, node):
        if isinstance(node, ast.Name):
            yield node.id
        elif isinstance(node, (ast.Tuple, ast.List)):
            for elt in node.elts:
                yield from self._targets(elt)

    def _visit(self, body, stack, assignable):
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                is_class = isinstance(node, ast.ClassDef)
                self._add(stack, node.name, "class" if is_class else "def")
                self._visit(node.body, (*stack, node.name), is_class)
            elif assignable and isinstance(node, ast.Assign):
                for target in node.targets:
                    for name in self._targets(target):
                        self._add(stack, name, "var")
            elif assignable and isinstance(node, (ast.AnnAssign, ast.AugAssign)):
                for name in self._targets(node.target):
                    self._add(stack, name, "var")
            else:  # if / try / with / for / while: same scope, walk their bodies
                for attr in ("body", "orelse", "finalbody"):
                    sub = getattr(node, attr, None)
                    if isinstance(sub, list) and sub and isinstance(sub[0], ast.stmt):
                        self._visit(sub, stack, assignable)
                for handler in getattr(node, "handlers", []) or []:
                    self._visit(handler.body, stack, assignable)

    def has(self, parts: tuple) -> bool:
        return ".".join(parts) in self.qual if len(parts) > 1 else bool(parts) and parts[0] in self.bare


class SymbolIndex:
    def __init__(self, repo: Repo):
        self.repo = repo
        self._files: dict[str, "FileSymbols | None"] = {}
        self._all_flags: "set[str] | None" = None

    def file(self, path: str) -> "FileSymbols | None":
        if path not in self._files:
            text = self.repo.read(path)
            try:
                self._files[path] = FileSymbols(ast.parse(text)) if text is not None else None
            except (SyntaxError, ValueError):
                self._files[path] = None
        return self._files[path]

    def all_flags(self) -> set:
        if self._all_flags is None:
            flags: set[str] = set()
            for path in sorted(self.repo.files):
                if path.endswith(".py") and path.split("/")[0] in ("src", "tools"):
                    syms = self.file(path)
                    if syms:
                        flags |= syms.flags
            self._all_flags = flags
        return self._all_flags

    def defining_files(self, name: str, roots=("src",)) -> list:
        return sorted(p for p in self.repo.files if p.endswith(".py") and p.split("/")[0] in roots
                      and (s := self.file(p)) is not None and name in s.bare)


# --------------------------------------------------------------------------- parsing one span


def _skip(raw, doc, where, reason):
    return Citation("skipped", raw, doc, where, reason=reason)


def _unparam(part: str) -> str:
    return _PARAM.sub("", part)


def parse_citation(span: str, doc: str = "", where: str = "") -> "Citation | None":
    """The typed citation a backticked span is, or None when it is not a citation at all (ordinary code or prose)."""
    s = span.strip()
    if s.startswith("::"):
        parts = tuple(_unparam(p) for p in s[2:].split("::") if p)
        return Citation("fragment", span, doc, where, parts=parts) if parts else None
    flag = _FLAG.match(s)
    if flag:
        return Citation("flag", span, doc, where, path=flag.group("path") or "", flag=flag.group("flag"))
    if _MODULE.match(s):
        if any(c in s for c in "*<{"):
            return _skip(span, doc, where, "placeholder")
        return Citation("module", span, doc, where, module=s)
    if not re.match(rf"^(?:{_ROOT_ALT})/", s):
        return None
    head = s.split()[0]
    if any(c in head for c in "*?<{$") or "..." in head:
        return _skip(span, doc, where, "glob or placeholder")
    m = _HEAD.match(head)
    if not m:
        return _skip(span, doc, where, "unparsed form")
    sym = m.group("sym")
    parts = tuple(_unparam(p) for p in sym.split("::") if p) if sym else ()
    if not parts:
        return Citation("path", span, doc, where, path=m.group("path"))
    kind = "pytest" if len(parts) > 1 else "symbol"
    if kind == "symbol":
        parts = tuple(parts[0].split("."))
    return Citation(kind, span, doc, where, path=m.group("path"), parts=parts)


def spans_in(text: str):
    """(start, end, span) for every inline code span in one line of text."""
    for m in _SPAN.finditer(text):
        yield m.start(), m.end(), m.group(2)


def citations_in_text(text: str, doc: str, where: str) -> list:
    """Citations in one line (or string), with `path (symbol)` and `::fragment` attached to the path before them."""
    out: list[Citation] = []
    last_end, last_path_idx = 0, None
    for start, end, span in spans_in(text):
        cit = parse_citation(span, doc, where)
        if cit is None and last_path_idx is not None and _BARE.match(span.strip()) and _GAP_PAREN.match(text[last_end:start]):
            base = out[last_path_idx]
            cit = Citation("symbol", f"{base.raw} ({span})", doc, where, path=base.path,
                           parts=tuple(span.strip().removesuffix("()").split(".")))
            out[last_path_idx] = cit  # the pair is one citation: the path is checked as part of it
            last_path_idx = None
            last_end = end
            continue
        if cit is None:
            continue
        if cit.kind == "fragment" and last_path_idx is not None:
            base = out[last_path_idx]
            cit = Citation("pytest" if len(cit.parts) > 1 else "symbol", f"{base.raw}{span}", doc, where,
                           path=base.path, parts=cit.parts)
            out.append(cit)  # the path stays its own citation; later fragments on the line attach to it too
        else:
            out.append(cit)
            last_path_idx = len(out) - 1 if cit.kind == "path" else None
        last_end = end
    return out


# --------------------------------------------------------------------------- extraction


def markdown_citations(text: str, doc: str) -> list:
    out: list[Citation] = []
    fence = None
    for lineno, line in enumerate(text.splitlines(), 1):
        stripped = line.lstrip()
        marker = stripped[:3]
        if marker in ("```", "~~~"):
            fence = None if fence == marker else (fence or marker)
            continue
        if fence:
            continue
        out.extend(citations_in_text(line, doc, str(lineno)))
    return out


def yaml_citations(text: str, doc: str) -> list:
    import yaml  # local: the other modes need no PyYAML

    out: list[Citation] = []

    def walk(node, entry):
        if isinstance(node, dict):
            entry = str(node.get("id", entry)) if "id" in node else entry
            for value in node.values():
                walk(value, entry)
        elif isinstance(node, list):
            for value in node:
                walk(value, entry)
        elif isinstance(node, str):
            out.extend(citations_in_text(" ".join(node.split()), doc, entry))

    walk(yaml.safe_load(text), "")
    return out


def comment_citations(text: str, doc: str) -> "list | None":
    """Repo-path pointers in `#` comments and docstrings of one Python file; None when it does not parse."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError):
        return None
    chunks: list[tuple[int, str]] = []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(text).readline):
            if tok.type == tokenize.COMMENT:
                chunks.append((tok.start[0], tok.string))
    except (tokenize.TokenError, IndentationError):
        pass
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            first = node.body[0] if node.body else None
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str):
                chunks.append((first.lineno, first.value.value))
    out: list[Citation] = []
    for lineno, chunk in sorted(chunks):
        for offset, line in enumerate(chunk.splitlines()):
            for m in _COMMENT_PATH.finditer(line):
                if line[m.end():m.end() + 1] in ("<", "{", "*", "["):
                    continue
                path = m.group("path")
                if not path.endswith("/") and "." not in path.rsplit("/", 1)[-1]:
                    continue
                parts = tuple(p for p in (m.group("sym") or "").split("::") if p)
                if parts and len(parts) == 1:
                    parts = tuple(parts[0].split("."))
                kind = "pytest" if len(parts) > 1 and "::" in (m.group("sym") or "") else ("symbol" if parts else "path")
                out.append(Citation(kind, m.group(0), doc, str(lineno + offset), path=path, parts=parts))
    return out


# --------------------------------------------------------------------------- resolution


@dataclass(frozen=True)
class Verdict:
    citation: Citation
    status: str
    detail: str = ""


def _symbols_status(cit: Citation, syms: "FileSymbols | None") -> Verdict:
    if syms is None:
        return Verdict(cit, UNPARSED, f"{cit.path} does not parse")
    if cit.kind == "pytest":
        cls, *rest = cit.parts
        if cls not in syms.bare or syms.kinds.get(cls) != "class":
            return Verdict(cit, DEAD_SYMBOL, f"class {cls} is not defined in {cit.path}")
        if rest and f"{cls}.{rest[0]}" not in syms.qual:
            return Verdict(cit, DEAD_SYMBOL, f"{cls}.{rest[0]} is not defined in {cit.path}")
        return Verdict(cit, RESOLVED)
    if syms.has(cit.parts):
        return Verdict(cit, RESOLVED)
    return Verdict(cit, DEAD_SYMBOL, f"{'.'.join(cit.parts)} not defined in this file")


def _path_verdict(cit: Citation, path: str, repo: Repo) -> "Verdict | None":
    if repo.exists(path):
        return None
    if repo.is_generated(path):
        return Verdict(cit, GENERATED, f"{path} is untracked or ignored by git")
    return Verdict(cit, DEAD_PATH, f"{path} not found (nearest existing parent: {repo.nearest_parent(path)})")


def resolve(cit: Citation, repo: Repo, index: SymbolIndex) -> Verdict:
    if cit.kind == "skipped":
        return Verdict(cit, SKIPPED, cit.reason)
    if cit.kind == "fragment":
        return Verdict(cit, NO_PATH, "no path before this fragment on its line")
    if cit.kind == "module":
        pieces = cit.module.split(".")
        for cut in range(len(pieces), 0, -1):
            base = "/".join(pieces[:cut])
            for candidate in (f"{base}.py", f"{base}/__init__.py"):
                if candidate in repo.files:
                    rest = tuple(pieces[cut:])
                    if not rest:
                        return Verdict(cit, RESOLVED)
                    return _symbols_status(Citation("symbol", cit.raw, cit.doc, cit.where, path=candidate, parts=rest),
                                           index.file(candidate))
        return Verdict(cit, DEAD_PATH, f"no module file for {cit.module}")
    if cit.kind == "flag":
        if cit.path:
            miss = _path_verdict(cit, cit.path, repo)
            if miss:
                return miss
            syms = index.file(cit.path)
            ok = syms is not None and cit.flag in syms.flags
        else:
            ok = cit.flag in index.all_flags()
        return Verdict(cit, RESOLVED) if ok else Verdict(cit, DEAD_SYMBOL, f"no add_argument({cit.flag!r}) found")
    miss = _path_verdict(cit, cit.path, repo)
    if miss:
        return miss
    if not cit.parts:
        return Verdict(cit, RESOLVED)
    if not cit.path.endswith(".py"):
        return Verdict(cit, UNCHECKED, "symbol in a non-Python file: path only")
    return _symbols_status(cit, index.file(cit.path))


# --------------------------------------------------------------------------- the sets and the report


def doc_set(repo: Repo) -> list:
    out = []
    for path in sorted(repo.files):
        if "/archive/" in path:
            continue
        in_dirs = any(path.startswith(d + "/") for d in DOC_SET_DIRS) and path.endswith(".md")
        ledger = path.startswith(LEDGER_DIR + "/") and path.endswith((".yaml", ".yml"))
        if in_dirs or ledger or path in DOC_SET_FILES:
            out.append(path)
    return out


def comment_set(repo: Repo) -> list:
    return sorted(p for p in repo.files if p.endswith(".py") and p.split("/")[0] in ("src", "tools"))


def area_of(path: str) -> str:
    parts = path.split("/")
    return parts[1] if parts[0] == "docs" and len(parts) > 2 else "/".join(parts[:2]) if len(parts) > 1 else path


def collect(repo: Repo, mode: str, index: "SymbolIndex | None" = None) -> "tuple[list, list]":
    """(verdicts, unreadable): every verdict for the mode's set, and files that could not be read or parsed."""
    index = index or SymbolIndex(repo)
    verdicts: list[Verdict] = []
    unreadable: list[str] = []
    paths = doc_set(repo) if mode == "docs" else comment_set(repo)
    for path in paths:
        text = repo.read(path)
        if text is None:
            unreadable.append(path)
            continue
        try:
            if mode == "docs":
                cits = yaml_citations(text, path) if path.endswith((".yaml", ".yml")) else markdown_citations(text, path)
            else:
                cits = comment_citations(text, path)
        except Exception:  # noqa: BLE001 - a malformed document is reported, never raised
            cits = None
        if cits is None:
            unreadable.append(path)
            continue
        verdicts.extend(resolve(c, repo, index) for c in cits)
    return verdicts, unreadable


def tally(verdicts: list) -> dict:
    """{key: {status: n, 'citations': n}} for per-document and per-area keys."""
    by_doc: dict[str, dict] = {}
    by_area: dict[str, dict] = {}
    for v in verdicts:
        for table, key in ((by_doc, v.citation.doc), (by_area, area_of(v.citation.doc))):
            row = table.setdefault(key, {s: 0 for s in STATUSES} | {"citations": 0})
            row[v.status] += 1
            row["citations"] += 1
    return {"by_doc": by_doc, "by_area": by_area}


def _pct(part: int, whole: int) -> str:
    return f"{100 * part / whole:.1f}%" if whole else "n/a"


_FINDING = (DEAD_PATH, DEAD_SYMBOL, GENERATED, UNPARSED)


def render(verdicts: list, unreadable: list, mode: str, head: str) -> str:
    lines = [f"citation resolver  head {head}  mode {mode}  (report-only: exit 0)"]
    for v in sorted(verdicts, key=lambda v: (v.citation.doc, int(v.citation.where) if v.citation.where.isdigit() else 0,
                                              v.citation.where, v.citation.raw)):
        if v.status in _FINDING:
            lines.append(f"{v.status:<11} {v.citation.location}  `{v.citation.raw}`  ({v.detail})")
    for path in sorted(unreadable):
        lines.append(f"UNPARSED    {path}  (could not be read or parsed; skipped)")
    t = tally(verdicts)
    cols = ("citations", RESOLVED, DEAD_PATH, DEAD_SYMBOL, GENERATED, SKIPPED, NO_PATH)
    lines.append("-- per document: doc | " + " | ".join(c.lower() for c in cols))
    for doc, row in sorted(t["by_doc"].items(), key=lambda kv: (-(kv[1][DEAD_PATH] + kv[1][DEAD_SYMBOL]), kv[0])):
        if row[DEAD_PATH] + row[DEAD_SYMBOL] + row[GENERATED]:
            lines.append(f"   {doc} | " + " | ".join(str(row[c]) for c in cols))
    lines.append("-- per area: area | " + " | ".join(c.lower() for c in cols) + " | path-exists")
    total = {s: 0 for s in STATUSES} | {"citations": 0}
    for area, row in sorted(t["by_area"].items()):
        for k in total:
            total[k] += row[k]
        pathy = row["citations"] - row[SKIPPED] - row[NO_PATH]
        lines.append(f"   {area} | " + " | ".join(str(row[c]) for c in cols) + f" | {_pct(pathy - row[DEAD_PATH], pathy)}")
    pathy = total["citations"] - total[SKIPPED] - total[NO_PATH]
    lines.append("-- total | " + " | ".join(str(total[c]) for c in cols) + f" | {_pct(pathy - total[DEAD_PATH], pathy)}")
    return "\n".join(lines) + "\n"


# --------------------------------------------------------------------------- the designer's measure, for the baseline


_DESIGNER_SPAN = re.compile(rf"^(?P<path>(?:{_ROOT_ALT})/[^\s:*?\[\]<>{{}}]*)(?::\d+)?$")


def designer_counts(repo: Repo) -> dict:
    """The path-existence measure as the designer made it (docs_truth_plan section 6): backticked strings that start
    with a listed root, optional `:line`, no glob, in every tracked `docs/**/*.md` except `docs/archive/`, checked
    against the tracked files and their parent directories. {area: [cited, dead]}; generated paths count as dead here."""
    table: dict[str, list] = {}
    for path in sorted(repo.files):
        if not (path.startswith("docs/") and path.endswith(".md")) or path.startswith("docs/archive/"):
            continue
        text = repo.read(path)
        if text is None:
            continue
        row = table.setdefault(area_of(path), [0, 0])
        for _, _, span in spans_in(text):
            m = _DESIGNER_SPAN.match(span.strip())
            if m:
                row[0] += 1
                row[1] += 0 if repo.exists(m.group("path")) else 1
    return table


def real_controls(repo: Repo, index: SymbolIndex) -> dict:
    """The named positive and negative controls against the real tree: where each name is defined in `src/`, and
    whether the designer's own dead-path control (the removed gateway module) is flagged."""
    names = ("WorldState", "AdventureDecisionPhase", "process_active_contracts")
    return {"defined_in": {n: index.defining_files(n) for n in names},
            "knowledge_gateway_mcp_dead": not repo.exists("tools/knowledge_gateway_mcp.py")}


# --------------------------------------------------------------------------- CLI


def _head(root: Path) -> str:
    try:
        return subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(root), capture_output=True, text=True,
                              check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def _summary(text: str) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        top = [line for line in text.splitlines() if line.startswith(("citation resolver", "-- ", "   "))][:60]
        with open(path, "a", encoding="utf-8") as handle:
            handle.write("```\n" + "\n".join(top) + "\n```\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("docs", "comments", "ci", "baseline"))
    ap.add_argument("--root", default=".")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    try:
        root = Path(args.root)
        repo = Repo.from_git(root)
        head = _head(root)
        mode = "docs" if args.mode in ("ci", "baseline") else args.mode
        index = SymbolIndex(repo)
        verdicts, unreadable = collect(repo, mode, index)
        text = render(verdicts, unreadable, mode, head)
        extra: dict = {}
        if args.mode == "baseline":
            c_verdicts, c_unreadable = collect(repo, "comments", index)
            text += render(c_verdicts, c_unreadable, "comments", head)
            extra = {"designer_mode": designer_counts(repo), "real_controls": real_controls(repo, index),
                     "comments": tally(c_verdicts)}
            text += "-- designer mode (area: cited, dead): " + json.dumps(extra["designer_mode"], sort_keys=True) + "\n"
            text += "-- real-tree controls: " + json.dumps(extra["real_controls"], sort_keys=True) + "\n"
        if args.json:
            print(json.dumps({"head": head, "mode": args.mode, "docs": tally(verdicts), "unreadable": unreadable,
                              **extra}, sort_keys=True, indent=2))
        else:
            sys.stdout.write(text)
        if args.mode == "ci":
            _summary(text)
    except Exception as exc:  # noqa: BLE001 - report-only: a crash is one line and exit 0
        print(f"ERROR: citation resolver stopped: {type(exc).__name__}: {exc}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
