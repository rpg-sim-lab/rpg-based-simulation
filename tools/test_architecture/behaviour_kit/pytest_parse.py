"""Read a pytest ``.out`` file: did the run account for every selected test, and which test ids are red. Pure parsers over text; the rules are q94's section 3
(``complete()`` and the red-id extraction of its kit on the measurement disk), cut into functions."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional

SUMMARY_LINE = re.compile(r"^=+ .* in [\d.]+s")
COLLECTED = re.compile(r"collected (\d+) items?(?: / (\d+) deselected)?(?: / (\d+) selected)?")
WORKERS = re.compile(r"(\d+) workers? \[(\d+) items?\]")
OUTCOMES = re.compile(r"(\d+) (failed|passed|skipped|xfailed|xpassed|errors?)\b")
INTERNALERROR = re.compile(r"^INTERNALERROR>", re.M)
# Only a status token that starts a line (after the optional xdist worker prefix) and is followed by a test id with ``::`` is a red; the word in a test name or a message is not.
RED_LINE = re.compile(r"^(?:\[gw\d+\] \[ *\d+%\] )?(?:FAILED|ERROR) (?P<id>tests/\S+?::\S.*?)(?: - .*)?\s*$", re.M)


@dataclass(frozen=True)
class Completeness:
    selected: Optional[int]
    accounted: int
    has_summary: bool
    internal_error: bool

    @property
    def ok(self) -> bool:
        return self.has_summary and self.selected is not None and self.accounted == self.selected and not self.internal_error

    def describe(self) -> str:
        return f"selected={self.selected} accounted={self.accounted} summary={'yes' if self.has_summary else 'NO'} internalerror={'YES' if self.internal_error else 'no'}"


def completeness(text: str) -> Completeness:
    """Selected N (the last "collected ... / K selected" line, or the xdist "workers [K items]" line), accounted = the outcomes on the last summary line."""
    selected: Optional[int] = None
    for m in COLLECTED.finditer(text):
        selected = int(m.group(3)) if m.group(3) else int(m.group(1))
    workers = WORKERS.findall(text)
    if workers:
        selected = int(workers[-1][1])
    summaries = [line for line in text.splitlines() if SUMMARY_LINE.match(line)]
    accounted = sum(int(n) for n, _ in OUTCOMES.findall(summaries[-1])) if summaries else 0
    return Completeness(selected, accounted, bool(summaries), bool(INTERNALERROR.search(text)))


def red_ids(text: str) -> List[str]:
    """Sorted unique test ids of every FAILED or ERROR line that names a test (``path::name``)."""
    return sorted({m.group("id").strip() for m in RED_LINE.finditer(text)})


def slow_ids(text: str) -> List[str]:
    """Test ids from a ``--collect-only -q`` output: the lines of the form ``path::name``."""
    return sorted({line.strip() for line in text.splitlines() if re.match(r"^tests/\S+\.py::\S", line.strip())})


def collected_count(text: str) -> Optional[int]:
    """The number pytest says it selected in a ``--collect-only`` run: ``collected N items / M deselected / K selected`` (K), or ``N tests collected``, else None."""
    selected: Optional[int] = None
    for m in COLLECTED.finditer(text):
        selected = int(m.group(3)) if m.group(3) else int(m.group(1))
    if selected is None:
        m2 = re.search(r"(\d+)(?:/\d+)? tests? collected", text)
        selected = int(m2.group(1)) if m2 else None
    return selected
