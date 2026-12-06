"""One arm of the cognition re-run (TCK-20261117-THE-COGNITION-SCORER-COUNTS-ONE-STALE-DIVERGENCE-ONCE-PER-TICK): impl-2's corpus tally spy, unchanged, plus tag counts.

The spy is ``corpus_test_tally_spy.py`` from commit 600a5580e (sha256 cebb0370...), extracted next to this file by the launcher. This file imports it,
adds the three COGNITION grade-stability tests to its ``TESTS`` table, and swaps its ``Capture`` for a subclass that also counts, per pillar, the tags of
every score record the hub persists (the hub persists a record exactly when its accumulator counts it). Extra positive control: for every pillar the
number of persisted records equals the report's ``event_count``. The counts go into the spy's out json under ``tag_counts`` and ``records_written``.

Usage (cwd = the frozen tree, PYTHONPATH = the tree)::

    PYTHONDONTWRITEBYTECODE=1 PYTHONHASHSEED=0 python -B cognition_rerun_tally_spy.py <SR500|SR1000|UP500> <out.json> [<ticks cap>]

The optional ticks cap is for kit_preflight's short fixture only: it caps the ticks the test passes to ``tools.calibrate_simq._run_engine`` (the test then
reads a short run against its anchor, so its verdict is not meaningful; the preflight checks only that the arm runs and records). The real arms never pass it.
"""
from __future__ import annotations

import json
import os
import sys
from collections import Counter, defaultdict
from typing import Any, Callable

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corpus_test_tally_spy as spy  # noqa: E402 -- impl-2's spy, extracted next to this file

COGNITION_TESTS = {
    "SR500": ("test_simq_routing_test_seed42_500t_cognition_grade_stability", "simq_routing_test_seed42_500t"),
    "SR1000": ("test_simq_routing_test_seed42_1000t_cognition_grade_stability", "simq_routing_test_seed42_1000t"),
    "UP500": ("test_urban_political_seed123_500t_cognition_grade_stability", "urban_political_seed123_500t"),
}


class TagCapture(spy.Capture):
    """The spy's capture, plus a count of the tags of every score record the test's hub persists."""

    def __init__(self) -> None:
        super().__init__()
        self.tags: dict = defaultdict(Counter)
        self.records: Counter = Counter()

    def wrap_build_hub(self, real: Callable) -> Callable:
        """The spy's wrap, then ``write`` wrapped on the returned hub's persistence instance."""
        inner = super().wrap_build_hub(real)

        def build_hub(*args: Any, **kwargs: Any) -> Any:
            hub, persistence = inner(*args, **kwargs)
            real_write = hub._persistence.write

            def write(record: Any) -> Any:
                pillar = getattr(record.pillar, "value", str(record.pillar))
                self.records[pillar] += 1
                for tag in record.tags:
                    self.tags[pillar][tag] += 1
                return real_write(record)

            hub._persistence.write = write
            return hub, persistence
        return build_hub


CAPTURES: list = []


def make_capture() -> TagCapture:
    """The capture the spy's ``main`` builds, kept so the counts can be read after it returns."""
    capture = TagCapture()
    CAPTURES.append(capture)
    return capture


def record_controls(capture: TagCapture) -> list[str]:
    """Persisted records per pillar must equal that pillar's event_count in the one captured report."""
    problems = []
    for report in capture.reports:
        for name, pillar in report["pillars"].items():
            if capture.records.get(name, 0) != pillar["event_count"]:
                problems.append(f"{name}: {capture.records.get(name, 0)} record(s) persisted != event_count {pillar['event_count']}")
    return problems


def cap_ticks(cap: int) -> None:
    """Preflight only: wrap the tree's ``_run_engine`` so the test's run is at most ``cap`` ticks (the spy then wraps this wrapper)."""
    import tools.calibrate_simq as cs  # noqa: PLC0415 -- the frozen tree's module (PYTHONPATH = the tree), patched before the spy imports it

    real = cs._run_engine

    def run_engine(name: str, seed: int, ticks: int, *args: Any, **kwargs: Any) -> Any:
        return real(name, seed, min(ticks, cap), *args, **kwargs)

    cs._run_engine = run_engine


def main(argv: list[str]) -> int:
    """Run the spy's main for one of the three tests, then add the tag counts and the record control to its out json."""
    spy.TESTS.update(COGNITION_TESTS)
    if len(argv) > 2:
        cap_ticks(int(argv[2]))
    spy.Capture = make_capture  # the spy's main calls Capture() by its module name
    rc = spy.main(argv[:2])
    out_path = os.path.abspath(argv[1])
    if not CAPTURES or not os.path.exists(out_path):
        print("COGNITION RERUN VOID: the spy wrote no capture or no out json")
        return 1
    capture = CAPTURES[-1]
    with open(out_path, encoding="utf-8") as fh:
        doc = json.load(fh)
    problems = record_controls(capture)
    doc["tag_counts"] = {pillar: dict(sorted(tags.items())) for pillar, tags in sorted(capture.tags.items())}
    doc["records_written"] = dict(sorted(capture.records.items()))
    doc["record_control"] = "PASS" if not problems else "FAIL"
    doc["record_control_problems"] = problems
    doc["ticks_cap"] = int(argv[2]) if len(argv) > 2 else None
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=1, sort_keys=True)
    if problems:
        print("COGNITION RERUN VOID: " + "; ".join(problems))
        return 1
    print(f"COGNITION RERUN OK {argv[0]} rc={rc}")
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
