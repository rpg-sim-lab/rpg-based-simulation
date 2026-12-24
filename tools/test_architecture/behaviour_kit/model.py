"""Result records shared by the stages and the report. Nothing here touches a process or a file."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

EXIT_CLEAN, EXIT_FINDINGS, EXIT_STOP, EXIT_HOST_BUSY = 0, 1, 2, 9

PASS, FINDINGS, STOP, NOT_AUTOMATED, NOT_RUN = "PASS", "FINDINGS", "STOP", "NOT_AUTOMATED", "NOT_RUN"


@dataclass
class CommandResult:
    label: str
    out: str  # path of the .out file, relative to the report's out dir
    rc: Optional[int]
    passed: bool
    reason: str = ""  # why it did not pass; empty when it did


@dataclass
class StageResult:
    name: str
    status: str = PASS
    commands: List[CommandResult] = field(default_factory=list)
    findings: List[str] = field(default_factory=list)
    stops: List[str] = field(default_factory=list)
    notes: List[str] = field(default_factory=list)
    hand_step: str = ""  # set for a stage that is not automated yet
    host_busy: bool = False  # the host gate returned busy (rc 9) between two commands of this stage
    tables: List[str] = field(default_factory=list)  # markdown lines printed whole under the stage
    selection: List[str] = field(default_factory=list)  # the tests stage: every selected target with its reasons, sorted
    slow_tests: List[str] = field(default_factory=list)  # the tests stage: the @slow test ids the collect-only run selected
    slow_ran: Optional[List[str]] = None  # those with a non-SKIPPED outcome line in a group .out; None while the outcomes are not read
    slow_skipped: List[str] = field(default_factory=list)  # those whose outcome line says SKIPPED
    removed: List[str] = field(default_factory=list)  # paths this stage removed itself (caches); they go into the report's removed list


def exit_code(stages: List[StageResult], preflight_stops: List[str], host_busy: bool) -> int:
    """9 host busy, 2 any STOP, 1 any FINDING, else 0. A STOP outranks a FINDING; the host-busy stop outranks both."""
    if host_busy or any(s.host_busy for s in stages):
        return EXIT_HOST_BUSY
    if preflight_stops or any(s.stops or s.status == STOP for s in stages):
        return EXIT_STOP
    if any(s.findings for s in stages):
        return EXIT_FINDINGS
    return EXIT_CLEAN
