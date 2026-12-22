#!/usr/bin/env python3
"""Report-only post-close check for a PR (TCK-20261116-SDLC-CLOSE-CHECK-REPORT-ONLY-GATE-JOB).

What it reports, per PR: the §28 close conditions for every ticket the PR closes, the test-scope floor read two
ways (from the CI lanes, and from the closer's recorded run), the architecture-verdict line for a PR that changes
`src/`, the governing paths it touches, and whether another open PR closes the same ticket (OD-12).

Rules it keeps:
- Report-only. Exit 0 whatever it finds; only an unhandled error exits non-zero, so a crash shows as a red job.
- Every line has one state: pass, flag, missing, recorded, skipped (<reason>), NA (<reason>), unknown (<reason>).
  A failed read (git, API, a missing lane result, a malformed input) is `unknown`, never `pass`.
- `done_checker_static` is reused, never edited. Its functions read cwd-relative paths (`agent-working/...`) or
  take explicit paths; this module passes explicit paths where a function takes them and runs the rest inside
  `_in_tree(root)`. It never calls `_disposition_migration_result` or `_git_touched_paths`: a `## Disposition`
  ticket is judged here from the PR diff, and `check_migration_complete` is called only for the others.
- Ticket text is never printed raw (`_safe`): only ids, enum values and one-line evidence with markdown and
  workflow-command syntax neutralised.

CLI (CI): `python3 -m tools.gate_checks.post_close_check ci`. Inputs come from the environment only:
NEEDS_JSON, EVENT_NAME, BASE_SHA, HEAD_SHA, HEAD_REF, PR_NUMBER, GITHUB_REPOSITORY, GITHUB_TOKEN,
GITHUB_STEP_SUMMARY (optional; stdout always gets the report).
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Iterator

import yaml

_REPO_ROOT = Path(__file__).resolve().parents[2]
for _p in (str(_REPO_ROOT), str(_REPO_ROOT / "tools"), str(_REPO_ROOT / "tools" / "agent-monitoring")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import closure_record  # noqa: E402
import gate_ledger  # noqa: E402
from monitoring_shard_paths import shard_paths  # noqa: E402

from tools.agent_working_paths import (  # noqa: E402
    AGENT_MONITORING,
    STAGING_ARTIFACTS,
    STORED_ARTIFACTS,
    TICKETS,
    posix,
)
from tools.delivery import route_select  # noqa: E402
from tools.gate_checks import done_checker_static as dcs  # noqa: E402
from tools.gate_checks.ci_workflow_test_coverage import parse_job_pytest_paths  # noqa: E402
from tools.gate_checks.test_scope_coverage_static import (  # noqa: E402
    _directory_is_covered,
    expected_test_dirs_for,
)
from tools.sessions.classify import is_governing_path  # noqa: E402
from tools.sessions.roster import load_roster  # noqa: E402
from tools.sessions.route import OWNED  # noqa: E402
from tools.sessions.route import route as route_path  # noqa: E402

PASS, FLAG, MISSING, RECORDED = "pass", "flag", "missing", "recorded"
ACCEPTED_SKIP = "skipped (accepted reason)"
WORKFLOW_REL = Path(".github/workflows/test.yml")
GATE_JOB = "close-check"
SETUP_JOBS = frozenset({"changed-files", "resync-gate"})
LAYER2_LANES = ("tools-a-e", "tools-f-z", "agent-orchestration")
LAYER2_PREFIXES = ("tools/", ".claude/workflows/", ".claude/agents/")
ADVISORY_JOBS = {"code-health-sarif": "continue-on-error, result not meaningful (advisory)"}
ARCH_PHASE, ARCH_AGENT, ARCH_GATE_ID = "Architecture-Verify", "architecture-reviewer", "Architecture-Verify:verdict"
OD12_MAX_PRS, OD12_FILES_LIMIT, RESYNC_WALK = 50, 3000, 10
# Game code, for the batching line: the owner's list (#1093 7836193209 item 6), not ci_no_code_skip.py's CI-lane
# allowlist (that one counts tools/ and tests/ as code, which would hide a tests-only PR from this line).
GAME_CODE_PREFIXES = ("src/", "frontend/", "data/", "docs/mechanics/", "docs/engine/", "docs/parity_ledger/",
                      "docs/world_rules/")
BATCH_WINDOW_H = 24
BRANCH_ALIASES = {"aw": "agent-working"}
_STANDALONE = re.compile(r"^[ \t]*Standalone:[ \t]*(\S.*)$", re.MULTILINE)
HEADER = ("Report-only: nothing here fails the PR. It is not required by branch protection: the SDLC merge rule that "
          "would make checks branch-protection-required is deferred with the machine account (owner, #715 "
          "6889318166 item 1). This code and its path list come from the PR itself (§28a residual).")
_TICKET_NAME = re.compile(r"^TCK-[A-Z0-9-]+\.md$")
_CMD_SPAN = re.compile(r"`([^`]*(?:pytest|ci_lanes)[^`]*)`")
# A bare (unquoted) Test Summary line counts as a command only when it starts like one, after list markers and an
# optional Result:/Record: label; prose such as "no pytest run, by dispatch" does not.
_BARE_CMD = re.compile(r"^\s*(?:[-*+]\s+|\d+[.)]\s+)?(?:(?:Result|Record):\s*)?"
                       r"((?:python3?\s+-m\s+pytest|uv\s+run\s+pytest|pytest|make|python3?\s+-m\s+tools\.delivery\.ci_lanes)\s.*)$")

Api = Callable[[str], "tuple[int, object]"]


@dataclass
class Line:
    """One report row: its section, what it is about, its state and a one-line detail."""

    section: str
    label: str
    state: str
    detail: str = ""


@dataclass
class Context:
    """Everything one run reads. Built by `context_from_env` in CI; tests build it directly."""

    root: Path
    event: str
    changed: list[str] | None  # None: the diff could not be read
    base_done: set[str] | None  # ticket file names under done/ at the merge-base; None: unreadable
    needs: dict | None  # parsed NEEDS_JSON; None: missing or malformed
    workflow_text: str | None
    head_sha: str = ""
    head_ref: str = ""
    pr_number: int | None = None
    repo: str = ""
    api: Api | None = None
    notes: list[str] = field(default_factory=list)
    closing: list[str] = field(default_factory=list)  # set by build()
    base_sha: str = ""  # the merge base; empty: not readable


# --------------------------------------------------------------------------- text safety


def _safe(text: object, limit: int = 160) -> str:
    """One line, no markdown table or code syntax, no workflow command. Never the raw ticket text."""
    s = " ".join(str(text).split())
    s = s.replace("::", ": :").replace("`", "'").replace("|", "/").replace("<", "(").replace(">", ")")
    return s if len(s) <= limit else s[: limit - 1] + "…"


# --------------------------------------------------------------------------- tree root


@contextmanager
def _in_tree(root: Path) -> Iterator[None]:
    """Run reused checks that read cwd-relative paths against `root`; cwd is restored even when a check raises."""
    before = os.getcwd()
    os.chdir(root)
    try:
        yield
    finally:
        os.chdir(before)


def _guard(fn: Callable[[], "tuple[str, str]"]) -> "tuple[str, str]":
    """Map a done_checker (status, evidence) to this module's states; any exception is `unknown`."""
    try:
        status, evidence = fn()
    except Exception as exc:  # noqa: BLE001 -- a failed read is reported, never a pass
        return f"unknown (read failed: {type(exc).__name__})", _safe(exc)
    state = {"PASS": PASS, "FAIL": FLAG}.get(status)
    if state is None:
        state = f"NA ({_safe(evidence, 60)})" if status == "NA" else f"unknown (status {status})"
    return state, _safe(evidence)


# --------------------------------------------------------------------------- tickets the PR closes


def done_ticket_files(root: Path) -> dict[str, Path]:
    """Ticket id -> repo-relative path for every `TCK-*.md` under done/ (any depth) in the tree."""
    done = root / TICKETS / "done"
    out: dict[str, Path] = {}
    if done.is_dir():
        for p in sorted(done.rglob("TCK-*.md")):
            if _TICKET_NAME.match(p.name):
                out.setdefault(p.stem, p.relative_to(root))
    return out


def closed_tickets(head_done: dict[str, Path], base_done: set[str]) -> list[str]:
    """A ticket is closed by the PR when its file name is under done/ at head and under done/ nowhere at base."""
    return sorted(t for t in head_done if f"{t}.md" not in base_done)


def _ticket_body(root: Path, rel: Path) -> str:
    return dcs._strip_frontmatter((root / rel).read_text(encoding="utf-8"))


def _tier(body: str) -> str:
    value = dcs.parse_body_section(body, "Tier").strip().split()
    return value[0].lower() if value else ""


# --------------------------------------------------------------------------- §28 conditions


def ticket_conditions(ctx: Context, tid: str, rel: Path, changed: list[str]) -> list[Line]:
    """Conditions 1-5 and 8 for one closing ticket (7 is PR-wide; 6 is off)."""
    root, sec = ctx.root, f"ticket {tid}"
    try:
        body = _ticket_body(root, rel)
    except OSError as exc:
        return [Line(sec, "ticket file", f"unknown (read failed: {type(exc).__name__})")]
    tier = _tier(body)
    out: list[Line] = []

    def finalized() -> "tuple[str, str]":
        with _in_tree(root):
            first = dcs.check_ticket_finalized(tid)
            if first[0] != "PASS":
                return first
            second = dcs.check_frontmatter_valid(tid, tier, ticket_path=rel, staging_dir=STORED_ARTIFACTS / tid)
            return first if second[0] == "NA" else second

    out.append(Line(sec, "1 finalized and frontmatter", *_guard(finalized)))
    out.append(_condition_2(ctx, tid, body, tier, changed))
    out.append(Line(sec, "3 working_log row", *_guard(lambda: dcs.check_working_log_exactly_one_row(
        tid, csv_path=root / TICKETS / "working_log.csv", data_root=root / AGENT_MONITORING / "data"))))
    out.append(Line(sec, "4 tier and priority", *_guard(lambda: dcs.check_ticket_field_values_valid(
        tid, ticket_path=root / rel))))
    out.append(_docs_forward(root, tid, tier, changed, body))
    out.append(_condition_6(root, tid))
    return out


def _condition_6(root: Path, tid: str) -> Line:
    """Closure record for one closing ticket: none -> missing; one parseable file -> recorded; two or more files ->
    `recorded (N files)`. Report-only. Closes before the record layer existed have no record."""
    sec, label = f"ticket {tid}", "6 closure record"
    try:
        paths = closure_record.find_for_ticket(root, tid)
        if not paths:
            return Line(sec, label, MISSING, "no closure record under agent-working/agent-monitoring/closures/")
        parsed = sum(1 for p in paths if closure_record.parse_record(p.read_text(encoding="utf-8")) is not None)
    except Exception as exc:  # noqa: BLE001 -- a failed read is reported, never a pass
        return Line(sec, label, f"unknown (read failed: {type(exc).__name__})", _safe(exc))
    if parsed == 0:
        return Line(sec, label, FLAG, f"{len(paths)} closure file(s) found but none parses as a schema-1 record")
    if len(paths) > 1:
        return Line(sec, label, f"{RECORDED} ({len(paths)} files)", _safe(", ".join(p.name for p in paths[:4])))
    return Line(sec, label, RECORDED, _safe(paths[0].name))


def _disposition(body: str) -> "tuple[str, str] | None":
    """None when the ticket has no `## Disposition` section; else check_disposition_fields' (status, evidence)."""
    status, evidence = dcs.check_disposition_fields(body)
    return None if status == "NA" else (status, evidence)


def _condition_2(ctx: Context, tid: str, body: str, tier: str, changed: list[str]) -> Line:
    sec, label = f"ticket {tid}", "2 artifacts migrated"
    try:
        disposition = _disposition(body)
    except Exception as exc:  # noqa: BLE001
        return Line(sec, label, f"unknown (read failed: {type(exc).__name__})")
    if disposition is not None:
        if disposition[0] != "PASS":
            return Line(sec, label, FLAG, f"disposition fields invalid: {_safe(disposition[1])}")
        src = [p for p in changed if p.startswith("src/")]
        if not src:
            return Line(sec, label, "NA (disposition)")
        if len(ctx.closing) > 1:
            return Line(sec, label, "unknown (disposition ticket in a mixed PR that changes src/)")
        return Line(sec, label, FLAG, f"disposition closure but the PR changes src/: {', '.join(src[:5])}")
    if tier == "epic":
        return Line(sec, label, "NA (epic)")
    root = ctx.root
    return Line(sec, label, *_guard(lambda: dcs.check_migration_complete(
        tid, tier, staging_dir=root / STAGING_ARTIFACTS / tid, stored_dir=root / STORED_ARTIFACTS / tid)))


def _docs_forward(root: Path, tid: str, tier: str, changed: list[str], body: str = "") -> Line:
    """Condition 5, forward half: every doc investigation.md requires is changed by this PR.

    A valid `## Disposition` closure is NA, as in `_condition_2`: it has no investigation.md to read.
    """
    sec, label = f"ticket {tid}", "5 docs declared were updated"
    try:
        disposition = _disposition(body) if body else None
    except Exception as exc:  # noqa: BLE001
        return Line(sec, label, f"unknown (read failed: {type(exc).__name__})")
    if disposition is not None:
        if disposition[0] != "PASS":
            return Line(sec, label, FLAG, f"disposition fields invalid: {_safe(disposition[1])}")
        return Line(sec, label, "NA (disposition)")
    if tier in ("hotfix", "epic"):
        return Line(sec, label, f"NA ({tier}: no investigation.md)")
    path = root / STORED_ARTIFACTS / tid / "investigation.md"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return Line(sec, label, FLAG, f"{posix(STORED_ARTIFACTS / tid / 'investigation.md')} not readable")
    section = dcs._extract_section_text(text, "Docs Requiring Update")
    required = dcs._parse_docs_to_update(section)
    if not required and not dcs._parse_resolved_not_applicable_docs(section) and not dcs._is_none_section(section):
        return Line(sec, label, FLAG, "Docs Requiring Update is not empty but names no docs/ path")
    missing = [d for d in required if not dcs._path_touched(d, set(changed))]
    if missing:
        return Line(sec, label, FLAG, "not changed by this PR: " + ", ".join(_safe(m, 80) for m in missing[:5]))
    return Line(sec, label, PASS, f"{len(required)} declared doc(s) changed")


_OUTPUT_NAME = re.compile(r"^_?[A-Z_]*OUTPUT[A-Z_]*$")
_REGEN_MD = re.compile(r"--format\s+md\s*>\s*(docs/[A-Za-z0-9_./-]+\.md)")
_FOLD_HEAD = re.compile(r"^\s*(?:[-*+]\s+|\d+[.)]\s+)?`?(docs/[A-Za-z0-9_./-]*/):`?\s*(.+)$")
_FOLD_ITEM = re.compile(r"^[A-Za-z0-9_./-]+\.(?:md|yaml|yml|json|html)$")
_FOLD_SWITCH = re.compile(r"^and in ([A-Za-z0-9_./-]+/):\s*(.*)$")


def _docs_output_constant(node: ast.stmt) -> str | None:
    """`_X_OUTPUT = _REPO_ROOT / "docs" / "a" / "b.md"` (module level): the joined `docs/a/b.md`, else None."""
    if not (isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
            and _OUTPUT_NAME.match(node.targets[0].id)):
        return None
    parts: list[str] = []
    cur: ast.expr = node.value
    while isinstance(cur, ast.BinOp) and isinstance(cur.op, ast.Div):
        if not (isinstance(cur.right, ast.Constant) and isinstance(cur.right.value, str)):
            return None
        parts.append(cur.right.value)
        cur = cur.left
    parts.reverse()
    return "/".join(parts) if parts and parts[0] == "docs" and len(parts) > 1 else None


def generated_docs(root: Path) -> set[str]:
    """docs/ files that a `tools/**` generator names as its output, read from the tree at `root` (no hand list).

    Two rules: a module-level `*OUTPUT*` constant built as `<root> / "docs" / ... / "file"`, and a
    `--format md > docs/...md` regeneration command in the module's own text. Known gap: read from the PR head,
    so a PR could add a generator naming its own doc (the §28a residual).
    """
    out: set[str] = set()
    tools = root / "tools"
    if not tools.is_dir():
        return out
    for path in sorted(tools.rglob("*.py")):
        if "__pycache__" in path.parts:
            continue
        try:
            text = path.read_text(encoding="utf-8")
            tree = ast.parse(text)
        except (OSError, SyntaxError, UnicodeDecodeError, ValueError):
            continue
        out.update(d for d in map(_docs_output_constant, tree.body) if d)
        out.update(_REGEN_MD.findall(text))
    return out


def folded_docs(section_text: str) -> set[str]:
    """Docs declared in folded form: `docs/<dir>/: a.md, sub/b.md, and in <sub>/: c.md` (strict; see the plan).

    Only a line that starts with a `docs/` directory ending in `/:` counts. Each comma item must be a path with a
    file extension and no spaces; `and in <sub>/:` moves the prefix under `<dir>/<sub>/`. Prose declares nothing.
    """
    declared: set[str] = set()
    for line in section_text.splitlines():
        head = _FOLD_HEAD.match(line)
        if not head:
            continue
        base = prefix = head.group(1)
        for raw in head.group(2).split(","):
            item = raw.strip().strip("`")
            switch = _FOLD_SWITCH.match(item)
            if switch:
                prefix, item = base + switch.group(1), switch.group(2).strip().strip("`")
            if _FOLD_ITEM.match(item):
                declared.add(prefix + item)
    return declared


_CTX_OPEN = re.compile(r"(?<![A-Za-z0-9_./-])docs/?:")
_CTX_END = re.compile(r"\.\s+[A-Za-z]+:")
_V2_EXT = r"\.(?:md|yaml|yml|json|html)"
_V2_FULL = re.compile(r"docs/[A-Za-z0-9_./-]+/[A-Za-z0-9_.-]+" + _V2_EXT + r"(?![A-Za-z0-9_])")
_V2_BARE = re.compile(r"^[A-Za-z0-9_.-]+" + _V2_EXT + "$")
_V2_REL = re.compile(r"^[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+" + _V2_EXT + "$")
_V2_SPLIT = re.compile(r"\s+and\s+|,")


def _v2_clean(text: str) -> str:
    """Rule 4 cleaning: balanced `( ... )` notes (innermost first) and `§...` marks are removed."""
    prev = None
    while prev != text:
        prev, text = text, re.sub(r"\([^()]*\)", "", text)
    return re.sub(r"§[A-Za-z0-9_.]*", "", text)


def _v2_segment(segment: str, in_context: bool, out: set[str]) -> None:
    """One stretch of a line: groups end at `;`; a directory item sets the directory a bare name then inherits."""
    for group in _v2_clean(segment).split(";"):
        directory = ""
        for raw in _V2_SPLIT.split(group):
            item = re.sub(r"\*\*[^*]*\*\*", "", raw)
            item = re.sub(r"^\s*(?:[-*+]\s+|\d+[.)]\s+)?", "", item).strip().strip("`").strip().rstrip(".").strip("`")
            full = _V2_FULL.search(item)
            if full:
                out.add(full.group(0))
                directory = full.group(0).rsplit("/", 1)[0]
            elif in_context and _V2_REL.match(item):
                out.add("docs/" + item)
                directory = "docs/" + item.rsplit("/", 1)[0]
            elif directory and _V2_BARE.match(item):
                out.add(directory + "/" + item)


def docs_context_docs(section_text: str) -> set[str]:
    """Folded docs, grammar v2 (rules 2-5, #1045 7476557240); rule 1 is `folded_docs`, unchanged.

    A `docs:` / `docs/:` token opens a docs context that runs to the next `. <word>:` or the line end; inside it
    `<dir>/<name>.<ext>` declares `docs/<dir>/<name>.<ext>`. In or out of a context a full `docs/<dir>/<name>.<ext>`
    sets the directory, and a bare `<name>.<ext>` after it in the same `;` group declares under it. Balanced
    parentheses and `§` marks are dropped first. No extension, shorthand or count declares anything.
    """
    out: set[str] = set()
    for line in section_text.splitlines():
        pos = 0
        for opener in _CTX_OPEN.finditer(line):
            if opener.start() < pos:
                continue
            _v2_segment(line[pos:opener.start()], False, out)
            end = _CTX_END.search(line, opener.end())
            stop = end.start() + 1 if end else len(line)
            _v2_segment(line[opener.end():stop], True, out)
            pos = stop
        _v2_segment(line[pos:], False, out)
    return out


def _declared_docs(text: str) -> set[str]:
    """The docs a ticket declares: its Files Changed and Related Docs sections only, plain and folded (v1 and v2)."""
    declared: set[str] = set()
    for heading in ("Files Changed", "Related Docs"):
        section = dcs._extract_section_text(text, heading)
        declared |= dcs._prose_docs_paths(section) | folded_docs(section) | docs_context_docs(section)
    return declared


def docs_reverse(root: Path, closing: dict[str, Path], changed: list[str]) -> Line:
    """Condition 5, reverse half, PR-wide: every changed docs/ path is declared by some ticket file in the PR.

    Accepted besides a closing ticket's own declaration: a doc a `tools/**` generator names as its output
    (`generated_docs`), and a doc declared by any other ticket file this PR changes (read only if it exists at
    head). Folded declarations count, in the two sections only.
    """
    label = "5 changed docs are declared"
    changed_docs = {p for p in changed if p.startswith("docs/")} - dcs._GENERATED_DOCS_EXCLUDED_FROM_REVERSE_CHECK
    if not changed_docs:
        return Line("PR", label, PASS, "no docs/ path changed")
    touched = changed_docs - generated_docs(root)
    if not touched:
        return Line("PR", label, PASS, f"{len(changed_docs)} changed doc(s), all generator outputs")
    declared: set[str] = set()
    for rel in closing.values():
        try:
            text = (root / rel).read_text(encoding="utf-8")
        except OSError:
            return Line("PR", label, "unknown (a closing ticket is not readable)")
        declared |= _declared_docs(text)
    closing_paths = {posix(rel) for rel in closing.values()}
    ticket_prefix = posix(TICKETS) + "/"
    for p in changed:
        if p.startswith(ticket_prefix) and p.endswith(".md") and p not in closing_paths:
            try:
                declared |= _declared_docs((root / p).read_text(encoding="utf-8"))
            except OSError:
                continue  # deleted or unreadable: declares nothing
    uncovered = dcs._touched_docs_paths_uncovered(touched, declared)
    if uncovered:
        return Line("PR", label, FLAG, "no closing ticket declares: " + ", ".join(_safe(u, 80) for u in uncovered[:5]))
    return Line("PR", label, PASS, f"{len(changed_docs)} changed doc(s) declared or generated")


def ledger_line(root: Path, ids: list[str]) -> Line:
    """Condition 8: blocking gate verdicts on the closing tickets with no explicit or derived outcome."""
    try:
        view = gate_ledger.resolved_view(gate_ledger.load_rows(root / AGENT_MONITORING / "data"))
    except Exception as exc:  # noqa: BLE001
        return Line("PR", "8 gate verdicts resolved", f"unknown (read failed: {type(exc).__name__})")
    open_rows = [v for v in gate_ledger.unresolved(view) if v.get("ticket_id") in set(ids)]
    if open_rows:
        cells = [f"{_safe(v.get('ticket_id'), 70)} {_safe(v.get('gate_id'), 60)} {_safe(v.get('verdict'), 20)}"
                 for v in open_rows[:5]]
        return Line("PR", "8 gate verdicts resolved", FLAG, f"{len(open_rows)} unresolved: " + "; ".join(cells))
    return Line("PR", "8 gate verdicts resolved", PASS, "no unresolved blocking verdict on the closing tickets")


# --------------------------------------------------------------------------- lanes and the floors


@dataclass
class Job:
    """One test.yml job: its `if:` text and the tests/ paths its pytest steps name."""

    name: str
    if_expr: str
    paths: set[str]
    display: str = ""  # `name:` in test.yml, what the Actions jobs API returns; the id when there is none

    def matches_api_name(self, api_name: object) -> bool:
        """The jobs API names a job by its display name; a matrix job adds ` (<values>)`."""
        shown = self.display or self.name
        return isinstance(api_name, str) and (api_name == shown or api_name.startswith(shown + " ("))


def parse_jobs(workflow_text: str) -> list[Job]:
    """Every job in test.yml except the setup jobs and this gate job, with its `if:` text and pytest paths."""
    data = yaml.safe_load(workflow_text)
    paths = parse_job_pytest_paths(workflow_text)
    return [Job(n, str(j.get("if", "") or ""), set(paths.get(n, set())), str(j.get("name") or n))
            for n, j in (data.get("jobs") or {}).items() if n not in SETUP_JOBS and n != GATE_JOB]


def _output(needs: dict, job: str, key: str) -> str:
    return str(((needs.get(job) or {}).get("outputs") or {}).get(key, ""))


def lane_state(ctx: Context, job: Job, jobs: dict[str, Job]) -> "tuple[str, str, bool]":
    """(state, detail, accepted) for one job's result. `accepted` means ran and passed, or skipped for a known reason."""
    if job.name in ADVISORY_JOBS:
        return ADVISORY_JOBS[job.name], "", True
    entry = (ctx.needs or {}).get(job.name)
    if not isinstance(entry, dict) or "result" not in entry:
        return "unknown (no result)", "", False
    result = entry["result"]
    if result == "success":
        return "ran, passed", "", True
    if result in ("failure", "cancelled"):
        return FLAG, f"{job.name} {result}", False
    if result != "skipped":
        return f"unknown (result {_safe(result, 20)})", "", False
    return _skip_reason(ctx, job, jobs)


def _skip_reason(ctx: Context, job: Job, jobs: dict[str, Job]) -> "tuple[str, str, bool]":
    """Why a lane was skipped, in order: no affected path, covered by perf, unchanged re-sync (only for a lane that
    would otherwise have run), event-limited. A path skip is the reason whatever the re-sync gate said."""
    needs = ctx.needs or {}
    flags = re.findall(r"needs\.changed-files\.outputs\.(\w+)", job.if_expr)
    if flags and not any(_output(needs, "changed-files", f) == "true" for f in flags):
        return "skipped (no affected path)", "", True
    if job.name == "scenario-lane" and _output(needs, "changed-files", "run_perf_cert_arena") == "true":
        perf = jobs.get("perf-cert-arena")
        if perf is None:
            return "unknown (perf-cert-arena not in test.yml)", "", False
        state, detail, ok = lane_state(ctx, perf, jobs)
        return f"skipped (covered by perf-cert-arena: {state})", detail, ok
    if "resync-gate" in job.if_expr and _output(needs, "resync-gate", "pr_content_unchanged") == "true":
        return _resync_walk(ctx, job)
    if "needs." not in job.if_expr and ("github.event_name" in job.if_expr or "github.ref" in job.if_expr):
        return f"skipped (not run on {ctx.event})", "", True
    return FLAG, "skipped, unexplained", False


def _resync_walk(ctx: Context, job: Job) -> "tuple[str, str, bool]":
    """An unchanged re-sync skipped the lane: walk earlier runs of this branch, newest first, at most RESYNC_WALK, to
    the first that ran it. `success` is an accepted skip, `failure` a flag; a skipped or cancelled run is stepped over."""
    if ctx.api is None or not ctx.repo or not ctx.head_ref:
        return "unknown (unchanged re-sync; earlier runs not readable)", "", False
    status, runs = ctx.api(f"/repos/{ctx.repo}/actions/workflows/test.yml/runs?branch={ctx.head_ref}"
                           f"&event=pull_request&per_page={RESYNC_WALK}")
    if status != 200 or not isinstance(runs, dict):
        return "unknown (unchanged re-sync; runs API failed)", "", False
    for run in (runs.get("workflow_runs") or [])[:RESYNC_WALK]:
        if run.get("head_sha") == ctx.head_sha:
            continue
        status, jobs = ctx.api(f"/repos/{ctx.repo}/actions/runs/{run.get('id')}/jobs?filter=latest&per_page=100")
        if status != 200 or not isinstance(jobs, dict):
            return "unknown (unchanged re-sync; jobs API failed)", "", False
        match = [j for j in jobs.get("jobs") or [] if job.matches_api_name(j.get("name"))]
        if not match:
            continue
        sha, conclusion = str(run.get("head_sha", ""))[:9], match[0].get("conclusion")
        if conclusion == "success":
            return f"skipped (unchanged re-sync; passed on {sha})", "", True
        if conclusion == "failure":
            return FLAG, f"unchanged re-sync; last run that ran it, on {sha}, failed", False
        # skipped (an earlier re-sync), cancelled or still running: not evidence either way; keep walking
    return f"unknown (unchanged re-sync; no earlier run in the last {RESYNC_WALK} passed or failed this lane)", "", False


def expected_dirs(changed: list[str]) -> "tuple[list[str], list[str]]":
    """(expected test directories, changed src/ files with no mapping)."""
    dirs = sorted({d for p in changed if (d := expected_test_dirs_for(p))})
    unmapped = sorted(p for p in changed if p.startswith("src/") and expected_test_dirs_for(p) is None)
    return dirs, unmapped


def floor_from_lanes(ctx: Context, jobs: list[Job], dirs: list[str]) -> dict[str, Line]:
    """2a: per expected directory, the result of every PR lane that covers it whole (all must be accepted)."""
    by_name = {j.name: j for j in jobs}
    out: dict[str, Line] = {}
    for d in dirs:
        bare = d.rstrip("/")
        covering = [j for j in jobs if any(t == bare or bare.startswith(t + "/") or t == "tests" for t in j.paths)]
        partial = [j for j in jobs if any(t.startswith(bare + "/") for t in j.paths)]
        if not covering:
            state = "partial" if partial else FLAG
            detail = ("lanes name only files or subdirectories: " + ", ".join(j.name for j in partial)) if partial \
                else "not in any PR lane"
            out[d] = Line("floor (CI lanes)", d, state, detail)
            continue
        results = [(j.name, *lane_state(ctx, j, by_name)) for j in covering]
        bad = [r for r in results if not r[3]]
        if not bad:
            if all(r[1] == "ran, passed" for r in results):
                out[d] = Line("floor (CI lanes)", d, "ran, passed", ", ".join(r[0] for r in results))
            else:
                out[d] = Line("floor (CI lanes)", d, ACCEPTED_SKIP, "; ".join(f"{n}: {s}" for n, s, _, _ in results))
            continue
        unknown = [r for r in bad if r[1].startswith("unknown")]
        state = FLAG if len(unknown) < len(bad) else "unknown (a covering lane has no usable result)"
        out[d] = Line("floor (CI lanes)", d, state, "; ".join(f"{n}: {s}{' ' + x if x else ''}" for n, s, x, _ in bad))
    return out


def summary_commands(body: str) -> list[str]:
    """Run commands recorded in a Test Summary: backticked spans naming pytest or ci_lanes, else such bare lines."""
    text = dcs._extract_section_text(body, "Test Summary")
    commands = _CMD_SPAN.findall(text)
    if not commands:
        commands = [m.group(1) for ln in text.splitlines() if (m := _BARE_CMD.match(ln))]
    return [c.strip() for c in commands if c.strip()]


def floor_from_closer(body: str, dirs: list[str]) -> list["tuple[str, str]"]:
    """2b (self-reported): per expected directory, what the ticket's Test Summary says was run."""
    commands = summary_commands(body)
    ci_lanes = any("tools.delivery.ci_lanes" in c or "tools/delivery/ci_lanes.py" in c for c in commands)
    out = []
    for d in dirs:
        bare = d.rstrip("/")
        if not commands:
            out.append((d, "no command recorded"))
        elif any(_directory_is_covered(d, c) for c in commands):
            out.append((d, "named"))
        elif any(re.search(r"(?:^|\s)" + re.escape(bare) + r"/\S", c) for c in commands):
            out.append((d, "partial (files only)"))
        elif ci_lanes:
            out.append((d, "ci_lanes run claimed"))
        else:
            out.append((d, "not named"))
    return out


# --------------------------------------------------------------------------- architecture verdict


def _jsonl(paths: list[Path]) -> list[dict]:
    rows = []
    for p in paths:
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                rows.append(row)
    return rows


def arch_records(root: Path, ids: list[str]) -> "tuple[dict[str, list[str]], dict[str, list[str]]]":
    """(counted records, self-recorded rows) per closing ticket id. Raises OSError on an unreadable shard."""
    data = root / AGENT_MONITORING / "data"
    run_ticket = {r.get("run_id"): r.get("ticket_id") for r in _jsonl(shard_paths(data, "runs")) if r.get("run_id")}
    wanted = set(ids)
    counted: dict[str, list[str]] = {t: [] for t in ids}
    selfrec: dict[str, list[str]] = {t: [] for t in ids}
    for r in _jsonl(shard_paths(data, "events")):
        if r.get("phase") != ARCH_PHASE or r.get("status") not in ("ok", "failed"):
            continue
        tid = r.get("ticket_id") or run_ticket.get(r.get("run_id")) or r.get("run_id")
        if tid not in wanted:
            continue
        if r.get("agent") == ARCH_AGENT:
            counted[tid].append(f"{ARCH_AGENT} {r.get('status')}")
        else:
            selfrec[tid].append(f"{_safe(r.get('agent'), 40)} {r.get('status')}")
    for v in gate_ledger.load_rows(data):
        if v.get("gate_id") == ARCH_GATE_ID and v.get("ticket_id") in wanted and v.get("verdict"):
            counted[v["ticket_id"]].append(f"gate {_safe(v.get('verdict'), 20)}")
    return counted, selfrec


def arch_line(root: Path, ids: list[str], changed: list[str]) -> list[Line]:
    """The architecture-verdict lines for a PR that changes src/: `recorded n of m`, never a bare `recorded`."""
    if not any(p.startswith("src/") for p in changed):
        return []
    sec, label = "architecture verdict", "src/ changed"
    note = "self-reported, not bound to the head SHA; a review in a PR comment is not read"
    if not ids:
        return [Line(sec, label, MISSING, f"no closing ticket; {note}")]
    try:
        counted, selfrec = arch_records(root, ids)
    except (OSError, ValueError) as exc:
        return [Line(sec, label, f"unknown (read failed: {type(exc).__name__})")]
    have = [t for t in ids if counted[t]]
    lines = [Line(sec, label, f"{RECORDED} {len(have)} of {len(ids)} closing tickets" if have else MISSING, note)]
    for t in ids:
        if counted[t]:
            lines.append(Line(sec, t, RECORDED, ", ".join(counted[t][:3])))
        else:
            extra = f"; self-recorded (not counted): {', '.join(selfrec[t][:3])}" if selfrec[t] else ""
            lines.append(Line(sec, t, MISSING, f"no {ARCH_AGENT} record{extra}"))
    return lines


# --------------------------------------------------------------------------- OD-12


def _paged(api: Api, path: str) -> "tuple[list, int]":
    """Every item of a paged list endpoint, or ([], status) on the first failed page (status 200 means success)."""
    items: list = []
    page = 1
    while True:
        status, body = api(f"{path}&per_page=100&page={page}")
        if status != 200 or not isinstance(body, list):
            return [], status or -1
        items += body
        if len(body) < 100:
            return items, 200
        page += 1


def _closes_in(files: list, wanted: dict[str, str]) -> list[str]:
    """Ticket ids another PR's file list closes: added under done/, or renamed into done/ from outside it."""
    done = posix(TICKETS / "done") + "/"
    out = []
    for f in files:
        path = str(f.get("filename", ""))
        moved_in = f.get("status") == "renamed" and not str(f.get("previous_filename", "")).startswith(done)
        if path.startswith(done) and Path(path).name in wanted and (f.get("status") == "added" or moved_in):
            out.append(wanted[Path(path).name])
    return out


def od12_line(ctx: Context, ids: list[str]) -> Line:
    """Another open PR that also closes one of these tickets, by file name under done/."""
    sec, label = "PR", "OD-12 other open PR closes the same ticket"
    if not ids:
        return Line(sec, label, "NA (no ticket closed)")
    if ctx.api is None or not ctx.repo:
        return Line(sec, label, "unknown (no API access)")
    prs, status = _paged(ctx.api, f"/repos/{ctx.repo}/pulls?state=open")
    if status != 200:
        return Line(sec, label, f"unknown (pulls API {status})")
    others = [pr for pr in prs if pr.get("number") != ctx.pr_number]
    if len(others) > OD12_MAX_PRS:
        return Line(sec, label, f"unknown ({len(others)} open PRs, over the cap of {OD12_MAX_PRS})")
    wanted, hits = {f"{t}.md": t for t in ids}, []
    for pr in others:
        files, status = _paged(ctx.api, f"/repos/{ctx.repo}/pulls/{pr.get('number')}/files?")
        if status != 200:
            return Line(sec, label, f"unknown (files API {status} on #{pr.get('number')})")
        if len(files) >= OD12_FILES_LIMIT:
            return Line(sec, label, f"unknown (#{pr.get('number')} is at the files endpoint limit)")
        hits += [f"#{pr.get('number')} also closes {t}" for t in _closes_in(files, wanted)]
    limit = "file names only; unpushed closures are not seen"
    if hits:
        return Line(sec, label, FLAG, "; ".join(hits[:5]) + f" ({limit})")
    return Line(sec, label, "none found", limit)


# --------------------------------------------------------------------------- batching (ride-along)


def is_game_code(path: str) -> bool:
    """True for a path on the owner's game-code list (#1093 7836193209 item 6)."""
    return path.startswith(GAME_CODE_PREFIXES)


def track_of(head_ref: str, changed: list[str]) -> "tuple[str | None, str]":
    """(track, how): the branch prefix naming a domain, else the one domain owning every owned changed file."""
    roster = load_roster()
    candidates = [(d.name, d.name) for d in roster.domains] + list(BRANCH_ALIASES.items())
    best = max((dom for pre, dom in candidates if head_ref.startswith((pre + "-", pre + "/"))),
               key=len, default=None)
    if best:
        return best, "prefix"
    domains = {r.domains[0] for p in changed if (r := route_path(p, roster)).status == OWNED and r.domains}
    return (next(iter(domains)), "route") if len(domains) == 1 else (None, "")


def _standalone_reason(body: object) -> str | None:
    """The text after a `Standalone:` line in a PR body, or None."""
    m = _STANDALONE.search(body) if isinstance(body, str) else None
    return _safe(m.group(1)) if m else None


def _parse_ts(value: object) -> datetime | None:
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


def _closed_since(api: Api, repo_path: str, since: datetime) -> "tuple[list, int]":
    """Closed PRs, newest update first, stopping at the first page whose last item was updated before `since`.

    merged_at <= updated_at, so nothing merged inside the window can be on a later page.
    """
    items: list = []
    page = 1
    while True:
        status, body = api(f"{repo_path}/pulls?state=closed&sort=updated&direction=desc&per_page=100&page={page}")
        if status != 200 or not isinstance(body, list):
            return [], status or -1
        items += body
        last = _parse_ts(body[-1].get("updated_at")) if body else None
        if len(body) < 100 or (last is not None and last < since):
            return items, 200
        page += 1


def _recent_no_code(ctx: Context, track: str, since: datetime) -> "tuple[list[str], str]":
    """(#n of the other no-code PRs merged on the track since `since`, '' or an `unknown (...)` state)."""
    prs, status = _closed_since(ctx.api, f"/repos/{ctx.repo}", since)
    if status != 200:
        return [], f"unknown (pulls API {status})"
    recent = []
    for pr in prs:
        merged = _parse_ts(pr.get("merged_at")) if pr.get("merged_at") else None
        if merged and merged >= since and pr.get("number") != ctx.pr_number:
            recent.append(pr)
    if len(recent) > OD12_MAX_PRS:
        return [], f"unknown ({len(recent)} merged PRs in the window, over the cap of {OD12_MAX_PRS})"
    hits = []
    for pr in recent:
        if _standalone_reason(pr.get("body")):
            continue
        files, status = _paged(ctx.api, f"/repos/{ctx.repo}/pulls/{pr.get('number')}/files?")
        if status != 200:
            return [], f"unknown (files API {status} on #{pr.get('number')})"
        if len(files) >= OD12_FILES_LIMIT:
            return [], f"unknown (#{pr.get('number')} is at the files endpoint limit)"
        names = [str(f.get("filename", "")) for f in files]
        ref = str((pr.get("head") or {}).get("ref", ""))
        if not any(is_game_code(n) for n in names) and track_of(ref, names)[0] == track:
            hits.append(f"#{pr.get('number')}")
    return hits, ""


def batching_line(ctx: Context, now: datetime | None = None) -> Line:
    """Report-only: a no-code PR when another no-code PR on its track merged in the last 24 h."""
    sec, label = "PR", "batching (ride-along)"
    limit = "report-only; the 'only open PR on its track' exception is not visible after a merge"
    if ctx.changed is None:
        return Line(sec, label, "unknown (diff not readable)")
    if any(is_game_code(p) for p in ctx.changed):
        return Line(sec, label, "NA (game code)")
    if ctx.api is None or not ctx.repo or ctx.pr_number is None:
        return Line(sec, label, "unknown (no API access)")
    track, how = track_of(ctx.head_ref, ctx.changed)
    if track is None:
        return Line(sec, label, "unknown (track)", limit)
    status, own = ctx.api(f"/repos/{ctx.repo}/pulls/{ctx.pr_number}")
    if status != 200 or not isinstance(own, dict):
        return Line(sec, label, f"unknown (pulls API {status})")
    reason = _standalone_reason(own.get("body"))
    if reason:
        return Line(sec, label, f"pass (standalone: {reason})")
    since = (now or datetime.now(timezone.utc)) - timedelta(hours=BATCH_WINDOW_H)
    hits, problem = _recent_no_code(ctx, track, since)
    if problem:
        return Line(sec, label, problem)
    if hits:
        return Line(sec, label, FLAG, f"{', '.join(hits[:5])} merged on track {track} ({how}) in the last "
                                      f"{BATCH_WINDOW_H} h with no game code; ride with it, or say why on a "
                                      f"'Standalone: <reason>' line ({limit})")
    return Line(sec, label, PASS, f"no other no-code PR on track {track} merged in the last {BATCH_WINDOW_H} h ({limit})")


def batching_report_line(ctx: Context) -> Line:
    """`batching_line`, with any failure turned into an `unknown` row so no other line changes."""
    try:
        return batching_line(ctx)
    except Exception as exc:  # noqa: BLE001 -- a report line must never fail the check
        return Line("PR", "batching (ride-along)", f"unknown (read failed: {type(exc).__name__})", _safe(exc))


# --------------------------------------------------------------------------- the report


def _lane_lines(ctx: Context) -> "tuple[list[Line], list[Job] | None]":
    """Header lines for test.yml and NEEDS_JSON, then one line per job result."""
    lines: list[Line] = []
    jobs: list[Job] | None = None
    if ctx.workflow_text is None:
        lines.append(Line("run", "test.yml", "unknown (not readable)"))
    else:
        try:
            jobs = parse_jobs(ctx.workflow_text)
        except (yaml.YAMLError, AttributeError, TypeError) as exc:
            lines.append(Line("run", "test.yml", f"unknown (parse failed: {type(exc).__name__})"))
    if ctx.needs is None:
        lines.append(Line("run", "NEEDS_JSON", "unknown (missing or malformed)"))
    if jobs is not None:
        by_name = {j.name: j for j in jobs}
        lines += [Line("lanes", j.name, *lane_state(ctx, j, by_name)[:2]) for j in jobs]
    return lines, jobs


def _closing_lines(ctx: Context, changed: list[str]) -> "tuple[list[Line], dict[str, str]]":
    """Which tickets the PR closes, their conditions, and the PR-wide conditions 5 (reverse) and 8."""
    head_done = done_ticket_files(ctx.root)
    if ctx.base_done is None:
        return [Line("PR", "closing tickets", "unknown (base tree not readable)")], {}
    ids = closed_tickets(head_done, ctx.base_done)
    ctx.closing = ids
    lines = [Line("PR", "closing tickets", "info", ", ".join(ids) if ids else "no ticket closed")]
    bodies: dict[str, str] = {}
    for t in ids:
        lines += ticket_conditions(ctx, t, head_done[t], changed)
        try:
            bodies[t] = _ticket_body(ctx.root, head_done[t])
        except OSError:
            bodies[t] = ""
    if ids:
        lines.append(docs_reverse(ctx.root, {t: head_done[t] for t in ids}, changed))
        lines.append(ledger_line(ctx.root, ids))
    return lines, bodies


def _lane_floor_lines(ctx: Context, jobs: list[Job], dirs: list[str], changed: list[str]) -> list[Line]:
    """2a per directory, condition 7 for src/, and layer 2 when tools or agent definitions change."""
    by_name = {j.name: j for j in jobs}
    floor = floor_from_lanes(ctx, jobs, dirs)
    lines = list(floor.values())
    src_dirs = sorted({d for p in changed if p.startswith("src/") and (d := expected_test_dirs_for(p))})
    if src_dirs:
        bad = [d for d in src_dirs if floor[d].state not in ("ran, passed", ACCEPTED_SKIP)]
        lines.append(Line("PR", "7 src/ test directories ran", FLAG if bad else PASS,
                          ("not passed: " + ", ".join(bad)) if bad else f"{len(src_dirs)} directories"))
    else:
        lines.append(Line("PR", "7 src/ test directories ran", "NA (no mapped src/ change)"))
    if any(p.startswith(LAYER2_PREFIXES) for p in changed):
        for name in LAYER2_LANES:
            job = by_name.get(name)
            state, detail, _ = lane_state(ctx, job, by_name) if job else ("unknown (not in test.yml)", "", False)
            lines.append(Line("layer 2", name, state, detail))
    return lines


def _closer_floor_lines(bodies: dict[str, str], dirs: list[str]) -> list[Line]:
    sec = "floor (closer's run, self-reported)"
    lines = []
    for t, body in bodies.items():
        if _tier(body) == "epic":
            lines.append(Line(sec, t, "NA (epic)"))
        else:
            lines += [Line(sec, f"{t} {d}", value) for d, value in floor_from_closer(body, dirs)]
    return lines


def route_report_line(ctx: Context) -> Line:
    """The report-only delivery route of the PR. Always `info` or `unknown`, never a flag (the PR's own router, §28a)."""
    if not (ctx.base_sha and ctx.head_sha):
        return Line("PR", "route", "unknown (merge base not readable)")
    try:
        result = route_select.compute(ctx.root, ctx.base_sha, ctx.head_sha, route_select.Options(with_details=False))
    except Exception as exc:  # noqa: BLE001 -- a report line must never fail the check
        return Line("PR", "route", f"unknown (read failed: {type(exc).__name__})", _safe(exc))
    return Line("PR", "route", "info", _safe(route_select.route_line(result), 200))


def build(ctx: Context) -> list[Line]:
    """Every line of the report. Pure apart from the reads `ctx` names; never raises on a failed read."""
    if ctx.event != "pull_request":
        return [Line("run", "event", f"NA (nothing checked on {ctx.event})")]
    lines = [Line("run", "head", "info", _safe(ctx.head_sha, 40))] + [Line("run", "note", "info", n) for n in ctx.notes]
    lane_lines, jobs = _lane_lines(ctx)
    lines += lane_lines
    if ctx.changed is None:
        return [*lines, Line("PR", "changed files", "unknown (diff not readable)")]
    changed = ctx.changed
    gov = sorted(p for p in changed if is_governing_path(p))
    lines.append(Line("PR", "governing paths", "info", ", ".join(gov) if gov else "none"))
    lines.append(route_report_line(ctx))
    closing_lines, bodies = _closing_lines(ctx, changed)
    lines += closing_lines
    ids = list(bodies)
    dirs, unmapped = expected_dirs(changed)
    if ids and all(_tier(b) == "epic" for b in bodies.values()):
        lines.append(Line("floor (CI lanes)", "all", "NA (epic)"))
    elif jobs is not None:
        lines += _lane_floor_lines(ctx, jobs, dirs, changed)
    if unmapped:
        lines.append(Line("floor (CI lanes)", "unmapped src/", "info",
                          f"{len(unmapped)} changed src/ file(s) map to no test directory: {', '.join(unmapped[:5])}"))
    lines.append(Line("floor (CI lanes)", "limits", "info",
                      "lanes deselect slow and extra_slow; CI results are PR-wide, shared by every closing ticket"))
    lines += _closer_floor_lines(bodies, dirs)
    lines += arch_line(ctx.root, ids, changed)
    lines.append(od12_line(ctx, ids))
    lines.append(batching_report_line(ctx))
    return lines


def render(lines: list[Line]) -> str:
    """Markdown tables per section, under the report-only header."""
    out = ["## Close check (report-only)", "", HEADER, ""]
    section = None
    for ln in lines:
        if ln.section != section:
            section = ln.section
            out += ["", f"### {section}", "", "| item | state | detail |", "|---|---|---|"]
        out.append(f"| {_safe(ln.label, 120)} | {_safe(ln.state, 120)} | {_safe(ln.detail, 200)} |")
    return "\n".join(out) + "\n"


# --------------------------------------------------------------------------- CI inputs


def _git(root: Path, *args: str) -> str | None:
    try:
        res = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True, check=False, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    return res.stdout if res.returncode == 0 else None


def github_api(token: str) -> Api:
    """A GET-only REST caller: (status, parsed JSON); status 0 on a network or decode error."""
    def call(path: str) -> "tuple[int, object]":
        req = urllib.request.Request(f"https://api.github.com{path}", headers={
            "Accept": "application/vnd.github+json", "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28"})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:  # noqa: S310 -- fixed https host
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            return exc.code, None
        except (urllib.error.URLError, OSError, ValueError):
            return 0, None
    return call


def context_from_env(root: Path, env: "dict[str, str]") -> Context:
    """The CI inputs: env values, the checked-out test.yml, and git reads for the diff and the base done/ list."""
    event = env.get("EVENT_NAME", "")
    base, head = env.get("BASE_SHA", ""), env.get("HEAD_SHA", "")
    try:
        needs = json.loads(env["NEEDS_JSON"])
        needs = needs if isinstance(needs, dict) else None
    except (KeyError, ValueError):
        needs = None
    try:
        workflow_text: str | None = (root / WORKFLOW_REL).read_text(encoding="utf-8")
    except OSError:
        workflow_text = None
    changed: list[str] | None = None
    base_done: set[str] | None = None
    merge_base = ""
    if event == "pull_request" and base and head:
        merge_base = (_git(root, "merge-base", base, head) or "").strip()
        if merge_base:
            diff = _git(root, "diff", "--name-only", f"{merge_base}...{head}")
            changed = [p for p in diff.splitlines() if p] if diff is not None else None
            listing = _git(root, "ls-tree", "-r", "--name-only", merge_base, "--", posix(TICKETS / "done"))
            base_done = {Path(p).name for p in listing.splitlines() if p} if listing is not None else None
    pr = env.get("PR_NUMBER", "")
    token = env.get("GITHUB_TOKEN", "")
    return Context(root=root, event=event, changed=changed, base_done=base_done, needs=needs,
                   workflow_text=workflow_text, head_sha=head, head_ref=env.get("HEAD_REF", ""),
                   pr_number=int(pr) if pr.isdigit() else None, repo=env.get("GITHUB_REPOSITORY", ""),
                   base_sha=merge_base,
                   api=github_api(token) if token else None)


def main(argv: list[str] | None = None) -> int:
    """Print the report and append it to the step summary; exit 0 whatever it finds."""
    parser = argparse.ArgumentParser(description="Report-only post-close check for a PR (exit 0 on findings).")
    parser.add_argument("mode", choices=["ci"])
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args(argv)
    text = render(build(context_from_env(args.root.resolve(), dict(os.environ))))
    print(text)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
