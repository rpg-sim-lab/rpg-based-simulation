#!/usr/bin/env python3
"""tools/agent-monitoring/startup_inventory.py: what each seat role starts a session with (report only).

Reads this host's Claude Code transcripts (streaming, one line at a time; nothing is copied or kept but
numbers) and prints, per role instance:

  * the first turn's tokens: fresh input, cache write, cache read (real figures from the API usage);
  * the bytes of each startup source, marked `project` (the repo controls it), `user` (the user's own
    ~/.claude config) or `platform` (Claude Code itself). Byte figures are ESTIMATED, not tokens;
  * SessionStart hook injections (`hook_additional_context`) counted by hook name per day.

Sources: CLAUDE.md (project, from the `instructions` attachment), SessionStart hook text split into role card
and handover note (not for a text Claude Code cut to a `<persisted-output>` preview; those are counted), rules_in_force (the first tool result that read each of the two rules pages, bounded to the opening rows), skills list,
agent list, and the platform pieces (environment, model, tool list, MCP instructions, auto-mode text).

The transcript reader and the role-name map are token_report.py's (TCK-20261219-SEAT-COMMS-TOKEN-REPORT-CUT-METRICS);
there is no second attribution path. Usage: `python3 tools/agent-monitoring/startup_inventory.py [--days 7]`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import statistics
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from real_token_usage import DEFAULT_TRANSCRIPT_ROOT, iter_transcript_files  # noqa: E402
from token_report import parse_time, roster_seat_names  # noqa: E402

PROJECT, USER, PLATFORM = "project", "user", "platform"
SOURCES: Tuple[Tuple[str, str], ...] = (
    ("claude_md", PROJECT),
    ("user_claude_md_and_memory", USER),
    ("session_start_hook_total", PROJECT),
    ("role_card", PROJECT),
    ("handover_note", PROJECT),
    ("rules_in_force", PROJECT),
    ("skills_list", PROJECT),
    ("agent_list", PROJECT),
    ("platform_other", PLATFORM),
)
PLATFORM_ATTACHMENTS = frozenset({
    "environment", "model", "deferred_tools_delta", "mcp_instructions_delta", "auto_mode_rules", "auto_mode",
    "session_context", "remote_session_change",
})
RULES_MARKER = "rules_in_force"
RULES_WINDOW_ROWS = 120
_ROLE_RE = re.compile(r"You are `([a-z0-9-]+)`")
# Both wordings of the note heading; the over-the-cap line may sit one newline above it and is not note text.
_NOTE_HEAD = r"Your handover note(?: \(|: )|\(no handover note"
_HANDOVER_RE = re.compile(rf"\n\n(?:session-roles: your handover note is [^\n]*\n)?(?={_NOTE_HEAD})")
_AFTER_HANDOVER_RE = re.compile(r"\n\n(?=seat-notes: reread|for:\S+ issues|Open `for:)")
_CARD_END_RE = re.compile(rf"\n\n(?=session-roles:|{_NOTE_HEAD})")
_CUT_PREFIX = "<persisted-output>"
_UNRESOLVED = "unresolved"


@dataclass
class Startup:
    """One session's first startup: who, when, first-turn tokens and bytes per source."""

    session: str
    role: str = _UNRESOLVED
    started: Optional[float] = None
    first_turn: Optional[Tuple[int, int, int]] = None
    sizes: Dict[str, int] = field(default_factory=dict)
    cut: bool = False
    rules_pages: set = field(default_factory=set)  # the owner rules pages already counted


@dataclass
class Inventory:
    """Everything read: startups plus hook injection counts (hook name, day) -> (count, bytes)."""

    startups: List[Startup] = field(default_factory=list)
    hooks: Dict[Tuple[str, str], List[int]] = field(default_factory=lambda: defaultdict(lambda: [0, 0]))
    files: int = 0


def _size(value: Any) -> int:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return len(text.encode("utf-8"))


def _add(sizes: Dict[str, int], key: str, amount: int) -> None:
    sizes[key] = sizes.get(key, 0) + amount


def _hook_text(attachment: Dict[str, Any]) -> str:
    content = attachment.get("content")
    if isinstance(content, list):
        return "\n\n".join(str(part) for part in content)
    return content if isinstance(content, str) else ""


def split_session_start(text: str) -> Dict[str, int]:
    """Estimated bytes of the card and the handover note inside one SessionStart additionalContext."""
    card = _CARD_END_RE.split(text, maxsplit=1)[0]
    parts = _HANDOVER_RE.split(text, maxsplit=1)
    handover = _AFTER_HANDOVER_RE.split(parts[1], maxsplit=1)[0] if len(parts) > 1 else ""
    return {"role_card": len(card.encode("utf-8")), "handover_note": len(handover.encode("utf-8"))}


def _note_session_start(attachment: Dict[str, Any], startup: Startup) -> None:
    text = _hook_text(attachment)
    _add(startup.sizes, "session_start_hook_total", len(text.encode("utf-8")))
    match = _ROLE_RE.search(text)
    if match and startup.role == _UNRESOLVED:
        startup.role = match.group(1)
    if text.startswith(_CUT_PREFIX):
        # Claude Code kept only a 2 KB preview: neither part can be measured.
        startup.cut = True
        return
    for key, amount in split_session_start(text).items():
        _add(startup.sizes, key, amount)


def _note_instructions(attachment: Dict[str, Any], startup: Startup) -> None:
    for entry in attachment.get("files") or []:
        if not isinstance(entry, dict):
            continue
        key = "claude_md" if entry.get("type") == "Project" else "user_claude_md_and_memory"
        _add(startup.sizes, key, _size(entry.get("content") or ""))


def _note_attachment(attachment: Dict[str, Any], startup: Startup) -> None:
    kind = attachment.get("type")
    if kind == "hook_additional_context" and str(attachment.get("hookName", "")).startswith("SessionStart"):
        _note_session_start(attachment, startup)
    elif kind == "instructions":
        _note_instructions(attachment, startup)
    elif kind == "skill_listing":
        _add(startup.sizes, "skills_list", _size(attachment.get("content") or ""))
    elif kind == "agent_listing_delta":
        _add(startup.sizes, "agent_list", _size(attachment.get("addedLines") or []))
    elif kind in PLATFORM_ATTACHMENTS:
        _add(startup.sizes, "platform_other", _size(attachment))


def _usage_triple(row: Dict[str, Any]) -> Optional[Tuple[int, int, int]]:
    message = row.get("message")
    usage = message.get("usage") if isinstance(message, dict) else None
    if not isinstance(usage, dict):
        return None
    return (
        int(usage.get("input_tokens") or 0),
        int(usage.get("cache_creation_input_tokens") or 0),
        int(usage.get("cache_read_input_tokens") or 0),
    )


def _result_size(block: Dict[str, Any]) -> int:
    return _size(block.get("content") or "")


def _rules_pages(tool_input: str) -> frozenset:
    """Which owner rules pages a tool call names: `rules_in_force.md`, `rules_in_force_game.md`, or both."""
    return frozenset(re.findall(RULES_MARKER + r"(?:_game)?\b", tool_input))


def _note_rules_read(row: Dict[str, Any], pending: Dict[str, frozenset], startup: Startup) -> None:
    """The first tool result that answers a tool call naming a rules page counts as that source, once per page."""
    message = row.get("message")
    content = message.get("content") if isinstance(message, dict) else None
    if not isinstance(content, list):
        return
    for block in content:
        if not isinstance(block, dict):
            continue
        if block.get("type") == "tool_use":
            pages = _rules_pages(json.dumps(block.get("input") or {}))
            if pages:
                pending[str(block.get("id"))] = pages
        elif block.get("type") == "tool_result":
            pages = pending.pop(str(block.get("tool_use_id")), frozenset())
            if pages - startup.rules_pages:
                startup.rules_pages |= pages
                startup.sizes["rules_in_force"] = startup.sizes.get("rules_in_force", 0) + _result_size(block)


def _count_hook(row: Dict[str, Any], hooks: Dict[Tuple[str, str], List[int]], since: float, until: float) -> None:
    attachment = row.get("attachment")
    stamp = parse_time(row.get("timestamp"))
    if not isinstance(attachment, dict) or stamp is None or not since <= stamp <= until:
        return
    if attachment.get("type") != "hook_additional_context":
        return
    day = dt.datetime.fromtimestamp(stamp, dt.timezone.utc).strftime("%Y-%m-%d")
    cell = hooks[(str(attachment.get("hookName") or "?"), day)]
    cell[0] += 1
    cell[1] += len(_hook_text(attachment).encode("utf-8"))


def _rows(path: Path, prefilter: Optional[str]) -> Iterator[Dict[str, Any]]:
    """Rows of one transcript, one line at a time; with `prefilter` only lines containing it are parsed."""
    try:
        handle = path.open(encoding="utf-8", errors="replace")
    except OSError:
        return
    with handle:
        for line in handle:
            if prefilter is not None and prefilter not in line:
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict):
                yield row


def _advance(row: Dict[str, Any], state: str, pending: Dict[str, frozenset], startup: Startup) -> str:
    """Folds one row into the startup record; returns the state: `startup`, `rules` (opening rows) or `done`."""
    attachment = row.get("attachment")
    if state == "startup" and isinstance(attachment, dict):
        _note_attachment(attachment, startup)
    elif state == "startup" and row.get("type") == "assistant":
        startup.first_turn = _usage_triple(row)
        state = "rules"
    if state == "rules":
        _note_rules_read(row, pending, startup)
    return state


def scan_session(path: Path, window: Tuple[float, float], seat_names: Dict[str, str], inventory: Inventory) -> None:
    """Reads one main-session transcript: its first startup, and every hook injection in the window."""
    startup = Startup(session=path.stem)
    seat_name = ""
    pending: Dict[str, frozenset] = {}
    state = "startup"
    rows_after_first_turn = 0
    for row in _rows(path, None):
        stamp = parse_time(row.get("timestamp"))
        if startup.started is None and stamp is not None:
            startup.started = stamp
        if row.get("type") in ("agent-name", "custom-title"):
            seat_name = str(row.get("agentName") or row.get("customTitle") or seat_name)
        state = _advance(row, state, pending, startup)
        if state == "rules":
            rows_after_first_turn += 1
            if rows_after_first_turn >= RULES_WINDOW_ROWS:
                state = "done"
        _count_hook(row, inventory.hooks, *window)
    if startup.role == _UNRESOLVED:
        startup.role = seat_names.get(seat_name, _UNRESOLVED)
    inventory.startups.append(startup)


def scan(root: Path, window: Tuple[float, float], seat_names: Dict[str, str]) -> Inventory:
    """Every main-session transcript under `root`; startups are kept only for sessions begun in the window."""
    inventory = Inventory()
    for path in sorted(iter_transcript_files(root)):
        if "subagents" in path.parts:
            continue
        inventory.files += 1
        scan_session(path, window, seat_names, inventory)
    since, until = window
    inventory.startups = [
        s for s in inventory.startups
        if s.started is not None and since <= s.started <= until and s.first_turn is not None
    ]
    return inventory


def _median(values: List[int]) -> int:
    return int(statistics.median(values)) if values else 0


def _cell(values: List[int]) -> str:
    """The median, or `-` when no session could be measured (all cut)."""
    return _fmt(_median(values)) if values else "-"


def _fmt(value: int) -> str:
    return f"{value:,}"


def _table(header: List[str], rows: List[List[str]]) -> List[str]:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(row) + " |" for row in rows]
    return lines


def _by_role(startups: List[Startup]) -> Dict[str, List[Startup]]:
    grouped: Dict[str, List[Startup]] = defaultdict(list)
    for startup in startups:
        grouped[startup.role].append(startup)
    return dict(sorted(grouped.items()))


def _measured(items: List[Startup], name: str) -> List[int]:
    """One source's bytes per session; a cut SessionStart has no card or note figure."""
    split = name in ("role_card", "handover_note")
    return [s.sizes.get(name, 0) for s in items if not (split and s.cut)]


def cut_table(startups: List[Startup], split_at: Optional[float]) -> List[str]:
    """Sessions whose SessionStart text Claude Code cut to a preview, per role, optionally around one instant."""
    spans = [("cut", startups)]
    if split_at is not None:
        spans = [("before", [s for s in startups if (s.started or 0) < split_at]),
                 ("from", [s for s in startups if (s.started or 0) >= split_at])]
    header = ["role"] + ([f"cut {name} / sessions" for name, _ in spans] if split_at is not None
                         else ["cut / sessions"])
    grouped = [_by_role(items) for _, items in spans]
    rows = []
    for role in _by_role(startups):
        cells = [f"{sum(s.cut for s in g.get(role, []))} / {len(g.get(role, []))}" for g in grouped]
        rows.append([role] + cells)
    out = ["## Cut SessionStart texts per role (left out of the role_card and handover_note medians)", ""]
    return out + _table(header, rows)


def role_tables(startups: List[Startup]) -> List[str]:
    """Per-role first-turn tokens (real) and median bytes per startup source (estimated)."""
    grouped = _by_role(startups)
    tokens = [
        [role, str(len(items))]
        + [_fmt(_median([s.first_turn[i] for s in items if s.first_turn])) for i in range(3)]
        + [_fmt(_median([sum(s.first_turn) for s in items if s.first_turn]))]
        for role, items in grouped.items()
    ]
    out = ["## First-turn tokens per role (median per session; real API usage)", ""]
    out += _table(["role", "sessions", "input", "cache write", "cache read", "total"], tokens)
    header = ["role"] + [f"{name} [{label}]" for name, label in SOURCES] + ["project total", "user", "platform"]
    byte_rows = []
    for role, items in grouped.items():
        medians = {name: _median(_measured(items, name)) for name, _ in SOURCES}
        by_label = {PROJECT: 0, USER: 0, PLATFORM: 0}
        for name, label in SOURCES:
            if name not in ("session_start_hook_total",):
                by_label[label] += medians[name]
        byte_rows.append(
            [role] + [_cell(_measured(items, name)) for name, _ in SOURCES]
            + [_fmt(by_label[PROJECT]), _fmt(by_label[USER]), _fmt(by_label[PLATFORM])]
        )
    out += ["", "## Startup bytes per role (median per session; ESTIMATED bytes, not tokens)", ""]
    out += _table(header, byte_rows)
    out += [
        "",
        "Notes: `session_start_hook_total` contains `role_card` and `handover_note` and is left out of the totals. "
        "`rules_in_force` is the first tool result that read each owner rules page within the opening rows (0 = not read). `project` = "
        "the repo controls it; `user` = the user's own ~/.claude files; `platform` = Claude Code itself. The skills "
        "and agent lists are project-configured but include built-in entries; bytes are not tokens (about 3-4 "
        "bytes per token).",
    ]
    return out


def hook_table(hooks: Dict[Tuple[str, str], List[int]]) -> List[str]:
    """Hook additionalContext injections by hook name per day."""
    days = sorted({day for _, day in hooks})
    names = sorted({name for name, _ in hooks})
    rows = []
    for name in names:
        counts = [hooks.get((name, day), [0, 0]) for day in days]
        rows.append([name] + [f"{c[0]} ({_fmt(c[1])} B)" if c[0] else "-" for c in counts] + [str(sum(c[0] for c in counts))])
    out = ["## Hook additionalContext injections per hook per day (count, ESTIMATED bytes)", ""]
    return out + _table(["hook"] + days + ["total"], rows)


def render(inventory: Inventory, days: float, split_at: Optional[float] = None) -> str:
    """The whole report."""
    lines = [f"# Startup context inventory, last {days:g} days", "",
             f"{inventory.files} main-session transcripts read, {len(inventory.startups)} sessions started in the window.", ""]
    lines += role_tables(inventory.startups) + [""] + cut_table(inventory.startups, split_at) + [""]
    lines += hook_table(inventory.hooks)
    return "\n".join(lines)


def main(argv: Optional[List[str]] = None) -> int:
    """Command line entry."""
    parser = argparse.ArgumentParser(description="Per-role startup context: first-turn tokens and bytes per source.")
    parser.add_argument("--days", type=float, default=7.0)
    parser.add_argument("--root", default=None, help="Override the transcript root.")
    parser.add_argument("--split-at", default=None, help="ISO time: count cut texts before and from it.")
    args = parser.parse_args(argv)
    split_at = parse_time(args.split_at) if args.split_at else None
    if args.split_at and split_at is None:
        parser.error(f"--split-at is not an ISO time: {args.split_at}")
    until = dt.datetime.now(dt.timezone.utc).timestamp()
    root = Path(args.root) if args.root else DEFAULT_TRANSCRIPT_ROOT
    inventory = scan(root, (until - args.days * 86400, until), roster_seat_names()[0])
    print(render(inventory, args.days, split_at))
    return 0


if __name__ == "__main__":
    sys.exit(main())
