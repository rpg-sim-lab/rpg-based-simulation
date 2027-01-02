"""The four tests that failed only in a wide run still pass when the process is already large.

TCK-20261023-FOUR-TESTS-FAIL-ONLY-IN-A-WIDE-SCOPED-RUN-ORDER-DEPENDENT. The cause was not a leaked
fixture: a wide scoped run grows the pytest process past 512 MB, and these tests built a profile with
``max_ram_mb=512`` that the engine compares with the live process RSS, so the kernel went CONSTRAINED
and the certification harness reported ``failed_envelope``. Each of the four is about something other
than RAM, so its ceiling must never bind. This guard re-runs them in a fresh process that reports
1200 MB, which is what a wide run looks like to them. It only reports that size: holding it for real
pushed large check jobs over their memory limit.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

FOUR = (
    "tests/integration/kernel/test_authoritative_outcome_truth.py::test_replay_sources_from_refined_update",
    "tests/certification/test_envelope_violations.py::test_harness_detects_missing_degradation_mode",
    "tests/certification/test_harness_contract.py::test_certification_detects_semantic_drift",
    "tests/certification/test_resilience_recovery.py::test_harness_catches_failed_recovery",
)

_RUNNER = """
import sys, psutil, pytest
LARGE = 1200 * 1024 * 1024
real = psutil.Process.memory_info
psutil.Process.memory_info = lambda self: real(self)._replace(rss=LARGE)  # the engine's collector reads its size here
sys.exit(pytest.main(["-q", "-p", "no:cacheprovider", *sys.argv[1:]]))
"""

_SIZE_SEEN_BY_THE_ENGINE = """
from src.engine.observability import SignalCollector


def test_size():
    collector = SignalCollector("probe", 1)
    collector.collect_platform_signals(0)
    assert collector._cached_rss_mb == 1200
"""


def _run_in_a_large_process(*tests: str) -> None:
    done = subprocess.run(
        [sys.executable, "-c", _RUNNER, *tests],
        cwd=REPO_ROOT, capture_output=True, text=True, timeout=50,  # under the medium budget's 60 s SIGALRM, which would otherwise fire first
    )
    assert done.returncode == 0, done.stdout[-3000:] + done.stderr[-1000:]


def test_the_engine_sees_the_reported_size(tmp_path: Path):
    """Without this the guard below would pass when the engine reads its size in another way."""
    probe = tmp_path / "test_probe.py"
    probe.write_text(_SIZE_SEEN_BY_THE_ENGINE, encoding="utf-8")
    _run_in_a_large_process(str(probe))


def test_the_four_pass_in_a_process_of_1200_mb():
    """A ceiling that binds at this size turns one of the four red."""
    _run_in_a_large_process(*FOUR)
