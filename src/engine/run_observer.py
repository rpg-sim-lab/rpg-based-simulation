"""Observers of a run: they receive each finished event envelope and are closed at shutdown. The engine names none of them.

Whoever builds a kernel passes the factories; the kernel builds the observers when observability is not OFF."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Any, Callable, Optional, Protocol, Sequence

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class RunObserverContext:
    """What an observer may know about the run it is built for."""

    run_id: str
    run_dir: Optional[str]


class RunObserver(Protocol):
    """One observer of one run."""

    def on_envelope(self, envelope: Any) -> None:
        """Take one finished event envelope, on the recorder's drain thread.

        The recorder waits at most 1 second for that thread at shutdown, so a slow batch can still arrive after ``close``:
        a late call must not raise. All observers share that one thread and one bounded queue, so a slow one makes
        events drop for all."""

    def close(self) -> None:
        """Called at each ``Kernel.shutdown()``, after ``EventRecorder.shutdown()`` returned; a repeated call must be harmless."""


RunObserverFactory = Callable[[RunObserverContext], Optional[RunObserver]]


def build_run_observers(factories: Sequence[RunObserverFactory], context: RunObserverContext) -> tuple[RunObserver, ...]:
    """The observers of one run, in factory order; a factory that returns None adds none.

    A factory that raises stops the construction: the observers already built are closed and the error goes to the caller."""
    observers: list[RunObserver] = []
    try:
        for factory in factories:
            observer = factory(context)
            if observer is not None:
                observers.append(observer)
    except Exception:
        close_run_observers(observers)
        raise
    return tuple(observers)


def close_run_observers(observers: Sequence[RunObserver]) -> None:
    """Close each observer; one that raises is logged and the next is still closed."""
    for observer in observers:
        try:
            observer.close()
        except Exception:
            logger.warning("Run observer %s failed to close (non-fatal)", type(observer).__name__, exc_info=True)
