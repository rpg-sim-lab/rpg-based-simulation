#!/usr/bin/env python3
"""Report-only: line-number references written in docs prose.

TCK-20261221-NO-PATHS-OR-LINES-IN-DURABLE-PROSE, owner #1093 7899328498. A durable doc names the mechanism id or the
code symbol, never a line number: a number goes stale on any code edit. This counts the line references per doc and
sorts each doc into one group:

- `record`: a class `docs_search.py` excludes, a file name ending in a date, or a named record below. A record says
  what the code looked like at one moment, so its line numbers are evidence.
- `rpg`: the Mechanics Bible, contracts and world rules. Forward-only: only what a change adds is reported.
- `living`: every other `.md` in the folders of `LIVING_PREFIXES`.

Docs outside those folders are not scanned, and neither are fenced code blocks (examples and data).

With no `--base` it reads the working tree and prints the counts, with each reference of the living group. With
`--base` it prints only the references the change adds in living and RPG docs, counted from the merge base to
`--head`, so moved or untouched text is silent.

Reads git and files only; writes nothing. The exit status is always 0, and a failure prints `MARKER:{"error": ...}`.
It adds no gate.

    python3 tools/gate_checks/doc_line_references.py [--base origin/main] [--head HEAD]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from typing import Dict, List, Optional, Tuple

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))
from tools.gate_checks.docs_search import DirSource, GitRefSource, exclusion_reason  # noqa: E402

GROUPS = ("living", "rpg", "record")
RPG_PREFIXES = ("docs/mechanics/", "docs/engine/", "docs/core/", "docs/world_rules/", "docs/combat/", "docs/strategy/")
LIVING_PREFIXES = (
    "docs/guides/", "docs/observability/", "docs/simulation_quality/", "docs/agent-monitoring/", "docs/testing/",
    "docs/guidelines/",
)
RECORD_FILES = {
    "docs/guidelines/intentional_divergences.md": "the behaviour-change log",
    "docs/simulation_quality/eval_matrix_results.md": "the SimQ matrix results",
}
DATED_STEM = re.compile(r"\d{4}[-_]?\d{2}[-_]?\d{2}$")

_SPAN = r"\d+(?:-\d+)?"
LINE_REFERENCE = re.compile(
    rf"[\w./-]*\w\.(?:py|md|yaml|yml|json|jsonl|js|ts|tsx|sh|toml):{_SPAN}(?:,{_SPAN})*"
    r"|#L\d+(?:-L?\d+)?"
    r"|(?<![\w#])L\d+-L?\d+\b"
    r"|\b(?i:lines?)\s+~?\d+(?:(?:\s*[-–]\s*|\s+to\s+)\d+)?"
)
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")

Reference = Tuple[int, str]


def references(text: str) -> List[Reference]:
    """(line number, reference text) for each line reference outside fenced code blocks."""
    found: List[Reference] = []
    fence = ""
    for number, line in enumerate(text.splitlines(), 1):
        mark = FENCE.match(line)
        if fence:
            # A fence closes on a bare run of the same character, at least as long as the opening one.
            if mark and mark.group(1).startswith(fence) and line.strip() == mark.group(1):
                fence = ""
            continue
        if mark:
            fence = mark.group(1)
            continue
        found.extend((number, hit.group(0)) for hit in LINE_REFERENCE.finditer(line))
    return found


def group_of(path: str, text: str) -> Optional[str]:
    """`record`, `rpg`, `living`, or None for a doc that is not scanned."""
    if not path.endswith(".md") or not path.startswith(RPG_PREFIXES + LIVING_PREFIXES):
        return None
    if path in RECORD_FILES or DATED_STEM.search(Path(path).stem) or exclusion_reason(path, text):
        return "record"
    return "rpg" if path.startswith(RPG_PREFIXES) else "living"


def scan(root: Path) -> Dict[str, Dict[str, List[Reference]]]:
    """Per group, the docs of the working tree that hold a line reference."""
    source = DirSource(root)
    found: Dict[str, Dict[str, List[Reference]]] = {group: {} for group in GROUPS}
    for path in source.list_paths(RPG_PREFIXES + LIVING_PREFIXES):
        if not path.endswith(".md"):
            continue
        text = source.read(path)
        if text is None:
            continue
        hits = references(text)
        group = group_of(path, text)
        if group and hits:
            found[group][path] = hits
    return found


def _git(root: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=root, capture_output=True, check=True)
    return proc.stdout.decode("utf-8", errors="replace")


def added(root: Path, base: str, head: str) -> Dict[str, List[Reference]]:
    """Per living or RPG doc, the references `head` holds more often than the merge base does."""
    start = _git(root, "merge-base", base, head).strip()
    before, after = GitRefSource(root, start), GitRefSource(root, head)
    found: Dict[str, List[Reference]] = {}
    changes = _git(root, "diff", "--name-status", "-M", "--diff-filter=AMR", start, head, "--", "docs")
    for row in changes.splitlines():
        status, *paths = row.split("\t")
        old, new = paths[0], paths[-1]
        text = after.read(new)
        if text is None or group_of(new, text) not in ("living", "rpg"):
            continue
        had = Counter() if status == "A" else Counter(ref for _, ref in references(before.read(old) or ""))
        now = references(text)
        surplus = Counter(ref for _, ref in now) - had
        hits: List[Reference] = []
        # Which occurrence is the new one is not knowable from counts; the last ones are named.
        for number, ref in reversed(now):
            if surplus[ref] > 0:
                surplus[ref] -= 1
                hits.append((number, ref))
        if hits:
            found[new] = hits[::-1]
    return found


def _listed(docs: Dict[str, List[Reference]]) -> List[str]:
    out: List[str] = []
    for path, hits in sorted(docs.items()):
        out.append(f"- {path}: {len(hits)}")
        out.extend(f"    {path}:{number}  {ref}" for number, ref in hits)
    return out


def render(found: Dict[str, Dict[str, List[Reference]]]) -> str:
    """The whole-tree report: living docs with each reference, the other groups with counts only."""
    out: List[str] = []
    for group in GROUPS:
        docs = found[group]
        out.append(f"{group}: {sum(map(len, docs.values()))} line references in {len(docs)} docs")
        if group == "living":
            out.extend(_listed(docs))
        else:
            out.extend(f"- {path}: {len(hits)}" for path, hits in sorted(docs.items()))
    return "\n".join(out) + "\n"


def render_added(found: Dict[str, List[Reference]], base: str, head: str) -> str:
    """The report of what a change adds."""
    if not found:
        return f"line references: none added in living or RPG docs ({base}..{head})\n"
    total = sum(map(len, found.values()))
    title = f"line references: {total} added in {len(found)} docs ({base}..{head}); report only"
    return "\n".join([title, *_listed(found)]) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    """Print the report; always exit 0."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--root", default=str(_REPO))
    args = parser.parse_args(argv)
    root = Path(args.root)
    try:
        if args.base:
            sys.stdout.write(render_added(added(root, args.base, args.head), args.base, args.head))
        else:
            sys.stdout.write(render(scan(root)))
    except (subprocess.CalledProcessError, OSError) as exc:
        print("MARKER:" + json.dumps({"error": f"{type(exc).__name__}: {exc}"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
