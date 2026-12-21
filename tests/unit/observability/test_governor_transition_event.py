"""``governor_transition_event`` is the governor block moved out of the kernel (TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES): the same event on a transition, None without one."""
from __future__ import annotations

from types import SimpleNamespace

from src.core.governance import RuntimeMode
from src.observability.events import governor_transition_event


def _status(last_transition_tick: int, mode: RuntimeMode, previous: str = "NORMAL", dwell: int = 4) -> SimpleNamespace:
    return SimpleNamespace(last_transition_tick=last_transition_tick, current_mode=mode, previous_mode=previous, mode_dwell_ticks=dwell)


def test_a_transition_on_the_prior_tick_gives_the_event_with_its_modes_and_severity():
    mode = next(m for m in RuntimeMode if m.name != "NORMAL")
    event = governor_transition_event(_status(9, mode), prior_tick=9, tick=10)
    assert (event.event_type, event.event_category, event.tick, event.severity, event.source_system) == ("GovernorModeChanged", "infrastructure", 10, "WARNING", "resource_governor")
    assert event.payload == {"previous_mode": "NORMAL", "current_mode": mode.name, "mode_dwell_ticks": 4}
    assert event.message == f"Governor operational mode transitioned from NORMAL to {mode.name}"


def test_a_return_to_normal_is_info():
    event = governor_transition_event(_status(9, RuntimeMode.NORMAL, previous="DEGRADED"), prior_tick=9, tick=10)
    assert event.severity == "INFO" and event.payload["previous_mode"] == "DEGRADED"


def test_no_transition_this_tick_gives_none():
    assert governor_transition_event(_status(3, RuntimeMode.NORMAL), prior_tick=9, tick=10) is None
    assert governor_transition_event(object(), prior_tick=9, tick=10) is None
