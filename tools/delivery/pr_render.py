"""Renders a PR title and body from the ticket files on the current branch, instead of composing
them by hand each time (TCK-20260924-DELIVERY-PR-RENDERER).

The organising idea (plan.md §3.1): the PR title and body are *rendered* from the tickets already
on the branch, not separately authored. Everything above `## Review notes` in the body comes from
ticket content; `## Review notes` is never generated — see its own docstring note below.

The body layout is `tools/delivery/templates/pr_body.md` (TCK-20261130-PR-BODY-RENDERED-FROM-A-TEMPLATE-FILE): the only
source of section order, headings, fillers and per-ticket line caps. Reorder or rename a section, or change a cap, there;
code changes only to add a filler (`FILLERS`). A section over its cap is cut and ends with a full-text pointer.

**Title format**: always `"<scope>: <text> (<N> ticket(s))"`, for every N >= 1. Plan §3.5's
abstract template shows a bare `<scope>: <what landed>` for a single ticket with no count suffix,
but its own three worked real-repo examples (PRs #240, #237, #229) — including the two
single-ticket ones — all end with `(1 ticket)`/`(N tickets)`. This module follows the worked
examples, per the ticket's own Implementation Notes instruction to use them as fixtures, rather
than the abstract block's single-ticket shorthand.

**`## Verification` reads each ticket's own recorded `## Test Summary`/`## Completion Summary`
text, never a live re-run of `done_checker_static.py`.** A live re-run reflects the *current*
working tree (e.g. `data_runs_clean` scans `data/runs/` as it exists right now, which drifts
constantly in a shared worktree), not what was true when that ticket actually closed. The ticket's
own recorded text is the historically accurate answer a PR reviewer wants. "Known gaps" is a literal
scan of those two sections for a line containing the substring `FAIL` or a line beginning `Known gap:`
(after an optional list marker; case-sensitive), surfacing the containing line. The `Known gap:` marker
is the one explicit way to state a gap that is not a `FAIL`; prose that merely mentions a gap is not read.
A line beginning `Revert evidence` is proof a test catches the bug, not a gap, and is skipped.

**Ticket discovery**: commit-subject `TCK-` IDs (`git log <base>..HEAD --format=%s`) are the
*primary* signal (Scope item 2); ticket IDs implied by changed paths under `agent-working/tickets/` are a
secondary, reconciling signal. A mismatch between the two is reported as a warning, never resolved
silently — the render still uses the commit-subject set.

Out of scope, deliberately: opening/editing/posting to a PR (`gh pr create`/`gh pr edit` remain
user-authorized actions taken deliberately, never a side effect of rendering), ticket IDs in the
title (settled: `Closes:` in the body only), any attribution trailer (structurally absent, not
merely omitted — no `Co-Authored-By`, no session link, no "Generated with" line, ever), generating
`## Review notes` (if it can be generated it is not review), and rewriting ticket content to make a
better body (a thin Request Summary renders a thin body — that is the correct, honest signal).
`--check` never exits non-zero for a real difference; only a genuine internal error does.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import textwrap
from pathlib import Path
from typing import Callable, Dict, List, NamedTuple, Optional

try:
    from tools.validate_frontmatter import extract_frontmatter
    from tools.ticket_field_values import strip_block_comments
    from tools.generate_registry import parse_body_section, _strip_frontmatter
    from tools.delivery.pr_status import CommandResult, default_run_command
    from tools.delivery.pr_body_lint import LIFECYCLE_LINE, find_attribution
except ImportError:
    # Fallback for direct script execution (`python3 tools/delivery/pr_render.py`), where `tools/`
    # has no __init__.py and isn't a namespace package relative to the invocation's own sys.path[0].
    _TOOLS_DIR = Path(__file__).resolve().parent.parent
    if str(_TOOLS_DIR) not in sys.path:
        sys.path.insert(0, str(_TOOLS_DIR))
    if str(_TOOLS_DIR / "delivery") not in sys.path:
        sys.path.insert(0, str(_TOOLS_DIR / "delivery"))
    from validate_frontmatter import extract_frontmatter  # noqa: E402
    from ticket_field_values import strip_block_comments  # noqa: E402
    from generate_registry import parse_body_section, _strip_frontmatter  # noqa: E402
    from pr_status import CommandResult, default_run_command  # noqa: E402
    from pr_body_lint import LIFECYCLE_LINE, find_attribution  # noqa: E402
_REPO_ROOT_STR = str(Path(__file__).resolve().parents[2])
if _REPO_ROOT_STR not in sys.path:
    sys.path.append(_REPO_ROOT_STR)
from tools.agent_working_paths import STORED_ARTIFACTS, TICKETS, posix  # noqa: E402
from tools.delivery import route_select  # noqa: E402
from tools.sessions.classify import is_governing_path  # noqa: E402

LIFECYCLE_SECTION = "Durable state, lifecycle and clocks"  # the ticket body heading; same string as tools/ticket_field_values.py
_TICKET_ID_RE = re.compile(r"TCK-[0-9]{8}-[A-Z0-9-]+")
_REVIEW_NOTES_PLACEHOLDER = (
    "<!-- UNFILLED: write review notes by hand before opening the PR. A PR that changes game behaviour can add, as a plain line: "
    "Watch: <what a full world should show>. Wrong if: <what would be wrong> [count=<event>; wrong=<event>] "
    "(the bracket part is optional) -->"
)
# TCK-20260927-PR-RENDER-NO-RECORDED-TICKET-EXCLUSION: an intentional exclusion of a commit-
# subject-discovered ticket (e.g. one named only as context in a bookkeeping commit, already
# closed on a prior PR) is recorded as an HTML comment in the rendered body itself, never a
# git-committed file — a committed file would land on `main` at squash-merge and accumulate across
# every PR that ever used it (see this ticket's own investigation.md for the retracted first-pass
# design and why). Same "invisible in GitHub's rendered view, present in raw body text" convention
# `_REVIEW_NOTES_PLACEHOLDER` above already uses.
_EXCLUSION_COMMENT_RE = re.compile(
    r'<!--\s*pr-render:exclude\s+(TCK-[0-9]{8}-[A-Z0-9-]+)\s+reason="([^"]*)"\s*-->'
)
_DEFAULT_TEMPLATE_PATH = Path(_REPO_ROOT_STR) / "tools" / "delivery" / "templates" / "pr_body.md"
_DEFAULT_TICKETS_ROOT = TICKETS
_DEFAULT_LAYER_REGISTRY = Path("registries/layer_registry.jsonl")


def _dedup_preserve_order(items: list) -> list:
    seen = set()
    out = []
    for item in items:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def discover_commit_ticket_ids(run_command=default_run_command, base_ref: str = "origin/main") -> list:
    result = run_command(["git", "log", f"{base_ref}..HEAD", "--format=%s"])
    if result.returncode != 0:
        return []
    ids = []
    for line in result.stdout.splitlines():
        ids.extend(_TICKET_ID_RE.findall(line))
    return _dedup_preserve_order(ids)


def _changed_since_merge_base(run_command: Callable, base_ref: str, *options: str) -> list:
    """Sorted paths this branch changed since its merge base with `base_ref` that also still differ from `base_ref`.

    Neither diff is enough alone (TCK-20261224-PR-RENDER-LISTS-MAINS-TICKETS-WHEN-THE-BRANCH-IS-BEHIND): `base..HEAD` compares
    two trees, so it also lists what only main changed when the branch is behind; `base...HEAD` also lists commits that already
    landed on main as a squash merge. A pure rename by the branch is not a change. The tree diff runs without rename detection,
    or a file only main has could pair with one of the branch's. When git cannot give the merge-base diff (no common history),
    the tree diff alone is the answer; the governing section then says that the diff was unreadable."""
    tree = run_command(["git", "diff", *options, "--no-renames", f"{base_ref}..HEAD"])
    if tree.returncode != 0:
        return []
    differs = {line.split("\t")[-1].strip() for line in tree.stdout.splitlines() if line.strip()}
    own = run_command(["git", "diff", *options, f"{base_ref}...HEAD"])
    if own.returncode != 0:
        return sorted(differs)
    rows = [line.split("\t") for line in own.stdout.splitlines() if line.strip()]
    return sorted(differs & {row[-1].strip() for row in rows if not (len(row) > 1 and row[0].startswith("R"))})


def discover_changed_ticket_ids(run_command=default_run_command, base_ref: str = "origin/main") -> list:
    """Ticket IDs whose file content changed under the tickets root. A pure rename (a folder move,
    similarity 100%) changes no ticket, so it is not reported; rename detection needs the whole diff, so the
    tickets-root filter is applied here rather than as a git pathspec."""
    prefix = posix(TICKETS) + "/"
    ids = []
    for path in _changed_since_merge_base(run_command, base_ref, "--name-status", "--find-renames=100%"):
        if path.startswith(prefix):
            ids.extend(_TICKET_ID_RE.findall(path))
    return _dedup_preserve_order(ids)


def discover_filed_ticket_paths(run_command: Callable = default_run_command, base_ref: str = "origin/main") -> list:
    """Ticket files this branch ADDS under `todos/` (any subfolder) or `inprogress/`, i.e. the tickets it files.
    Independent of commit subjects; a ticket moved to `done/` is not an add under either folder, so it is not listed."""
    roots = tuple(f"{posix(TICKETS)}/{folder}/" for folder in ("todos", "inprogress"))
    added = _changed_since_merge_base(run_command, base_ref, "--name-only", "--diff-filter=A")
    return [p for p in added if p.endswith(".md") and p.startswith(roots) and Path(p).name != "SEQUENCE.md"]


def discover_changed_files(run_command=default_run_command, base_ref: str = "origin/main") -> list:
    """Files this branch changed, for the file summary of a branch that closes no ticket."""
    return _changed_since_merge_base(run_command, base_ref, "--name-only")


def discover_governing_files(run_command=default_run_command, base_ref: str = "origin/main") -> tuple:
    """(files this branch changed against its merge base with `base_ref`, whether git could say).

    Three dots, as `ci_lanes.py` does: `base..HEAD` is a TREE diff, so once the branch is behind main it lists files that only
    main changed. It has its own call because its callers must know when git failed: a failure returns ([], False) so the caller can say so, instead of
    showing the same nothing as a clean PR."""
    result = run_command(["git", "diff", "--name-only", f"{base_ref}...HEAD"])
    if result.returncode != 0:
        return [], False
    return sorted({line.strip() for line in result.stdout.splitlines() if line.strip()}), True


# Raw output anywhere under stored_artifacts/ (TCK-20261009-PR-RENDER-RAW-PROBE-OUTPUT-ADVISORY, widened by
# TCK-20261102-PR-RENDER-RAW-OUTPUT-ADVISORY-SCANS-ONLY-PROBES). Measured on origin/main 2026-10-09: 414 probe files, 5.3 MB, mostly
# raw per-run .jsonl. Rule agreed with the rpg domain: commit the probe scripts and summary tables, no raw per-run output
# unless a ticket cites it. PR #828 (9716c6785) added 287 stored-artifact files, 4.65 MiB, all under evidence/ or at a ticket
# folder's top, which the probes/-only scan never saw. A file counts as raw output when its extension is not a script or a
# summary. 200 KB is where one batch of raw output starts to be worth a second look.
RAW_OUTPUT_WARN_BYTES = 200 * 1024
_NON_RAW_SUFFIXES = frozenset({".py", ".sh", ".md", ".txt"})
_RAW_OUTPUT_TOP = 5


def raw_output_warning(files: list, root: Path = Path(".")) -> Optional[str]:
    """One non-blocking warning when the PR's files under `agent-working/stored_artifacts/` include more than
    `RAW_OUTPUT_WARN_BYTES` of raw output (any subfolder, or a ticket folder's top). `files` should be the three-dot list
    (`discover_governing_files`): on a branch behind main a two-dot list also names files only main changed. Sizes come from
    the working tree; a file that is gone (a deletion) counts for nothing. Scripts and summaries are left out of the threshold
    but counted in the printed totals."""
    prefix = posix(STORED_ARTIFACTS) + "/"
    raw, all_count, all_bytes = [], 0, 0
    for rel in files:
        if not rel.startswith(prefix):
            continue
        try:
            size = (root / rel).stat().st_size
        except OSError:
            continue
        all_count += 1
        all_bytes += size
        if Path(rel).suffix.lower() not in _NON_RAW_SUFFIXES:
            raw.append((size, rel))
    total = sum(size for size, _ in raw)
    if total <= RAW_OUTPUT_WARN_BYTES:
        return None
    top = ", ".join(f"{rel} ({size // 1024} KB)" for size, rel in sorted(raw, key=lambda item: (-item[0], item[1]))[:_RAW_OUTPUT_TOP])
    return (f"raw output: {len(raw)} file(s), {total // 1024} KB under {prefix} (the whole folder, not only probes/; largest: {top}); "
            f"all stored_artifacts in this PR: {all_count} file(s), {all_bytes // 1024} KB; "
            "keep only files a ticket cites; summarize the rest in investigation.md")


def find_ticket_file(ticket_id: str, tickets_root: Path = _DEFAULT_TICKETS_ROOT) -> Optional[Path]:
    matches = sorted(tickets_root.rglob(f"{ticket_id}.md"))
    return matches[0] if matches else None


def _status_dirs(ticket_id: str, tickets_root: Path = _DEFAULT_TICKETS_ROOT) -> list:
    """The distinct status folders (first path part under `tickets_root`) holding a file for this ticket, sorted.
    More than one means the ticket is both open and closed in the tree (TCK-20261101-PR-RENDER-LEAVES-OUT-A-TICKET-IN-TWO-STATUS-FOLDERS)."""
    dirs = set()
    for path in tickets_root.rglob(f"{ticket_id}.md"):
        try:
            parts = path.relative_to(tickets_root).parts
        except ValueError:
            continue
        if len(parts) > 1:
            dirs.add(parts[0])
    return sorted(dirs)


_NOT_CLOSED_DIRS = ("todos", "inprogress")


def _not_closed_dir(path: Path, tickets_root: Path) -> Optional[str]:
    """The `agent-working/tickets/` subdirectory a ticket file sits in when that location says the work is not
    closed (`todos/` = filed, `inprogress/` = still open), else None. A path outside `tickets_root`
    or directly under it is unknown, not "open", so it stays listed."""
    try:
        parts = path.relative_to(tickets_root).parts
    except ValueError:
        return None
    return parts[0] if len(parts) > 1 and parts[0] in _NOT_CLOSED_DIRS else None


def load_ticket(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    fm = extract_frontmatter(text) or {}
    body = _strip_frontmatter(text)
    return {
        "ticket_id": fm.get("ticket_id") or path.stem,
        "layer": fm.get("layer"),
        "title": parse_body_section(body, "Title"),
        "tier": parse_body_section(body, "Tier"),
        "request_summary": parse_body_section(body, "Request Summary"),
        "test_summary": parse_body_section(body, "Test Summary"),
        "completion_summary": parse_body_section(body, "Completion Summary"),
        "lifecycle_section": parse_body_section(body, LIFECYCLE_SECTION),
        "problem": parse_body_section(body, "Problem"),
        "approach": parse_body_section(body, "Approach"),
        "revert_path": parse_body_section(body, "Revert Path"),
        "out_of_scope": parse_body_section(body, "Out of Scope"),
        "files_changed": parse_body_section(body, "Files Changed"),
        "path": path,
    }


def render_exclusion_comment(ticket_id: str, reason: str) -> str:
    """Formats one `pr-render:exclude` HTML comment line -- the single place the literal comment
    shape is written, so `_EXCLUSION_COMMENT_RE` above always matches what this emits.

    Raises `ValueError` if `reason` contains `"` or `-->`, neither of which can be safely embedded
    unescaped in `reason="..."` inside an HTML comment: a `"` truncates `_EXCLUSION_COMMENT_RE`'s
    `[^"]*` capture at the first occurrence, silently dropping the rest of the reason AND the
    exclusion itself on the next round-trip through `extract_recorded_exclusions()` -- with no
    warning anywhere, which recreates the exact "silent, unexplained drift" symptom this ticket
    exists to fix, one level down. A `-->` inside the reason closes the HTML comment early in
    GitHub's own renderer, spilling the remainder as visible text on the rendered PR page. Found
    by design-peer review before this ticket's PR was ever opened, verified directly against this
    module before accepting the finding -- validated here, at the single write path, rather than
    only in the CLI argument parser, so every caller (CLI, `check_against_live()`'s own internal
    re-render, direct test/API use) is protected, not just the interactive `--exclude-reason` flag.
    """
    if '"' in reason:
        raise ValueError(
            f"exclusion reason for {ticket_id!r} contains a double quote, which would silently "
            f"truncate the recorded reason (and drop the exclusion entirely) on the next "
            f"round-trip through extract_recorded_exclusions() -- rewrite the reason without a "
            f'literal " character: {reason!r}'
        )
    if "-->" in reason:
        raise ValueError(
            f"exclusion reason for {ticket_id!r} contains '-->', which would close the HTML "
            f"comment early in GitHub's own renderer and spill the remainder as visible text on "
            f"the rendered PR page -- rewrite the reason without a literal '-->': {reason!r}"
        )
    return f'<!-- pr-render:exclude {ticket_id} reason="{reason}" -->'


def extract_recorded_exclusions(body: str) -> Dict[str, str]:
    """Returns {ticket_id: reason} for every `pr-render:exclude` comment found in `body`. `{}`
    (never raises) if none are present -- the common case, every PR that has never needed one."""
    return dict(_EXCLUSION_COMMENT_RE.findall(body))


def discover_tickets(
    run_command=default_run_command,
    tickets_root: Path = _DEFAULT_TICKETS_ROOT,
    base_ref: str = "origin/main",
    exclusions: Optional[Dict[str, str]] = None,
):
    """Returns (tickets, warnings). `tickets` follows commit-subject discovery order (the primary
    signal), minus any ID present in `exclusions`; `warnings` names any mismatch against the
    changed-files signal, any commit-subject ID with no matching ticket file anywhere under
    `tickets_root`, and any excluded ID that was never in the discovered commit-subject set to
    begin with (an exclusion recorded for a ticket that isn't there does nothing, and that fact is
    reported rather than silently ignored).

    The mismatch warning below is computed from the full, unexcluded `commit_ids`/`changed_ids`
    sets -- recording an exclusion changes what gets *rendered*, never whether the underlying
    commit-subject/changed-file disagreement gets *reported* (TCK-20260927-PR-RENDER-NO-RECORDED-
    TICKET-EXCLUSION AC5).

    A ticket whose file sits under `todos/` or `inprogress/` is left out with a warning, with no flag
    needed: a PR that files a follow-up names it in a commit subject, but cannot have closed it.
    So is one with files in two status folders."""
    exclusions = exclusions or {}
    commit_ids = discover_commit_ticket_ids(run_command, base_ref)
    changed_ids = discover_changed_ticket_ids(run_command, base_ref)

    warnings = []
    commit_set, changed_set = set(commit_ids), set(changed_ids)
    if commit_set != changed_set:
        only_commits = sorted(commit_set - changed_set)
        only_changed = sorted(changed_set - commit_set)
        parts = []
        if only_commits:
            parts.append(f"in commit subjects but no changed ticket file: {only_commits}")
        if only_changed:
            parts.append(f"changed ticket file but no commit-subject mention: {only_changed}")
        warnings.append("commit-subject/changed-file ticket ID mismatch — " + "; ".join(parts))

    for excluded_id in sorted(exclusions):
        if excluded_id not in commit_set:
            warnings.append(
                f"{excluded_id}: excluded but not in the discovered commit-subject set — "
                f"exclusion had no effect"
            )

    tickets = []
    for ticket_id in commit_ids:
        if ticket_id in exclusions:
            continue
        path = find_ticket_file(ticket_id, tickets_root)
        if path is None:
            warnings.append(f"{ticket_id}: no ticket file found under {tickets_root}/")
            continue
        if ticket_id not in changed_set:
            # a follow-up commit to an already-closed ticket names it (the repo's own commit
            # convention) without touching its file; a PR that closes a ticket always changes it
            warnings.append(
                f"{ticket_id}: named in a commit subject but its ticket file is not changed by this "
                f"branch -- cited, not closed; left out of Closes:"
            )
            continue
        dirs = _status_dirs(ticket_id, tickets_root)
        if len(dirs) > 1:
            # done/ sorts first, so find_ticket_file would load the closed copy and hide the open one
            warnings.append(
                f"{ticket_id}: ticket file exists under {', '.join(d + '/' for d in dirs)} -- left out of Closes: "
                f"(one ticket in two status folders; keep one copy before this PR lands)"
            )
            continue
        open_dir = _not_closed_dir(path, tickets_root)
        if open_dir:
            # a PR that files a follow-up names it in a commit subject too; its location says it is not closed
            warnings.append(
                f"{ticket_id}: ticket file is under {open_dir}/, not done/ -- left out of Closes: "
                f"(filed or still open by this PR; move it to done/ if this PR really closes it)"
            )
            continue
        tickets.append(load_ticket(path))
    return tickets, warnings


def _load_layer_registry(path: Path = _DEFAULT_LAYER_REGISTRY) -> set:
    if not path.exists():
        return set()
    layers = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            layers.add(json.loads(line)["layer"])
        except (json.JSONDecodeError, KeyError):
            continue
    return layers


def choose_scope(tickets: list, layer_registry_path: Path = _DEFAULT_LAYER_REGISTRY):
    """Most-common layer among `tickets`; ties broken by first-discovered order. Returns
    (scope, tie_warning_or_None, unregistered_warning_or_None)."""
    if not tickets:
        return None, None, None

    counts = {}
    order = []
    for t in tickets:
        layer = t.get("layer")
        if layer not in counts:
            counts[layer] = 0
            order.append(layer)
        counts[layer] += 1

    max_count = max(counts.values())
    tied = [layer for layer in order if counts[layer] == max_count]
    scope = tied[0]
    tie_warning = None
    if len(tied) > 1:
        tie_warning = f"scope tie among layers {tied}; picked {scope!r} (first-discovered)"

    registry = _load_layer_registry(layer_registry_path)
    unregistered_warning = None
    if registry and scope not in registry:
        unregistered_warning = f"scope {scope!r} is not in {layer_registry_path} — reported, not defaulted"

    return scope, tie_warning, unregistered_warning


KNOWN_GAP_MARKER = "Known gap:"
REVERT_EVIDENCE_MARKER = "Revert evidence"
KNOWN_GAPS_NONE_STATED = (
    "- Known gaps: none stated (no FAIL or Known gap: line in any ticket's Test/Completion Summary)"
)


def extract_known_gaps(ticket: dict) -> list:
    """A line is a gap when it contains `FAIL`, or begins `Known gap:` after an optional list marker.
    A line matching both appears once. A line beginning `Revert evidence` is proof a test catches the bug, not a gap, and is skipped."""
    gaps = []
    for section in ("test_summary", "completion_summary"):
        for line in ticket.get(section, "").splitlines():
            stripped = line.strip().lstrip("-*").strip()
            if stripped.startswith(REVERT_EVIDENCE_MARKER):
                continue
            if "FAIL" in line or stripped.startswith(KNOWN_GAP_MARKER):
                gaps.append(stripped)
    return gaps


def render_title(tickets: list, scope: str, theme: Optional[str] = None) -> str:
    n = len(tickets)
    unit = "ticket" if n == 1 else "tickets"
    if theme is not None:
        text = theme
    elif n == 1:
        text = _collapse_whitespace(tickets[0]["title"])
    else:
        # stated default (investigation.md #6) — not real synthesis
        text = _collapse_whitespace(tickets[0]["title"])
    return f"{scope}: {text} ({n} {unit})"


def _first_paragraph(text: str) -> str:
    return text.split("\n\n", 1)[0].strip()


_WHITESPACE_RE = re.compile(r"\s+")


def _collapse_whitespace(text: str) -> str:
    """Collapses all whitespace (including embedded newlines from a ticket's own multi-line `##
    Title` prose) to single spaces, so a value that legitimately wraps across several lines in the
    ticket source still renders as exactly one line wherever one line is required (a table row, a
    bullet)."""
    return _WHITESPACE_RE.sub(" ", text).strip()


def _render_table_cell(text: str) -> str:
    """Collapses whitespace (see `_collapse_whitespace`) and escapes a literal `|`, which would
    otherwise be read as an extra column separator by a markdown table."""
    return _collapse_whitespace(text).replace("|", "\\|")


NO_SRC_NA = "N/A: no src change"
NO_TICKET_NA = "N/A: no ticket on this branch"
NO_SRC_SIMQ_NA = "n/a: no src/ change"
SIMQ_HEADING = "## SimQ coverage"
SIMQ_PLACEHOLDER = (
    "<!-- UNFILLED: name the event this PR records for its new logic; then what SimQ still cannot see, and for each piece whether "
    'it is worth measuring. Or write "no new logic" and why -->'
)
NOT_RECORDED = "(none recorded: ticket has no ## Durable state, lifecycle and clocks section)"


def touches_src(files: Optional[list]) -> Optional[bool]:
    """True/False for whether the PR diff touches `src/`; None when the diff could not be read."""
    if files is None:
        return None
    return any(f.startswith("src/") for f in files)


GOVERNING_LIMIT = (
    "This list is computed from the PR's own code (`tools/sessions/classify.py`, `tools/delivery/pr_render.py`), so a PR "
    "that edits those controls it. `.github/` changes are still checked on GitHub's files tab (plan section 28a)."
)


GOVERNING_UNREADABLE = "The diff against base could not be read, so the governing paths this PR touches are unknown."


def render_governing_section(files: Optional[list], diff_ok: bool = True) -> str:
    """The `## Governing paths touched` block for the PR's changed files, or "" when it touches none.

    TCK-20261031-GOVERNING-FILE-EDITS-VISIBLE-TO-OWNER. The one path definition is `tools/sessions/classify.py`. Report-only: it
    shows the owner what to look at, never gates. It is an optional section of `templates/pr_body.md`: absent when no
    governing path is touched (so `.github/pull_request_template.md` does not list it), compared by `--check` like any other
    generated section otherwise, so a live body that lacks it or lists different paths shows as a difference."""
    if not diff_ok:
        return "\n".join([GOVERNING_HEADING, "", GOVERNING_UNREADABLE, "", GOVERNING_LIMIT, ""])
    touched = sorted({f for f in (files or []) if is_governing_path(f)})
    if not touched:
        return ""
    return "\n".join([GOVERNING_HEADING, "", *(f"- `{path}`" for path in touched), "", GOVERNING_LIMIT, ""])


class TemplateError(ValueError):
    """The template file is malformed (unknown filler, missing Review notes or Closes:, bad cap)."""


class Section(NamedTuple):
    heading: str  # "## Summary", or "Closes:" for the closing line
    filler: str
    cap: Optional[int]
    optional: bool


class Filler(NamedTuple):
    fn: Callable
    per_ticket: bool = False  # True: fn(ticket, ctx) per ticket, capped, one block per ticket; False: fn(ctx) once
    list_style: bool = False  # several tickets: a `**id**:` header line, then the lines (vs `**id**: text` inline)
    source: str = ""  # the ticket section a cut points to
    keep_tail: str = ""  # a cut keeps the last line when it starts with this prefix
    heading: Optional[str] = None  # an optional section that writes its own heading (fn output includes it)
    extra: Optional[Callable] = None  # PR-level lines after the ticket blocks, outside the cap
    uncapped: Optional[Callable] = None  # fn(ticket, ctx, rendered_lines): per-ticket lines after the cap, outside it


NONE_RECORDED = "(none recorded)"
CODE_PLACEHOLDER = "(code: see the diff)"
WRAP_WIDTH = 160
_PLACEHOLDER_RE = re.compile(r"\{\{\s*(\w+)\s*(\?)?\s*(?:\|\s*lines\s*=\s*(\S+?)\s*)?\}\}")
_COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
_FENCE_LINE_RE = re.compile(r"^\s*(`{3,}|~{3,})")


def _strip_fences(text: str) -> str:
    """Each fenced block (an unterminated one runs to the end) becomes one `(code: see the diff)` line."""
    out, fence = [], None
    for line in text.splitlines():
        m = _FENCE_LINE_RE.match(line)
        if fence is None:
            if m:
                fence = m.group(1)[0]
                out.append(CODE_PLACEHOLDER)
            else:
                out.append(line)
        elif m and m.group(1)[0] == fence:
            fence = None
    return "\n".join(out)


def _normalise_lines(text: str) -> list:
    """The logical lines of `text`: fences, then line-start HTML comments (so a cut can never leave one open), stripped,
    whitespace collapsed inside each line, blank lines dropped. Lines are
    never re-wrapped in the output (a wrapped continuation could start with `- `, `1. `, `| ` or `> ` and corrupt the markdown);
    `_line_cost` only counts how many `WRAP_WIDTH` lines one would take."""
    lines = []
    for raw in strip_block_comments(_strip_fences(text)).splitlines():
        line = re.sub(r"[ \t]+", " ", raw.strip())
        if line:
            lines.append(line)
    return lines


def _line_cost(line: str) -> int:
    """How many lines `line` counts as against a cap: its length wrapped at WRAP_WIDTH."""
    return max(1, len(textwrap.wrap(line, WRAP_WIDTH, break_long_words=False, break_on_hyphens=False)))


def _fit(line: str, cost: int) -> str:
    """`line` itself when it fits `cost` lines, else cut at a word boundary to `cost` lines' width, ending in an ellipsis."""
    return line if _line_cost(line) <= cost else textwrap.shorten(line, cost * WRAP_WIDTH, placeholder="\u2026")


def cap_lines(text: str, cap: Optional[int], pointer: str, keep_tail: bool = False) -> list:
    """The logical lines of `text`, whole while their wrapped count fits `cap`; a cut ends with a full-text pointer line
    (never cut silently). The line the cap falls inside is shortened, not wrapped. With `keep_tail` the last line is
    reserved room and kept."""
    lines = _normalise_lines(text)
    costs = [_line_cost(line) for line in lines]
    if cap is None or sum(costs) <= cap:
        return lines
    tail = []
    budget = cap
    if keep_tail and len(lines) > 1 and cap > 1:
        tail_cost = min(costs[-1], cap - 1)
        tail, budget = [_fit(lines[-1], tail_cost)], cap - tail_cost
        lines, costs = lines[:-1], costs[:-1]
    kept = []
    for line, cost in zip(lines, costs):
        if cost <= budget:
            kept.append(line)
            budget -= cost
            continue
        if budget > 0:
            kept.append(_fit(line, budget))
        break
    return kept + tail + [f"\u2026 (full text: {pointer})"]


# --- fillers: one per template placeholder ----------------------------------------------------------------------------

def _ticket_path(ticket: dict) -> str:
    return posix(Path(ticket["path"]))


def _field(ticket: dict, key: str) -> str:
    """The ticket field, or "" when it holds nothing but line-start HTML comments."""
    value = ticket.get(key) or ""
    return value if strip_block_comments(value).strip() else ""


def _summary_filler(ticket: dict, ctx: dict) -> str:
    return _first_paragraph(strip_block_comments(ticket.get("completion_summary", "")).strip()) or _collapse_whitespace(ticket.get("title", "")) or NONE_RECORDED


_ROOT_CAUSE_HEADING_RE = re.compile(r"(?i)^(##+)\s.*root cause")  # level 2 or deeper: an H1 title is the whole file


def _investigation_root_cause(ticket: dict, ctx: dict) -> Optional[tuple]:
    """(text, "<path> ## <heading>") for the first section of the ticket's investigation.md whose heading names a root cause,
    taken up to the next heading of the same or a higher level; None when there is none."""
    artifacts_root = Path(ctx["tickets_root"]).parent
    for folder in ("stored_artifacts", "staging_artifacts"):
        path = artifacts_root / folder / ticket["ticket_id"] / "investigation.md"
        if not path.is_file():
            continue
        lines = path.read_text(encoding="utf-8").splitlines()
        for i, line in enumerate(lines):
            m = _ROOT_CAUSE_HEADING_RE.match(line)
            if not m:
                continue
            level, body = len(m.group(1)), []
            for nxt in lines[i + 1:]:
                h = re.match(r"^(#+)\s", nxt)
                if h and len(h.group(1)) <= level:
                    break
                body.append(nxt)
            text = "\n".join(body).strip()
            if text:
                return text, f"{posix(path)} {line.strip()}"
    return None


def _problem_filler(ticket: dict, ctx: dict):
    if _field(ticket, "problem"):
        return ticket["problem"]
    return _investigation_root_cause(ticket, ctx) or NONE_RECORDED


def _leaves_out(out_of_scope: str) -> str:
    items = []
    for line in out_of_scope.splitlines():
        m = re.match(r"^\s*(?:[-*]|\d+[.)])\s+(.*\S)", line)
        if m:
            items.append(re.split(r"(?<=[.!?])\s", _collapse_whitespace(m.group(1)), maxsplit=1)[0].rstrip("."))
        if len(items) == 3:
            break
    return textwrap.shorten("Leaves out: " + "; ".join(items), WRAP_WIDTH, placeholder="…") if items else ""


def _approach_filler(ticket: dict, ctx: dict) -> str:
    text = _field(ticket, "approach") or NONE_RECORDED
    tail = _leaves_out(ticket.get("out_of_scope", ""))
    return f"{text}\n{tail}" if tail else text


_PARITY_ID_RE = re.compile(r"\b[A-Z]{2,6}-\d{3}\b")


def _behaviour_change_filler(ticket: dict, ctx: dict) -> str:
    src_changed = ctx.get("src_changed")
    life = NO_SRC_NA if src_changed is False else (_collapse_whitespace(strip_block_comments(ticket.get("lifecycle_section", ""))) or NOT_RECORDED)
    lifecycle = textwrap.shorten(f"{LIFECYCLE_LINE} {ticket['ticket_id']}: {life}", WRAP_WIDTH, placeholder="\u2026")
    lines = [lifecycle, f"- src: {'unknown' if src_changed is None else 'yes' if src_changed else 'no'}"]
    files_changed = ticket.get("files_changed", "")
    ids = sorted(set(_PARITY_ID_RE.findall(files_changed)))
    refs = ([f"parity ledger ids {', '.join(ids)}"] if ids else []) + (
        ["divergence recorded in docs/guidelines/intentional_divergences.md"] if "intentional_divergences" in files_changed else [])
    if refs:  # one line, so lifecycle + src + this always fit the cap of 3
        lines.append(f"- Ledger: {'; '.join(refs)}")
    return "\n".join(lines)


_RECORD_PATH_RE = re.compile(r"[\w./-]+\.(?:out|log)\b")


def _summary_lines(ticket: dict) -> list:
    """The nonblank lines of the Test Summary, line-start HTML comments aside."""
    return [ln.strip() for ln in strip_block_comments(ticket.get("test_summary", "")).splitlines() if ln.strip()]


def _is_result_line(line: str) -> bool:
    return line.lstrip("-* ").startswith("Result:")


def _has_result_value(line: str) -> bool:
    """A `Result:` line that states something; a bare `Result:` (counts on the lines below) does not."""
    return _is_result_line(line) and bool(line.lstrip("-* ").removeprefix("Result:").strip())


def _verification_filler(ticket: dict, ctx: dict) -> str:
    summary = ticket.get("test_summary", "")
    nonblank = _summary_lines(ticket)
    result = next((ln for ln in nonblank if _is_result_line(ln)), nonblank[0] if nonblank else NONE_RECORDED)
    result = result.lstrip("-* ").strip()
    result = result if result.startswith("Result:") else f"Result: {result}"
    records = [_ticket_path(ticket)] + _dedup_preserve_order(_RECORD_PATH_RE.findall(summary))
    return "\n".join([f"- {result}", f"- Record: {', '.join(records)}"])


_FAILED_COUNT_RE = re.compile(r"\b[1-9]\d* failed")
_FAIL_OUTSIDE_ID_RE = re.compile(r"(?<![A-Z0-9-])FAIL")  # not the FAIL inside a ticket id such as TCK-...-TESTS-FAIL-ONLY


def _gap_line(body: str) -> str:
    """`- Known gap: <body>` in at most WRAP_WIDTH characters. A longer one keeps its start (at a word boundary unless that
    would drop more than half, so an unbroken word is cut by characters). The anchor is the first `FAIL` not inside an
    id, else the first `FAIL`. If the kept start loses it, a window centred on it is kept instead, or one starting at an
    earlier nonzero `N failed` count when that window still reaches the `FAIL`. An ellipsis marks each end that is
    really cut."""
    head = f"- {KNOWN_GAP_MARKER} "
    room = WRAP_WIDTH - len(head)
    if len(body) <= room:
        return head + body
    start = body[: room - 1]
    if body[room - 1] != " ":
        space = start.rfind(" ")
        if space >= len(start) // 2:
            start = start[:space]
    outside_id = _FAIL_OUTSIDE_ID_RE.search(body)
    fail = outside_id.start() if outside_id else body.find("FAIL")
    if fail < 0 or fail + len("FAIL") <= len(start):
        return head + start.rstrip() + "\u2026"

    def window(begin: int) -> str:
        lead = "\u2026" if begin else ""
        avail = room - len(lead)
        return lead + body[begin:] if begin + avail >= len(body) else lead + body[begin: begin + avail - 1] + "\u2026"

    def reaches(begin: int) -> bool:
        avail = room - (1 if begin else 0)
        end = len(body) if begin + avail >= len(body) else begin + avail - 1
        return begin <= fail and fail + len("FAIL") <= end

    width = room - 2
    centred = max(0, fail - width // 2)
    if centred + width >= len(body):
        centred = len(body) - (room - 1)
    for count in _FAILED_COUNT_RE.finditer(body):
        if count.start() < centred and reaches(count.start()):
            return head + window(count.start())
    return head + window(centred)


def _gap_key(line: str) -> str:
    """A Result or gap line without its list marker, `Result:` and `Known gap:` prefixes, for the equality test."""
    key = _collapse_whitespace(line).removeprefix("- ").strip()
    return key.removeprefix("Result:").strip().removeprefix(KNOWN_GAP_MARKER).strip()


def _is_unshown_failure(line: str) -> bool:
    """A nonzero `N failed` count on a line that is neither a known gap (it has its own line) nor revert evidence."""
    if not _FAILED_COUNT_RE.search(line) or line.lstrip("-*").strip().startswith(REVERT_EVIDENCE_MARKER):
        return False
    return not extract_known_gaps({"test_summary": line})


def _more_lines_pointer(ticket: dict, rendered: list) -> list:
    """The full-text pointer, unless the cap already added one, when the Test Summary has more than one line and either the
    `Result:` line shown (the first one) states nothing or there is none, or another line has a nonzero `N failed` count
    that no gap line carries."""
    lines = _summary_lines(ticket)
    if len(lines) < 2 or any(ln.startswith("\u2026 (full text:") for ln in rendered):
        return []
    shown = next(filter(_is_result_line, lines), None)
    if shown is not None and _has_result_value(shown):
        others = list(lines)
        others.remove(shown)
        if not any(map(_is_unshown_failure, others)):
            return []
    return [f"\u2026 (full text: {_ticket_path(ticket)} ## Test Summary)"]


def _verification_gaps(ticket: dict, ctx: dict, rendered: list) -> list:
    """One line per known gap, outside the cap, so none is dropped. A gap is skipped only when it equals the Result line as
    rendered, prefixes aside (a cut Result never does; "2 FAIL" is not hidden by "12 FAIL"). The same gap stated twice
    shows once."""
    shown = next((_gap_key(line) for line in rendered if line.startswith("- Result:")), None)
    hidden = [gap for gap in map(_collapse_whitespace, extract_known_gaps(ticket))
              if gap and not (_gap_key(gap) and _gap_key(gap) == shown)]  # an empty key hides nothing
    bodies = _dedup_preserve_order([gap.removeprefix(KNOWN_GAP_MARKER).strip() for gap in hidden])
    return _more_lines_pointer(ticket, rendered) + [_gap_line(body).rstrip() for body in bodies]


def _verification_extra(ctx: dict) -> list:
    lines = []
    if not any(extract_known_gaps(t) for t in ctx["tickets"]):
        lines.append(KNOWN_GAPS_NONE_STATED)
    if ctx["warnings"]:
        lines.append(f"- Discovery warnings: {'; '.join(ctx['warnings'])}")
    return lines


def _revert_path_filler(ticket: dict, ctx: dict) -> str:
    return _field(ticket, "revert_path") or NONE_RECORDED


FILED_UNREADABLE = "git could not give this branch's own diff, so this list may name tickets that only main filed."


def render_filed_tickets(paths: list, root: Path = Path(_REPO_ROOT_STR), diff_ok: bool = True) -> str:
    """One table row per filed ticket: id | title | why (first sentence of Request Summary) | status (folder). Empty when
    the branch files nothing, so the optional section drops. An unreadable file or a missing field is "(none recorded)".
    `diff_ok` False: the list came from the tree diff alone, and a line says what that can add."""
    rows = []
    for rel in paths:
        folder = "/".join(Path(rel).parts[len(Path(posix(TICKETS)).parts):-1])
        try:
            ticket = load_ticket(root / rel)
            body = (root / rel).read_text(encoding="utf-8")
        except OSError:
            ticket, body = {"ticket_id": Path(rel).stem, "title": "", "request_summary": ""}, ""
        why = _collapse_whitespace(ticket.get("request_summary") or "")
        why = _FIRST_SENTENCE_RE.split(why, maxsplit=1)[0] if why else ""
        status = _collapse_whitespace(parse_body_section(_strip_frontmatter(body), "Status") or "")
        cells = [ticket["ticket_id"], ticket.get("title") or "", why, f"{status} ({folder})" if status else f"({folder})"]
        rows.append("| " + " | ".join(_render_table_cell(c) or NONE_RECORDED for c in cells) + " |")
    if not rows:
        return ""
    note = "" if diff_ok else f"{FILED_UNREADABLE}\n\n"
    return note + "| ticket | title | why | status |\n|---|---|---|---|\n" + "\n".join(rows)


_FIRST_SENTENCE_RE = re.compile(r"(?<=[.!?])\s")


def _filed_tickets_filler(ctx: dict) -> str:
    return render_filed_tickets(ctx.get("filed") or [], ctx.get("root", Path(_REPO_ROOT_STR)), ctx.get("diff_ok", True))


def _tickets_table_filler(ctx: dict) -> str:
    rows = "\n".join(
        f"| {_render_table_cell(t['ticket_id'])} | {_render_table_cell(t['tier'])} | {_render_table_cell(t['title'])} |"
        for t in ctx["tickets"]
    )
    table = "| ticket | tier | title |\n|---|---|---|\n" + rows
    return _with_route(table, ctx.get("route_line"))


def _with_route(text: str, route_line: Optional[str]) -> str:
    return f"{text}\n\n{route_line}" if route_line else text


def delivery_route_line(run_command: Callable = default_run_command, base_ref: str = "origin/main",
                        root: Path = Path(_REPO_ROOT_STR)) -> str:
    """The report-only `Route:` line of this branch; a failure is stated on the line, never raised."""
    try:
        result = route_select.compute(root, base_ref, "HEAD", route_select.Options(run_command, with_details=False))
        return route_select.route_line(result)
    except Exception as exc:  # noqa: BLE001 - a report line must never stop a render
        return f"Route: unknown ({type(exc).__name__})"


def _governing_filler(ctx: dict) -> str:
    return render_governing_section(ctx.get("changed_files"), ctx.get("diff_ok", True))


def simq_coverage_text(src_changed: Optional[bool]) -> str:
    """`## SimQ coverage` (owner decisions #1093 7608097334, 8110827018, 8111058491): n/a without src/, else the placeholder the author must replace
    (also when the diff could not be read). Judging what is written is the reviewer's job."""
    return NO_SRC_SIMQ_NA if src_changed is False else SIMQ_PLACEHOLDER


def _simq_coverage_filler(ctx: dict) -> str:
    return simq_coverage_text(ctx.get("src_changed"))


def _closes_filler(ctx: dict) -> str:
    return ", ".join(t["ticket_id"] for t in ctx["tickets"])


def _hand_filled_filler(ctx: dict) -> str:
    return _REVIEW_NOTES_PLACEHOLDER


GOVERNING_HEADING = "## Governing paths touched"
FILLERS: Dict[str, Filler] = {
    "summary": Filler(_summary_filler, per_ticket=True, source="Completion Summary"),
    "problem": Filler(_problem_filler, per_ticket=True, source="Problem"),
    "approach": Filler(_approach_filler, per_ticket=True, source="Approach", keep_tail="Leaves out:"),
    "behaviour_change": Filler(_behaviour_change_filler, per_ticket=True, list_style=True, source=LIFECYCLE_SECTION),
    "verification": Filler(_verification_filler, per_ticket=True, list_style=True, source="Test Summary", keep_tail="- Record:",
                           extra=_verification_extra, uncapped=_verification_gaps),
    "revert_path": Filler(_revert_path_filler, per_ticket=True, source="Revert Path"),
    "tickets_table": Filler(_tickets_table_filler),
    "filed_tickets": Filler(_filed_tickets_filler),
    "simq_coverage": Filler(_simq_coverage_filler),
    "governing_paths": Filler(_governing_filler, heading=GOVERNING_HEADING),
    "closes": Filler(_closes_filler),
    "hand_filled": Filler(_hand_filled_filler),
}
REVIEW_HEADING = "## Review notes"
CLOSES_HEADING = "Closes:"


def parse_template(text: str) -> List[Section]:
    """Sections of a template, in file order. Raises `TemplateError` for an unknown filler, a cap that is not a positive
    integer, a heading with no filler, a missing `## Review notes` or a missing `Closes:` line."""
    sections: List[Section] = []
    heading: Optional[str] = None
    for raw in _COMMENT_RE.sub("", text).splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("## "):
            if heading is not None:
                raise TemplateError(f"heading {heading!r} has no {{{{filler}}}} line")
            heading = line
            continue
        closes = line.startswith(CLOSES_HEADING)
        match = _PLACEHOLDER_RE.fullmatch(line[len(CLOSES_HEADING):].strip() if closes else line)
        if match is None:
            raise TemplateError(f"unreadable template line: {line!r}")
        name, optional, cap_text = match.group(1), bool(match.group(2)), match.group(3)
        if name not in FILLERS:
            raise TemplateError(f"unknown filler {name!r} (known: {', '.join(sorted(FILLERS))})")
        cap = None
        if cap_text is not None:
            if not cap_text.isdigit() or int(cap_text) < 1:
                raise TemplateError(f"cap for {name!r} must be a positive integer, got {cap_text!r}")
            cap = int(cap_text)
        if closes:
            sections.append(Section(CLOSES_HEADING, name, cap, optional))
        elif heading is None and FILLERS[name].heading:
            sections.append(Section(FILLERS[name].heading, name, cap, True))
        elif heading is None:
            raise TemplateError(f"filler {name!r} needs a ## heading above it")
        else:
            sections.append(Section(heading, name, cap, optional))
            heading = None
    if heading is not None:
        raise TemplateError(f"heading {heading!r} has no {{{{filler}}}} line")
    if not any(s.heading == REVIEW_HEADING for s in sections):
        raise TemplateError(f"template has no {REVIEW_HEADING}")
    if not any(s.heading == CLOSES_HEADING for s in sections):
        raise TemplateError(f"template has no {CLOSES_HEADING} line")
    return sections


def load_template(path: Path = _DEFAULT_TEMPLATE_PATH) -> List[Section]:
    return parse_template(Path(path).read_text(encoding="utf-8"))


def _ticket_block(filler: Filler, section: Section, ticket: dict, ctx: dict, multi: bool) -> list:
    produced = filler.fn(ticket, ctx)
    text, target = produced if isinstance(produced, tuple) else (produced, f"{_ticket_path(ticket)} ## {filler.source}")
    keep = bool(filler.keep_tail) and (_normalise_lines(text) or [""])[-1].startswith(filler.keep_tail)
    lines = cap_lines(text, section.cap, target, keep)
    if filler.uncapped:
        lines = lines + filler.uncapped(ticket, ctx, lines)
    if not multi:
        return lines
    tag = f"**{ticket['ticket_id']}**:"
    return [tag] + lines if filler.list_style else [f"{tag} {lines[0]}"] + lines[1:] if lines else [tag]


def _render_filler(section: Section, ctx: dict) -> str:
    filler = FILLERS[section.filler]
    if not filler.per_ticket:
        return filler.fn(ctx)
    multi = len(ctx["tickets"]) > 1
    lines: list = []
    for ticket in ctx["tickets"]:
        lines.extend(_ticket_block(filler, section, ticket, ctx, multi))
    if filler.extra:
        lines.extend(filler.extra(ctx))
    return "\n".join(lines)


def render_template(sections: List[Section], resolve: Callable, exclusions: Optional[Dict[str, str]] = None) -> str:
    """Walks the template: `resolve(section)` gives each section's text; the `Closes:` line goes last, then any
    recorded exclusions. An optional section that renders empty is dropped; one with its own heading writes it itself."""
    parts: list = []
    closes = ""
    for section in sections:
        text = resolve(section)
        if section.heading == CLOSES_HEADING:
            closes = text
            continue
        if section.optional and not text:
            continue
        if FILLERS[section.filler].heading:
            parts.append(text)
        else:
            parts += [section.heading, text, ""]
    parts.append(f"Closes: {closes}")
    for ticket_id in sorted(exclusions or {}):
        parts.append(render_exclusion_comment(ticket_id, exclusions[ticket_id]))
    return "\n".join(parts).strip() + "\n"


def render_body(tickets: list, sections: List[Section], warnings: list, exclusions: Optional[Dict[str, str]] = None,
                changed_files: Optional[list] = None, diff_ok: bool = True, tickets_root: Path = _DEFAULT_TICKETS_ROOT,
                route_line: Optional[str] = None, filed: Optional[list] = None) -> str:
    ctx = {
        "filed": filed or [], "root": Path(tickets_root).parent.parent, "tickets": tickets, "warnings": warnings, "changed_files": changed_files, "diff_ok": diff_ok,
        "src_changed": touches_src(changed_files) if diff_ok else None, "tickets_root": tickets_root,
        "route_line": route_line,
    }
    return render_template(sections, lambda s: _render_filler(s, ctx), exclusions)


TICKETLESS_TITLE_SUFFIX = " (no tickets)"

TICKETLESS_WARNING = (
    "this PR closes no ticket. Rule: every PR closes at least one completed ticket; filings, evidence records "
    "and seat-ticket notes ride in the next implementation PR on that track. The only exceptions are Dependabot "
    "PRs and the handover-transit export; week-close and retro batches need a ticket of their own or ride in the "
    "next agent-working implementation PR. See docs/guides/delivery_process.md, \"PR Lifecycle\". Report-only."
)


def render(
    theme: Optional[str] = None,
    base_ref: str = "origin/main",
    tickets_root: Path = _DEFAULT_TICKETS_ROOT,
    template_path: Path = _DEFAULT_TEMPLATE_PATH,
    layer_registry_path: Path = _DEFAULT_LAYER_REGISTRY,
    run_command=default_run_command,
    exclusions: Optional[Dict[str, str]] = None,
    scope: Optional[str] = None,
    why: Optional[str] = None,
) -> dict:
    tickets, warnings = discover_tickets(run_command, tickets_root, base_ref, exclusions=exclusions)
    governing_files, diff_ok = discover_governing_files(run_command, base_ref)
    raw_warning = raw_output_warning(governing_files)
    if raw_warning:
        warnings.append(raw_warning)
    if not tickets:
        warnings = warnings + ["no tickets discovered"]
        if not (theme and scope and why):
            warnings.append(
                "a branch that closes no ticket can still be rendered: pass --theme, --scope (a "
                "registered layer) and --why"
            )
            return {"title": None, "body": None, "warnings": warnings}
        registry = _load_layer_registry(layer_registry_path)
        if registry and scope not in registry:
            warnings.append(f"scope {scope!r} is not in {layer_registry_path} — reported, not defaulted")
        sections = load_template(template_path)
        files = discover_changed_files(run_command, base_ref)
        return {
            "title": f"{scope}: {_collapse_whitespace(theme)}{TICKETLESS_TITLE_SUFFIX}",
            "body": render_ticketless_body(
                _collapse_whitespace(theme), why.strip(), files, sections, warnings, exclusions=exclusions,
                governing_files=governing_files, diff_ok=diff_ok,
                route_line=delivery_route_line(run_command, base_ref),
                filed=discover_filed_ticket_paths(run_command, base_ref),
            ),
            "warnings": warnings,
            "hints": [],
        }

    scope, tie_warning, unregistered_warning = choose_scope(tickets, layer_registry_path)
    for w in (tie_warning, unregistered_warning):
        if w:
            warnings.append(w)

    sections = load_template(template_path)
    title = render_title(tickets, scope, theme)
    body = render_body(tickets, sections, warnings, exclusions=exclusions,
                       changed_files=governing_files, diff_ok=diff_ok, tickets_root=tickets_root,
                       route_line=delivery_route_line(run_command, base_ref),
                       filed=discover_filed_ticket_paths(run_command, base_ref))
    hints = []
    if theme is None and len(tickets) > 1:
        hints.append(
            f"{len(tickets)} tickets rendered without --theme, so the title names the most "
            "recently closed ticket; pass --theme \"<one-line batch headline>\" (also to --check)."
        )
    return {"title": title, "body": body, "warnings": warnings, "hints": hints}


def render_ticketless_body(
    theme: str, why: str, files: list, sections: List[Section], warnings: list, exclusions: Optional[Dict[str, str]] = None,
    governing_files: Optional[list] = None, diff_ok: bool = True, route_line: Optional[str] = None,
    filed: Optional[list] = None,
) -> str:
    """Body for a branch that closes no ticket (docs-only or record-only), rendered through the same template. Nothing here
    is invented: the theme is the Summary, the why is the Problem, every ticket-sourced section says there is no ticket, and
    `Closes:` is explicitly empty. Recorded exclusions are written exactly as `render_body` writes them, so `--check` can
    read them back (a body that drops them is permanently unmatchable)."""
    ctx = {"changed_files": files if governing_files is None else governing_files, "diff_ok": diff_ok}
    texts = {
        "summary": theme,
        "problem": why,
        "behaviour_change": f"{LIFECYCLE_LINE} {NO_TICKET_NA}",
        "simq_coverage": simq_coverage_text(touches_src(ctx["changed_files"]) if diff_ok else None),
        "verification": NO_TICKET_NA + (f"\n- Discovery warnings: {'; '.join(warnings)}" if warnings else ""),
        "tickets_table": _with_route("(none: this PR closes no ticket)", route_line),
        "closes": "(none)",
        "hand_filled": _REVIEW_NOTES_PLACEHOLDER,
    }

    def resolve(section: Section) -> str:
        if section.filler == "governing_paths":
            return _governing_filler(ctx)
        if section.filler == "filed_tickets":
            return render_filed_tickets(filed or [], diff_ok=diff_ok)
        return texts.get(section.filler, NO_TICKET_NA)

    return render_template(sections, resolve, exclusions)


_CLOSES_RE = re.compile(r"^Closes:\s*(.*)$", re.MULTILINE)
_ANY_H2_RE = re.compile(r"^##\s.+$", re.MULTILINE)


def _extract_closes_line(body: str) -> Optional[str]:
    match = _CLOSES_RE.search(body)
    return match.group(1).strip() if match else None


def parse_generated_sections(body: str, sections_: List[Section]) -> dict:
    """Splits `body` back into {heading: content_or_None} for every `##`-prefixed heading in
    the template (the hand-filled section too -- callers decide which to compare). The structural inverse of `render_body()`'s own construction (heading line,
    then content, then a blank line before the next heading or the trailing `Closes:` line), so
    parsing is exact for anything this renderer itself produced. A heading absent from `body` maps
    to `None` rather than raising, so a hand-edited live body with a missing/reordered section
    degrades to a reportable difference instead of a crash."""
    known_headings = [s.heading for s in sections_ if s.heading.startswith("##")]
    sections = {h: None for h in known_headings}
    current = None
    buffer: list = []

    def flush():
        if current is not None:
            sections[current] = "\n".join(buffer).strip()

    for line in body.splitlines():
        stripped = line.strip()
        if stripped in sections:
            flush()
            current = stripped
            buffer = []
            continue
        if stripped.startswith("Closes:"):
            flush()
            current = None
            buffer = []
            continue
        if current is not None:
            buffer.append(line)
    flush()
    return sections


def find_unexpected_sections(body: str, sections: List[Section]) -> list:
    """Every `## ...` heading line in `body` that is not one of the template's headings --
    reported for visibility, never counted as a difference (a human adding a section to a live PR
    body is normal, not drift; see investigation.md's Open Question 2)."""
    known_headings = {s.heading for s in sections if s.heading.startswith("##")}
    return [
        line.strip() for line in _ANY_H2_RE.findall(body)
        if line.strip() not in known_headings
    ]


def compare_generated_body(live_body: str, rendered_body: str, sections: List[Section]) -> dict:
    """Section-aware comparison replacing whole-body string equality (TCK-20260927-PR-RENDER-
    CHECK-ALWAYS-DIFFERS): `## Review notes` (the template's hand-filled section) is never
    compared, since it is permanently, deliberately hand-authored and would otherwise make every
    real PR report a difference regardless of whether the *generated* content had drifted."""
    live_sections = parse_generated_sections(live_body, sections)
    rendered_sections = parse_generated_sections(rendered_body, sections)

    # `## SimQ coverage` is hand-written when the render leaves the placeholder (a src/ diff), so it is compared only when
    # the render itself wrote the text (n/a).
    generated_headings = [
        s.heading for s in sections
        if s.filler != "hand_filled" and s.heading.startswith("##")
        and not (s.filler == "simq_coverage" and SIMQ_PLACEHOLDER in (rendered_sections.get(s.heading) or ""))
    ]
    differing = [
        heading for heading in generated_headings
        if _collapse_whitespace(live_sections.get(heading) or "")
        != _collapse_whitespace(rendered_sections.get(heading) or "")
    ]

    live_closes = _extract_closes_line(live_body)
    rendered_closes = _extract_closes_line(rendered_body)
    if _collapse_whitespace(live_closes or "") != _collapse_whitespace(rendered_closes or ""):
        differing.append("Closes:")

    review_heading = next((s.heading for s in sections if s.filler == "hand_filled"), None)
    live_review = live_sections.get(review_heading) if review_heading else None
    review_notes_hand_filled = bool(live_review) and live_review.strip() != _REVIEW_NOTES_PLACEHOLDER

    return {
        "differing_sections": differing,
        "review_notes_hand_filled": review_notes_hand_filled,
        "unexpected_sections": find_unexpected_sections(live_body, sections),
    }


def check_against_live(pr: Optional[str] = None, run_command=default_run_command, **render_kwargs) -> dict:
    pr_args = ["pr", "view", "--json", "title,body"]
    if pr:
        pr_args.insert(2, str(pr))
    result = run_command(["gh"] + pr_args)
    if result.returncode != 0:
        return {"matches": None, "error": f"could not fetch live PR: {result.stderr.strip()[:300]}"}
    try:
        live = json.loads(result.stdout)
    except (ValueError, TypeError):
        return {"matches": None, "error": "gh pr view returned unparseable output"}

    # AC2/AC3 (TCK-20260927-PR-RENDER-NO-RECORDED-TICKET-EXCLUSION): the exclusion set is read
    # from the live body itself, not from any caller-supplied argument -- so a --check run with
    # no operator-supplied flags reproduces whatever was already recorded, and the comparison
    # target is built with the SAME exclusions the live body claims to reflect. `setdefault` means
    # an explicit caller-supplied `exclusions` kwarg is used as-is instead (a caller checking a
    # hypothetical body before any comment exists yet); the common case passes none and gets
    # whatever the live body itself records.
    recorded_exclusions = extract_recorded_exclusions(live.get("body") or "")
    render_kwargs.setdefault("exclusions", recorded_exclusions or None)

    rendered = render(run_command=run_command, **render_kwargs)
    title_diff = None if live.get("title") == rendered["title"] else (live.get("title"), rendered["title"])

    sections = load_template(render_kwargs.get("template_path", _DEFAULT_TEMPLATE_PATH))
    comparison = compare_generated_body(live.get("body") or "", rendered["body"] or "", sections)

    attribution_found = find_attribution(live.get("body"))
    matches = title_diff is None and not comparison["differing_sections"] and not attribution_found
    return {
        "matches": matches,
        "attribution_found": attribution_found,
        "title_diff": title_diff,
        "differing_sections": comparison["differing_sections"],
        "review_notes_hand_filled": comparison["review_notes_hand_filled"],
        "unexpected_sections": comparison["unexpected_sections"],
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Render a PR title/body from the ticket files on the current branch. "
        "Read-only: writes nothing, never calls gh pr create/edit."
    )
    parser.add_argument("--pr", default=None, help="PR number, used only by --check")
    parser.add_argument("--theme", default=None)
    parser.add_argument("--scope", default=None, help="Layer for a branch that closes no ticket (with --theme and --why).")
    parser.add_argument("--why", default=None, help="Why text for a branch that closes no ticket.")
    parser.add_argument("--base-ref", default="origin/main")
    parser.add_argument("--template", default=None, help="PR body template file (default tools/delivery/templates/pr_body.md).")
    parser.add_argument("--spec", default=None, help=argparse.SUPPRESS)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--json", action="store_true")
    parser.add_argument(
        "--exclude-ticket", action="append", default=[], metavar="TICKET_ID",
        help="Exclude a commit-subject-discovered ticket ID from the rendered body (repeatable). "
             "Ignored by --check, which reads exclusions back from the live PR body instead. "
             "Requires --exclude-reason for each one, in the same order.",
    )
    parser.add_argument(
        "--exclude-reason", action="append", default=[], metavar="TEXT",
        help="Reason text for the corresponding --exclude-ticket, same order, one per exclusion.",
    )
    args = parser.parse_args(argv)
    if args.spec is not None:
        parser.error("--spec is gone: the section list is a template file now; pass --template tools/delivery/templates/pr_body.md")
    template_kwargs = {"template_path": Path(args.template)} if args.template else {}

    if len(args.exclude_ticket) != len(args.exclude_reason):
        print(
            "INTERNAL ERROR: --exclude-ticket and --exclude-reason must be given the same "
            f"number of times ({len(args.exclude_ticket)} vs {len(args.exclude_reason)})",
            file=sys.stderr,
        )
        return 1
    exclusions = dict(zip(args.exclude_ticket, args.exclude_reason)) or None

    try:
        if args.check:
            result = check_against_live(pr=args.pr, theme=args.theme, base_ref=args.base_ref, scope=args.scope, why=args.why, **template_kwargs)
        else:
            result = render(theme=args.theme, base_ref=args.base_ref, exclusions=exclusions, scope=args.scope, why=args.why, **template_kwargs)
    except Exception as exc:  # noqa: BLE001 - the one deliberate non-zero-exit path
        print(f"INTERNAL ERROR: {exc}", file=sys.stderr)
        return 1

    if not args.check and (result.get("title") or "").endswith(TICKETLESS_TITLE_SUFFIX):
        print(f"WARNING: {TICKETLESS_WARNING}", file=sys.stderr)

    if args.json:
        print("MARKER:" + json.dumps(result))
    elif args.check:
        print(f"matches: {result['matches']}")
        if result.get("title_diff"):
            print(f"title differs: live={result['title_diff'][0]!r} rendered={result['title_diff'][1]!r}")
        for line in result.get("attribution_found") or []:
            print(f"attribution trailer found: {line} \u2014 remove it and PATCH again")
        if "differing_sections" in result:
            if result["differing_sections"]:
                print(f"generated sections differ: {result['differing_sections']}")
            else:
                print("generated sections match")
            if result.get("review_notes_hand_filled"):
                print("(## Review notes is hand-filled, as expected -- not compared)")
            if result.get("unexpected_sections"):
                print(f"unexpected sections in live body (not a failure): {result['unexpected_sections']}")
        if result.get("error"):
            print(f"error: {result['error']}")
    else:
        print(f"TITLE: {result['title']}\n")
        print(result["body"] or "")
        for w in result["warnings"]:
            print(f"WARNING: {w}", file=sys.stderr)
        for h in result.get("hints", []):
            print(f"HINT: {h}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
