"""V9 (a living body at or above the starving line for more than K ticks with no meal) fires through the real kernel (TCK-20261211-SIMQ-SEES-BIRTH-DEATH-HUNGER-AND-A-BODY-STUCK-AT-MAX-HUNGER).

A real ``build_kernel`` run, the real events file and the real ``rpg_gate_metrics.compute``. Six living bodies have their hunger held at the starving line after every
tick; K is lowered to 5 ticks by the test's own settings (the real value, 1500, is in config/simulation_quality/starvation_watch.yaml). The positive asserts
``violations > 0`` on the emitted V9 row; the control holds the same bodies just below the line and the row reads 0.
"""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest

from src.observability.events import ObservabilityEventEnvelope
from src.simulation_quality.pillars import PillarId
from src.simulation_quality.scorers import build_all_scorers
from tests.integration.observability.test_gate_validity_checks_fire_through_the_real_kernel import _seed_hungry_worker_beside_an_inn, _set_entities, run_gate_metrics, run_gate_row_set
from tests.simulation_quality.test_survival_pillar import _weights

pytestmark = pytest.mark.integration


def _hold_hunger(forced: set, level: float):
    def prepare(kernel) -> None:
        for entity in [e for e in kernel.state.entities.values() if e.combat.alive][:6]:
            forced.add(entity.id)

    def after_tick(kernel, n: int) -> None:
        entities = dict(kernel.state.entities)
        for eid in forced:
            entity = entities.get(eid)
            if entity is not None and entity.combat.alive:
                entities[eid] = replace(entity, biological=replace(entity.biological, hunger=level))
        _set_entities(kernel, entities)

    return prepare, after_tick


def _short_watch(monkeypatch) -> None:
    from src.observability.starvation_watch import WatchSettings

    monkeypatch.setattr("src.observability.event_recorder.load_watch_settings", lambda: WatchSettings(stuck_ticks=5, meal_min_drop=1.0))


def test_v9_fires_for_bodies_held_at_the_starving_line_with_no_meal(monkeypatch):
    _short_watch(monkeypatch)
    forced: set = set()
    prepare, after_tick = _hold_hunger(forced, 100.0)
    row = run_gate_row_set("gate_pos_v9", 30, prepare=prepare, after_tick=after_tick)["V9"]
    assert row["violations"] > 0
    assert row["examples"] and {example["entity_id"] for example in row["examples"]} <= forced
    assert all(example["ticks"] > 5 for example in row["examples"])  # past K, with what it tried beside it
    assert {"transfers_accepted", "transfers_rejected", "remembered_swept_cells"} <= set(row["examples"][0])


def test_v9_is_quiet_for_the_same_bodies_held_just_below_the_line(monkeypatch):
    _short_watch(monkeypatch)
    forced: set = set()
    prepare, after_tick = _hold_hunger(forced, 60.0)
    assert run_gate_row_set("gate_ctl_v9", 30, prepare=prepare, after_tick=after_tick)["V9"]["violations"] == 0


def test_the_event_data_reads_and_the_survival_pillar_see_a_real_run(monkeypatch):
    """End to end (TCK-20261212-SIMQ-SURVIVAL-PILLAR-SCORES-HUNGER-MEALS-AND-NEED-DEATHS): the meal-count rows come off the real ledger, and the real milestones of
    bodies held at the starving line score in SURVIVAL (the hold sets hunger between ticks, so no tick sees the crossing itself; the crossing has its own tests)."""
    _short_watch(monkeypatch)
    forced: set = set()
    hold, after_tick = _hold_hunger(forced, 100.0)
    events: list = []

    def prepare(kernel) -> None:
        hold(kernel)
        kernel._event_listeners.append(events.extend)

    metrics = run_gate_metrics("gate_survival_e2e", 30, prepare, after_tick)
    body_days = [r["value"] for r in metrics if r["class"] == "report" and r["id"] == "R2.body_days"]
    assert body_days and sum(body_days) > 0

    scorer = next(s for s in build_all_scorers(_weights()) if s.PILLAR_ID == PillarId.SURVIVAL)
    scored = [record for record in (scorer.score(SimpleNamespace(event_type=e.event_type, tick=e.tick, event_id=str(n), entity_id=e.entity_id, payload=e.payload), None)
                                    for n, e in enumerate(events)) if record is not None]
    assert "starving_ticks_milestone" in {record.event_type for record in scored}
    assert sum(record.delta for record in scored) < 0


def test_a_real_meal_is_counted_and_scores_in_survival():
    """A starving worker that knows a food thicket eats in a real run: the meal is in ``R2.meals`` and its real event scores in SURVIVAL."""
    events: list = []

    def prepare(kernel) -> None:
        _seed_hungry_worker_beside_an_inn(kernel)
        kernel._event_listeners.append(events.extend)

    metrics = run_gate_metrics("gate_survival_meal", 40, prepare)
    assert sum(r["value"] for r in metrics if r["class"] == "report" and r["id"] == "R2.meals") > 0
    scorer = next(s for s in build_all_scorers(_weights()) if s.PILLAR_ID == PillarId.SURVIVAL)
    meals = [scorer.score(ObservabilityEventEnvelope.from_simulation_event(e), None) for e in events if e.event_type == "meal_eaten"]
    assert meals and all(record.delta == 1.0 for record in meals)
