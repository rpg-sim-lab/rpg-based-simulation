#!/usr/bin/env python3
"""Report-only: edits to a `status: historical` doc other than its `Landed:` line (R16).

TCK-20261221-CLOSED-PLANS-HISTORICAL-WITH-LANDED-LINE, owner #1093 7899328498. A plan whose work landed gets
`status: historical` and one `Landed:` line (PR and ticket ids, the home doc ids); after that it is edited only on
that line (`docs/guidelines/frontmatter_schema.md`, "Closed plans"). This lists each doc that was historical at the
base and changed by the diff in any other line, with the first changed lines. A doc that becomes historical in the
diff is not listed (the base text is not historical), and neither is a doc whose only change is its Landed line.

Reads git only (`git diff base head`, `git show base:path`); writes nothing. The exit status is always 0, and a
failure prints `MARKER:{"error": ...}`. It adds no gate.

    python3 tools/gate_checks/historical_doc_edits.py [--base origin/main] [--head HEAD]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))
from tools.gate_checks.docs_search import HISTORICAL_STATUSES, _frontmatter_status  # noqa: E402

LANDED_LINE = re.compile(r"^\**Landed:\**(\s|$)")
SHOWN_LINES = 3


def _git(root: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-c", "core.quotepath=false", *args], cwd=root, capture_output=True, check=True)
    return proc.stdout.decode("utf-8", errors="replace")


def _changed_lines(root: Path, base: str, head: str, path: str) -> List[str]:
    """The added and removed content lines of one file, diff headers left out."""
    lines = _git(root, "diff", "-U0", "--no-color", base, head, "--", path).splitlines()
    return [ln for ln in lines if ln[:1] in "+-" and not ln.startswith(("+++", "---"))]


def edits_outside_landed(root: Path, base: str, head: str) -> Dict[str, List[str]]:
    """Per doc that was historical at `base`, its changed lines that are not a Landed line."""
    found: Dict[str, List[str]] = {}
    for path in _git(root, "diff", "--name-only", "--diff-filter=M", base, head, "--", "docs").splitlines():
        if not path.endswith(".md"):
            continue
        if _frontmatter_status(_git(root, "show", f"{base}:{path}")) not in HISTORICAL_STATUSES:
            continue
        other = [ln for ln in _changed_lines(root, base, head, path) if not LANDED_LINE.match(ln[1:])]
        if other:
            found[path] = other
    return found


def render(found: Dict[str, List[str]], base: str, head: str) -> str:
    """The report text."""
    if not found:
        return f"historical docs: no edit outside a Landed line ({base}..{head})\n"
    out = [f"historical docs: {len(found)} edited outside the Landed line ({base}..{head}); report only"]
    for path, lines in sorted(found.items()):
        out.append(f"- {path}: {len(lines)} changed lines; first: " + " | ".join(ln[:100] for ln in lines[:SHOWN_LINES]))
    return "\n".join(out) + "\n"


def main(argv: Optional[List[str]] = None) -> int:
    """Print the report; always exit 0."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--root", default=str(_REPO))
    args = parser.parse_args(argv)
    try:
        sys.stdout.write(render(edits_outside_landed(Path(args.root), args.base, args.head), args.base, args.head))
    except (subprocess.CalledProcessError, OSError) as exc:
        print("MARKER:" + json.dumps({"error": f"{type(exc).__name__}: {exc}"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
