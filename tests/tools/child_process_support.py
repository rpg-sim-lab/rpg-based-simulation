"""A child process whose recorded identity is stable (TCK-20261224-SECOND-LIVE-HOLDER-TEST-FAILS-WHEN-THE-CHILD-HAS-NO-COMMAND-LINE-YET)."""
from __future__ import annotations

import subprocess
import time

from tools.sessions import state as st

WAIT_S = 5.0


def start_sleeper(seconds: int = 30) -> subprocess.Popen[bytes]:
    """`sleep <seconds>`, returned once `/proc` shows its command line.

    `Popen` can return a few milliseconds before the kernel fills `cmdline`; an identity recorded in that gap has an empty
    one and never matches the same process again.
    """
    child = subprocess.Popen(["sleep", str(seconds)])
    deadline = time.monotonic() + WAIT_S
    while time.monotonic() < deadline:
        identity = st.process_identity(child.pid)
        if identity is not None and identity.cmdline:
            return child
        time.sleep(0.001)
    child.kill()
    child.wait()
    raise AssertionError(f"pid {child.pid} shows no command line in /proc after {WAIT_S} s")
