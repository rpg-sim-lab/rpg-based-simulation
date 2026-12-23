"""Read a headless worker's stream-json output and decide what its run ended as.

Pure functions over files and values: no run record, no process, no lock
(TCK-20261219-SEAT-COMMS-HEADLESS-IMPLEMENTER-LIFECYCLE, plan sections 2 and 9).
"""
from __future__ import annotations

import json
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from fnmatch import fnmatchcase
from pathlib import Path

ALLOWED_TOOLS = frozenset({"Bash", "Read", "Edit", "Write"})
ALLOWED_TOOL_PREFIX = "mcp__knowledge-search__"
REPORT_STATUSES = ("ok", "question", "waiting_host", "blocked", "failed")
TIMEOUT_RC = 124
_SEGMENT = re.compile(r"&&|\|\||;|\||\n")
_RULE = re.compile(r"^(?P<tool>[A-Za-z_]+)(?:\((?P<pattern>.*)\))?$", re.DOTALL)


@dataclass(frozen=True)
class Denial:
    tool: str
    command: str  # the Bash command, or the file path of a file tool
    reason: str
    reason_type: str


@dataclass(frozen=True)
class StreamSummary:
    tools: tuple[str, ...] | None  # None until the init event
    has_result: bool
    result_is_error: bool
    cost_usd: float | None
    peak_context_tokens: int
    denials: tuple[Denial, ...]


def _events(path: Path) -> Iterable[dict]:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return
    for line in text.splitlines():
        try:
            event = json.loads(line)
        except ValueError:  # a line still being written, or cut off by a kill
            continue
        if isinstance(event, dict):
            yield event


def _target(tool_input: object) -> str:
    if not isinstance(tool_input, dict):
        return ""
    return str(tool_input.get("command") or tool_input.get("file_path") or "")


def parse_stream(path: Path) -> StreamSummary:
    """The facts a finished or running worker's stream holds."""
    tools: tuple[str, ...] | None = None
    result: dict | None = None
    peak = 0
    calls: dict[str, tuple[str, str]] = {}  # tool_use id -> (tool, command or path)
    denied: dict[str, Denial] = {}
    for event in _events(path):
        kind, subtype = event.get("type"), event.get("subtype")
        if kind == "system" and subtype == "init":
            tools = tuple(str(t) for t in event.get("tools", ()))
        elif kind == "system" and subtype == "permission_denied":
            use_id = str(event.get("tool_use_id", ""))
            tool, command = calls.get(use_id, (str(event.get("tool_name", "")), ""))
            denied[use_id] = Denial(tool, command, str(event.get("decision_reason", "")),
                                    str(event.get("decision_reason_type", "")))
        elif kind == "assistant":
            message = event.get("message") or {}
            usage = message.get("usage") or {}
            peak = max(peak, sum(int(usage.get(k) or 0) for k in
                                 ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")))
            for block in message.get("content") or ():
                if isinstance(block, dict) and block.get("type") == "tool_use":
                    calls[str(block.get("id", ""))] = (str(block.get("name", "")), _target(block.get("input")))
        elif kind == "result":
            result = event
    for item in (result or {}).get("permission_denials") or ():
        use_id = str(item.get("tool_use_id", ""))
        seen = denied.get(use_id)
        denied[use_id] = Denial(str(item.get("tool_name", "")), _target(item.get("tool_input")),
                                seen.reason if seen else "denied", seen.reason_type if seen else "")
    cost = (result or {}).get("total_cost_usd")
    return StreamSummary(tools, result is not None, bool((result or {}).get("is_error")),
                         float(cost) if cost is not None else None, peak, tuple(denied.values()))


UNTRUSTED_TEXT = "this workspace has not been trusted"


def untrusted_workspace(err_path: Path) -> str | None:
    """The line of claude's stderr that says it dropped the project's allow rules for an untrusted folder."""
    try:
        text = err_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    return next((line.strip() for line in text.splitlines() if UNTRUSTED_TEXT in line), None)


def extra_tools(tools: Sequence[str] | None) -> list[str]:
    """Tools in the init event that a worker must not have."""
    return sorted(t for t in tools or () if t not in ALLOWED_TOOLS and not t.startswith(ALLOWED_TOOL_PREFIX))


def rule_matches(rule: str, tool: str, command: str) -> bool:
    """Whether a settings permission rule covers this call: an approximation used only to label a refusal."""
    parsed = _RULE.match(rule)
    if not parsed or parsed["tool"] != tool:
        return False
    pattern = parsed["pattern"]
    if pattern is None:
        return True
    texts = [command.strip()]
    if tool == "Bash":
        texts += [part.strip() for part in _SEGMENT.split(command) if part.strip()]
    patterns = [pattern] + ([pattern[:-2]] if pattern.endswith(" *") else [])
    return any(fnmatchcase(text, p) for text in texts for p in patterns)


def is_own_limit(denial: Denial, deny_rules: Sequence[str], ask_rules: Sequence[str]) -> bool:
    """True when the worker's own limits refused the call (deny rule, or simply not allowed).

    A hook's refusal, or a call the project puts on its ask list, is somebody else's and goes to the owner path.
    """
    if any(rule_matches(r, denial.tool, denial.command) for r in deny_rules):
        return True
    if denial.reason_type == "hook":
        return False
    return not any(rule_matches(r, denial.tool, denial.command) for r in ask_rules)


@dataclass(frozen=True)
class Outcome:
    """What is known about a run when it is closed."""

    bad_tools: bool
    stop_requested: bool
    foreign_denial: bool
    rc: int | None  # None when nobody saw the child exit
    has_result: bool
    past_deadline: bool
    result_is_error: bool
    reported_status: str | None


def final_status(o: Outcome) -> tuple[str, bool]:
    """(status, timed_out); the first rule that matches wins."""
    if o.bad_tools:
        return "failed", False
    if o.stop_requested:
        return "stopped", False
    if o.foreign_denial:
        return "blocked", False
    if o.rc == TIMEOUT_RC or (not o.has_result and o.past_deadline):
        return "stalled", True
    if not o.has_result:
        return ("died" if o.rc is None else "failed"), False
    if o.result_is_error:
        return "failed", False
    return (o.reported_status if o.reported_status in REPORT_STATUSES else "failed"), False
