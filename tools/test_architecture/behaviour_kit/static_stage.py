"""The static stage: ruff, code health, mypy through ``mypy_baseline filter`` and import contracts, each on base and on head. A finding on head that base lacks is a FINDING.

Commands follow q94's section 1 (q94's ``kit.sh`` on the measurement disk): ruff over the changed ``.py`` files with rows compared as multisets after dropping line and
column; ``codebase.health check --summary-for``; mypy over ``src/`` with a fresh cache through the baseline filter; ``import_contracts ci``. The parsers read only the ``.out`` files.
"""
from __future__ import annotations

import re
import shutil
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Set, Tuple

from tools.test_architecture.behaviour_kit.config import Config
from tools.test_architecture.behaviour_kit.model import EXIT_HOST_BUSY, FINDINGS, PASS, STOP, StageResult
from tools.test_architecture.behaviour_kit.runner import Command, clean_env, run_command

RUFF_SUMMARY = re.compile(r"^(All checks passed!|Found \d+ errors?\.|\[\*\] \d+ fixable.*|No fixes available.*|ruff: no changed python files.*)$")
HEALTH_SUMMARY = re.compile(r"^(OK|FAIL): \d+ new, \d+ worse")
MYPY_SUMMARY = re.compile(r"^mypy filter: raw lines \d+, \d+ new$")
# mypy's own last line. It is required (an empty or truncated run has none) and stripped before the baseline filter.
MYPY_RAW_SUMMARY = re.compile(r"^(Success: no issues found in \d+ source files?|Found \d+ errors? in \d+ files? \(checked \d+ source files?\))$")
# ``mypy_baseline filter`` exits with the number of new errors (capped at 100), not 0/1.
FILTER_MAX_RC = 100
INVALID_BASELINE = "invalid baseline"
CONTRACTS_SUMMARY = re.compile(r"^\*\*Import contracts \(blocking\):\*\* \d+ kept, \d+ broken")
NO_RUFF_FILES = "ruff: no changed python files in this tree"


@dataclass
class Context:
    """What a stage may use. ``process`` has run_process's signature; ``git`` returns a command's stdout."""

    repo: Path
    python: str
    base: str
    head: str
    trees: Dict[str, Path]  # "base" and "head" -> detached worktree
    out: Path
    config: Config
    process: Callable[..., int]
    git: Callable[[Sequence[str]], str]
    gate: Callable[[], int] = lambda: 0  # the host gate's rc; checked before every command, 9 = busy


# ----------------------------------------------------------------------------------------------------------------------------------- parsers
_RUFF_ROW = re.compile(r"^(?P<path>[^\s:]+):\d+:\d+:\s*(?P<rest>.*)$")


def parse_ruff(text: str) -> "Counter[str]":
    """Rows as ``path: rest`` with line and column dropped, counted (two equal rows in one file are two findings)."""
    rows: "Counter[str]" = Counter()
    for line in text.splitlines():
        m = _RUFF_ROW.match(line)
        if m:
            rows[f"{m['path']}: {m['rest']}"] += 1
    return rows


_NUMBER = re.compile(r"\b\d+\b")


def parse_ruff_values(text: str) -> Dict[str, List[Tuple[int, str]]]:
    """Rows keyed on ``path: rest`` with every number in ``rest`` replaced by ``#`` (so "(46 > 10)" and "(45 > 10)" are one row), each key holding its
    rows' (first number, full row text), sorted by value, largest first. A row with no number has value 0. Ruff's own names (``F401``) are not numbers: ``\\b`` keeps ``x2`` whole."""
    rows: Dict[str, List[Tuple[int, str]]] = {}
    for line in text.splitlines():
        m = _RUFF_ROW.match(line)
        if m:
            number = _NUMBER.search(m["rest"])
            rows.setdefault(f"{m['path']}: {_NUMBER.sub('#', m['rest'])}", []).append((int(number[0]) if number else 0, f"{m['path']}: {m['rest']}"))
    for values in rows.values():
        values.sort(key=lambda v: v[0], reverse=True)
    return rows


_FIRST_NUMBER = re.compile(r"\d+")
# An entry is ``path:<line> ... [tag]`` (ruff, jscpd) or ``path <symbol> [tag] <value>`` with no line (complexipy, line_count): the line is optional.
_HEALTH_ENTRY = re.compile(r"^\s+(?P<path>[^\s:]+)(?::\d+)?(?P<mid>.*?)(?P<tag>\[[^\]]+\])")
_HEALTH_COUNTS = re.compile(r"^(?:OK|FAIL): (?P<new>\d+) new, (?P<worse>\d+) worse.*?(?:\((?P<report_only>\d+) report-only\))?$")


@dataclass
class Health:
    blocking: Dict[str, int]  # key (no line number, no value) -> the entry's value (its first number after the tag)
    report_only: Dict[str, int]
    summary: str
    expected_blocking: Optional[int] = None  # the summary's new + worse - report-only; None when the summary has no counts
    parsed_blocking: int = 0  # blocking rows read, before keys collapse


def parse_health(text: str) -> Health:
    """The NEW and WORSE entries of ``codebase.health check``, keyed without line numbers or counts. ``(report-only)`` entries are kept apart."""
    blocking: Dict[str, int] = {}
    report_only: Dict[str, int] = {}
    section = ""
    summary = ""
    parsed = 0
    for line in text.splitlines():
        if line and not line[0].isspace():
            section = "new" if line.startswith("NEW") else "worse" if line.startswith("WORSE") else ""
            if HEALTH_SUMMARY.match(line):
                summary = line
            continue
        if section in ("new", "worse"):
            m = _HEALTH_ENTRY.match(line)
            if m:
                key = f"{section}: {m['path']}{m['mid'].rstrip()} {m['tag']}"
                number = _FIRST_NUMBER.search(line[m.end():])
                if "(report-only)" in line:
                    report_only[key] = int(number[0]) if number else 0
                else:
                    blocking[key] = int(number[0]) if number else 0
                    parsed += 1
    counts = _HEALTH_COUNTS.match(summary)
    expected = int(counts["new"]) + int(counts["worse"]) - int(counts["report_only"] or 0) if counts else None
    return Health(blocking, report_only, summary, expected, parsed)


_CONTRACTS = re.compile(r"(\d+) kept, (\d+) broken")
_BROKEN_NAME = re.compile(r"^- broken: `(?P<name>[^`]+)`", re.M)


def parse_contracts(text: str) -> Tuple[int, int]:
    m = _CONTRACTS.search(text)
    if not m:
        raise ValueError("no 'N kept, M broken' line")
    return int(m[1]), int(m[2])


def broken_contract_names(text: str) -> Set[str]:
    return {m["name"] for m in _BROKEN_NAME.finditer(text)}


_MYPY_ROW = re.compile(r"^(?P<path>[^\s:]+):\d+(?::\d+)?:\s*(?P<rest>.*)$")


def parse_mypy_new(text: str) -> "Counter[str]":
    rows: "Counter[str]" = Counter()
    for line in text.splitlines():
        m = _MYPY_ROW.match(line)
        if m:
            rows[f"{m['path']}: {m['rest']}"] += 1
    return rows


# ----------------------------------------------------------------------------------------------------------------------------------- commands
def _changed(ctx: Context) -> List[str]:
    names = [n for n in ctx.git(["diff", "--name-only", ctx.base, ctx.head]).splitlines() if n.strip()]
    (ctx.out / "changed.txt").write_text("".join(n + "\n" for n in names), encoding="utf-8")
    return names


def _ruff_command(ctx: Context, side: str, changed: Sequence[str], env: Dict[str, str]) -> Command:
    tree = ctx.trees[side]
    files = [n for n in changed if n.endswith(".py") and (tree / n).exists()]

    def execute(cmd: Command, out: Path) -> int:
        if not files:
            out.write_text(NO_RUFF_FILES + "\n", encoding="utf-8")
            return 0
        return ctx.process([ctx.python, "-B", "-m", "ruff", "check", "--no-cache", "--output-format", "concise", *files], tree, env, out)

    return Command(f"ruff_{side}", [], tree, env, RUFF_SUMMARY, frozenset({0, 1}), execute)


def _mypy_command(ctx: Context, side: str, env: Dict[str, str], cache: Path) -> Command:
    tree = ctx.trees[side]
    raw = ctx.out / f"mypy_raw_{side}.txt"
    new = ctx.out / f"mypy_new_{side}.txt"

    def execute(cmd: Command, out: Path) -> int:
        rc = ctx.process([ctx.python, "-B", "-m", "mypy", "src/", "--config-file", "pyproject.toml"], tree, env, raw)
        if rc not in (0, 1):
            out.write_text(f"mypy did not finish: rc {rc}; see {raw.name}\n", encoding="utf-8")
            return rc or 70
        raw_rows = [x for x in raw.read_text(encoding="utf-8", errors="replace").splitlines() if x.strip()]
        if not raw_rows or not MYPY_RAW_SUMMARY.match(raw_rows[-1].strip()):
            out.write_text(f"mypy output has no summary line (empty or truncated; rc {rc}); see {raw.name}\n", encoding="utf-8")
            return 70
        body = ctx.out / f"mypy_body_{side}.txt"
        body.write_text("".join(x + "\n" for x in raw_rows[:-1]), encoding="utf-8")
        rc = ctx.process([ctx.python, "-B", "-m", "mypy_baseline", "filter"], tree, env, new, stdin=body)
        new_text = new.read_text(encoding="utf-8", errors="replace") if new.exists() else ""
        if INVALID_BASELINE in new_text.lower():
            out.write_text(f"mypy_baseline filter: invalid baseline (rc {rc}); see {new.name}\n", encoding="utf-8")
            return 70
        if not 0 <= rc <= FILTER_MAX_RC:
            out.write_text(f"mypy_baseline filter did not finish: rc {rc}; see {new.name}\n", encoding="utf-8")
            return rc or 70
        raw_lines = len(raw_rows) - 1
        new_lines = [x for x in new_text.splitlines() if x.strip()]
        out.write_text("".join(x + "\n" for x in new_lines) + f"mypy filter: raw lines {raw_lines}, {len(new_lines)} new\n", encoding="utf-8")
        return 0

    return Command(f"mypy_{side}", [], tree, env, MYPY_SUMMARY, frozenset({0}), execute, (cache,))


def _health_command(ctx: Context, side: str, env: Dict[str, str]) -> Command:
    argv = [ctx.python, "-B", "-m", "codebase.health", "check", "--summary-for", str(ctx.out / "changed.txt"), "--summary-out", str(ctx.out / f"health_{side}.md")]
    return Command(f"health_{side}", argv, ctx.trees[side], env, HEALTH_SUMMARY, frozenset({0, 1}))


def _contracts_command(ctx: Context, side: str, env: Dict[str, str]) -> Command:
    argv = [ctx.python, "-B", "-m", "codebase.structure.import_contracts", "ci"]
    return Command(f"contracts_{side}", argv, ctx.trees[side], env, CONTRACTS_SUMMARY, frozenset({0, 1}))


class StaticStage:
    name = "static"

    def run(self, ctx: Context) -> StageResult:
        result = StageResult(self.name)
        tmp = ctx.out / "tmp"
        tmp.mkdir(parents=True, exist_ok=True)
        changed = _changed(ctx)
        commands: List[Command] = []
        for side in ("base", "head"):  # each tool on both sides, one after the other
            cache = ctx.out / f"mypy_cache_{side}"
            if cache.exists() and any(cache.iterdir()):
                result.stops.append(f"static: {cache.name} is not empty; the mypy cache must be fresh")
                continue
            cache.mkdir(parents=True, exist_ok=True)
            env = clean_env(ctx.python, tmp, cache)
            commands += [_ruff_command(ctx, side, changed, env), _health_command(ctx, side, env), _mypy_command(ctx, side, env, cache), _contracts_command(ctx, side, env)]
        if result.stops:
            result.status = STOP
            return result
        for cmd in commands:
            if ctx.gate() == EXIT_HOST_BUSY:
                result.host_busy = True
                result.stops.append(f"static: the host became busy (busy_gate rc 9) before {cmd.label}; nothing further ran")
                break
            res = run_command(cmd, ctx.out, ctx.process)
            result.commands.append(res)
            for path in cmd.cleanup_paths:  # S11: remove the cache once the .out is written
                shutil.rmtree(path, ignore_errors=True)
                if not path.exists():
                    result.removed.append(str(path))
            if not res.passed:
                result.stops.append(f"static: {res.label}: {res.reason}")
        if result.stops:
            result.status = STOP
            return result
        self._compare(ctx, result)
        result.status = STOP if result.stops else FINDINGS if result.findings else PASS
        return result

    def _compare_ruff(self, ctx: Context, result: StageResult) -> None:
        """A key (path + message without its numbers) is a FINDING when it has more rows on head, or when a head value is above its base partner (both sorted, largest first).
        An improved or unchanged value is not a finding (q147: ``compile`` 46 -> 45 read as two new rows)."""
        head, base = parse_ruff_values(self._read(ctx, "ruff_head")), parse_ruff_values(self._read(ctx, "ruff_base"))
        for key in sorted(head):
            h, b = head[key], base.get(key, [])
            if len(h) > len(b):
                extra = len(h) - len(b)
                result.findings.append(f"ruff: {h[len(b)][1]}" + (f" (x{extra})" if extra > 1 else ""))
            for (hv, htext), (bv, _) in zip(h, b):
                if hv > bv:
                    result.findings.append(f"ruff: {htext} grew {bv} -> {hv}")
                elif hv < bv:
                    result.notes.append(f"ruff (improved): {htext} was {bv}")

    @staticmethod
    def _read(ctx: Context, label: str) -> str:
        return (ctx.out / f"{label}.out").read_text(encoding="utf-8", errors="replace")

    def _compare(self, ctx: Context, result: StageResult) -> None:
        self._compare_ruff(ctx, result)
        head_mypy, base_mypy = parse_mypy_new(self._read(ctx, "mypy_head")), parse_mypy_new(self._read(ctx, "mypy_base"))  # mypy messages carry no counts, so the full row is the key
        for row, count in sorted((head_mypy - base_mypy).items()):
            result.findings.append(f"mypy: {row}" + (f" (x{count})" if count > 1 else ""))
        h, b = parse_health(self._read(ctx, "health_head")), parse_health(self._read(ctx, "health_base"))
        for side, health in (("head", h), ("base", b)):
            if health.expected_blocking is not None and health.parsed_blocking < health.expected_blocking:
                result.stops.append(f"code health {side}: the summary counts {health.expected_blocking} blocking entries but {health.parsed_blocking} were parsed ({health.summary!r}); a row shape the parser does not read would pass silently")
        for key in sorted(h.blocking):
            if key not in b.blocking:
                result.findings.append(f"code health: {key}")
            elif h.blocking[key] > b.blocking[key]:  # same entry on both sides, worse on head
                result.findings.append(f"code health: {key} grew {b.blocking[key]} -> {h.blocking[key]}")
        for key in sorted(h.report_only):
            if key not in b.report_only:
                result.notes.append(f"code health (report-only): {key}")
            elif h.report_only[key] > b.report_only[key]:
                result.notes.append(f"code health (report-only): {key} grew {b.report_only[key]} -> {h.report_only[key]}")
        result.notes.append(f"code health head: {h.summary}; base: {b.summary}")
        (_, head_broken), (_, base_broken) = parse_contracts(self._read(ctx, "contracts_head")), parse_contracts(self._read(ctx, "contracts_base"))
        head_names, base_names = broken_contract_names(self._read(ctx, "contracts_head")), broken_contract_names(self._read(ctx, "contracts_base"))
        for name in sorted(head_names - base_names):  # by contract name: one fixed and one newly broken is still a finding
            result.findings.append(f"import contracts: `{name}` is broken on head and not on base")
        if head_broken > base_broken and not head_names - base_names:
            result.findings.append(f"import contracts: {head_broken} broken on head, {base_broken} on base")
