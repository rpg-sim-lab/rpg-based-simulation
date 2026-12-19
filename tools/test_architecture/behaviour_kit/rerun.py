"""The rerun rule (lead ruling Q3, 2026-12-18), report-only: the kit says whether a rerun was needed and never refuses to run.

The kit runs once per PR, on the head that goes to readiness. It reruns only when that head changes ``src/`` or ``data/`` against the last kitted head, or when a merge of main
brought in ``src/`` or ``data/`` commits (the base moved). Docs, tests, tools or frontend changes alone need no rerun.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Sequence

WATCHED = ("src", "data")


def _changed(git: Callable[[Sequence[str]], str], old: str, new: str) -> List[str]:
    return [n for n in git(["diff", "--name-only", old, new, "--", *WATCHED]).splitlines() if n.strip()]


def advise(previous: Dict[str, Any], base: str, head: str, git: Callable[[Sequence[str]], str]) -> Dict[str, Any]:
    header = previous.get("header") if isinstance(previous, dict) else None
    if not isinstance(header, dict):
        return {"needed": True, "reasons": ["the previous report has no header object, so nothing can be compared"], "previous_head": None, "previous_base": None}
    prev_head, prev_base = header.get("head"), header.get("base")
    if not prev_head or not prev_base:
        return {"needed": True, "reasons": ["the previous report has no base and head shas, so nothing can be compared"], "previous_head": prev_head, "previous_base": prev_base}
    reasons: List[str] = []
    try:
        head_changes = _changed(git, prev_head, head)
        base_changes = _changed(git, prev_base, base) if prev_base != base else []
    except Exception as exc:  # noqa: BLE001 - an unreadable range is reported, not raised
        return {"needed": True, "reasons": [f"could not compare with the previous kitted head: {str(exc)[:160]}"], "previous_head": prev_head, "previous_base": prev_base}
    if head_changes:
        reasons.append(f"head changed src/ or data/ since the kitted head ({len(head_changes)} file(s), e.g. {head_changes[0]})")
    if base_changes:
        reasons.append(f"the base moved and brought in src/ or data/ changes ({len(base_changes)} file(s), e.g. {base_changes[0]})")
    return {"needed": bool(reasons), "reasons": reasons or ["no src/ or data/ change since the last kitted head"], "previous_head": prev_head, "previous_base": prev_base}
