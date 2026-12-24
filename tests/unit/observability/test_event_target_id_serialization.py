"""A set `target_id` reaches the event file and the stream; an unset one leaves no key."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List
from unittest.mock import patch

from src.observability.event_recorder import EventRecorder
from src.observability.events import ObservabilityEventEnvelope, SimulationEvent


def _event(**extra: int) -> SimulationEvent:
    return SimulationEvent(event_type="combat_engagement_started", event_category="combat", tick=3, entity_id=2,
                           source_system="test", message="", **extra)


def _written_rows(tmp_path: Path, *events: SimulationEvent) -> List[Dict[str, Any]]:
    recorder = EventRecorder(run_dir=str(tmp_path), enabled=True)
    for event in events:
        recorder.record(event)
    recorder.shutdown()
    lines = (tmp_path / "simulation_events.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def test_a_set_target_id_is_written_and_read_back(tmp_path: Path) -> None:
    [row] = _written_rows(tmp_path, _event(target_id=1))

    assert row["target_id"] == 1
    assert SimulationEvent(**row).target_id == 1


def test_an_unset_target_id_leaves_no_key(tmp_path: Path) -> None:
    [row] = _written_rows(tmp_path, _event())

    assert "target_id" not in row
    assert SimulationEvent(**row).target_id is None


def test_the_stream_publish_keeps_the_target_id(tmp_path: Path) -> None:
    recorder = EventRecorder(run_dir=str(tmp_path), enabled=True)
    envelope = ObservabilityEventEnvelope.from_simulation_event(_event(target_id=1), run_id="r")
    with patch("src.observability.stream.factory.get_event_stream_adapter") as adapter:
        recorder._publish_envelope_to_stream(envelope)
    recorder.shutdown()

    assert adapter.return_value.publish.call_args.args[0].target_id == 1
