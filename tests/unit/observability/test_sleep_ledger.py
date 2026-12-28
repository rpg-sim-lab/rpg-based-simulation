"""The sleep ledger reads sleep, collapse, lodging and rest refusals from the state and never writes it (TCK-20261212-SIMQ-SEES-SLEEP-COLLAPSE-AND-LODGING, slice 1).

Sleeps are driven through the real apply path; the wake lines are the engine's own table, never retyped here.
"""
from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace

import pytest

import src.core.registries  # noqa: F401
from src.core.builder import V2EntityBuilder
from src.core.calendar import TICKS_PER_DAY
from src.core.enums import ReasonCode
from src.core.state import AuthoritativeState, TaskComponent
from src.core.updates import StateUpdate
from src.engine.apply import ApplyPath
from src.engine.sleep_debt import COLLAPSE_FLAG, SLEEP_DEBT
from src.observability.run_ledger import LEDGER_LIVE_EVENT
from src.observability.sleep_ledger import SLEEP_TALLY_EVENT, SleepLedger

WHO = 1


@pytest.fixture(autouse=True)
def _clean():
    SleepLedger.reset_run_state()
    SleepLedger.configure(True)
    yield
    SleepLedger.reset_run_state()


def _body(debt=70.0, action=None, collapse=False, hunger=0.0, alive=True, lodged_in=None, hit_tick=None):
    e = (V2EntityBuilder(WHO).kind("hero").location(10.0, 10.0).biological(hunger=hunger, sleep_debt=debt)
         .combat(hp=100, max_hp=100, readiness=100.0, alive=alive).lifecycle(active=True, age_ticks=0, max_age_ticks=100_000).build())
    if action:
        e = replace(e, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": action, **({COLLAPSE_FLAG: True} if collapse else {})}))
    if lodged_in is not None:
        e = replace(e, navigation=replace(e.navigation, lodged_in=lodged_in))
    if hit_tick is not None:
        e = replace(e, combat=replace(e.combat, last_hit_tick=hit_tick))
    return e


def _state(entity, tick=10, world_time=0):
    return AuthoritativeState(tick=tick, seed=1, world_time=world_time, entities={WHO: entity})


def _step(before, after, tick=10, update=None):
    return SleepLedger.observe(_state(before, tick), _state(after, tick + 1), update or SimpleNamespace(entity_updates={}))


def _counts():
    return SleepLedger.tally_event().payload["counts"]


def _species():
    return _body().kind


def test_a_sleep_driven_by_the_apply_path_starts_once_and_ends_rested_with_its_length():
    state = _state(_body(debt=SLEEP_DEBT.collapse_line), tick=0)
    asleep = _state(_body(debt=SLEEP_DEBT.collapse_line, action="SLEEP", collapse=True), tick=0)
    started = [e.event_type for e in SleepLedger.observe(state, asleep, SimpleNamespace(entity_updates={}))]
    assert started == ["sleep_started", "body_collapsed"]
    state, later = asleep, []
    while state.entities[WHO].biological.sleep_debt >= SLEEP_DEBT.wake_line:
        cur = ApplyPath.apply_generation(state, StateUpdate())
        later += SleepLedger.observe(state, cur, SimpleNamespace(entity_updates={}))
        state = cur
    awake = replace(state, tick=state.tick + 1, entities={WHO: replace(state.entities[WHO], task=TaskComponent())})
    ended = SleepLedger.observe(state, awake, SimpleNamespace(entity_updates={}))
    assert later == [] and [e.event_type for e in ended] == ["sleep_ended"]
    assert ended[0].payload["ended_by"] == "rested" and ended[0].payload["ticks"] == awake.tick
    tally = SleepLedger.tally_event().payload
    assert tally["counts"] == {f"collapses|{_species()}": 1, f"wakes|{_species()}|rested": 1}
    assert tally["sleep_ticks"] == {f"{_species()}|SLEEP|ground": state.tick + 1}
    assert tally["longest_sleep_per_body_day"] == {_species(): awake.tick}


@pytest.mark.parametrize("prior, after, ended_by", [   # the stimulus is on the prior body, the effect (waking, a meal) is in the same tick
    (dict(hit_tick=9, hunger=99.0), dict(debt=90.0), "hit"),                    # decision tick 10, hit at 9: the tick after the hit
    (dict(hit_tick=9), dict(debt=10.0), "hit"),
    (dict(), dict(debt=4.0), "rested"),
    (dict(), dict(debt=10.0), "other"),                                       # still above the wake line: not rested
    (dict(hunger=99.0), dict(debt=90.0, hunger=40.0), "hunger"),              # the meal of the waking tick has taken the hunger down
    (dict(), dict(debt=90.0, hunger=99.0), "other"),                          # hunger that was not there when the wake was decided
    (dict(hit_tick=3), dict(debt=90.0), "other"),                             # an older hit is not what ended it
])
def test_what_ended_a_sleep_is_the_first_cause_that_holds(prior, after, ended_by):
    events = _step(_body(action="SLEEP", **prior), _body(**after), tick=10)
    assert events[0].payload["ticks"] is None   # asleep when first seen: unknown length, never a zero-length sleep
    assert _counts()[f"wakes|{_species()}|{ended_by}"] == 1


def test_a_body_that_dies_asleep_is_counted_as_a_death_while_asleep_and_an_awake_death_is_not():
    events = _step(_body(action="REST"), _body(action="REST", alive=False))
    assert [e.payload["ended_by"] for e in events] == ["died"]
    assert _counts()[f"deaths_asleep|{_species()}"] == 1 and _counts()[f"deaths|{_species()}"] == 1
    _step(_body(), _body(alive=False))
    assert _counts()[f"deaths_asleep|{_species()}"] == 1 and _counts()[f"deaths|{_species()}"] == 2
    _step(_body(alive=False), _body(alive=False))
    assert _counts()[f"deaths|{_species()}"] == 2   # a corpse is not a second death


def test_lodging_and_a_refused_rest_are_each_one_event_and_one_count():
    events = _step(_body(), _body(action="REST", lodged_in=4))
    assert [e.event_type for e in events] == ["lodged", "sleep_started"] and events[1].payload["place"] == "bed"
    refusal = SimpleNamespace(entity_updates={WHO: SimpleNamespace(navigation=SimpleNamespace(failure_reason=ReasonCode.NO_BED_FREE.value))})
    assert [e.event_type for e in _step(_body(), _body(), update=refusal)] == ["rest_refused"]
    assert [e.event_type for e in _step(_body(lodged_in=4), _body())] == ["left_lodging"]
    counts = _counts()
    assert counts[f"lodged|{_species()}"] == counts[f"left_lodging|{_species()}"] == 1
    assert counts[f"rest_refused_at_start|{_species()}|{ReasonCode.NO_BED_FREE.value}"] == 1


def test_an_awake_rest_starts_once_and_is_counted_by_place_and_never_as_sleep():
    events = _step(_body(), _body(action="REST_AWAKE", lodged_in=4), tick=10)
    assert [e.event_type for e in events] == ["lodged", "awake_rest_started"]
    assert events[1].payload == {"place": "bed", "health_share": 1.0, "stamina_share": 1.0}
    assert _step(_body(action="REST_AWAKE", lodged_in=4), _body(action="REST_AWAKE", lodged_in=4), tick=11) == []
    tally = SleepLedger.tally_event().payload
    assert tally["counts"][f"awake_rest_ticks|{_species()}|bed"] == 2 and tally["sleep_ticks"] == {}


@pytest.mark.parametrize("prior, after, ended_by", [
    (dict(hit_tick=9), dict(), "hit"),
    (dict(hunger=99.0), dict(), "recovered"),
    (dict(hunger=99.0), dict(hp=50), "hunger"),
    (dict(), dict(hp=50), "other"),
    (dict(hit_tick=9), dict(alive=False), "died"),
])
def test_what_ended_an_awake_rest_is_the_first_cause_that_holds(prior, after, ended_by):
    hp = after.pop("hp", None)
    later = _body(**after)
    later = later if hp is None else replace(later, combat=replace(later.combat, hp=hp))
    events = _step(_body(action="REST_AWAKE", **prior), later, tick=10)
    assert [e.event_type for e in events] == ["awake_rest_ended"]
    assert events[0].payload["ended_by"] == ended_by and events[0].payload["ticks"] is None and events[0].payload["place"] == "ground"
    assert _counts()[f"awake_rest_ends|{_species()}|{ended_by}"] == 1


def test_a_rest_has_its_length_and_a_change_to_sleep_and_back_ends_one_and_starts_the_other():
    _step(_body(), _body(action="REST_AWAKE"), tick=10)
    to_sleep = _step(_body(action="REST_AWAKE"), _body(action="SLEEP"), tick=15)
    assert [e.event_type for e in to_sleep] == ["awake_rest_ended", "sleep_started"] and to_sleep[0].payload["ticks"] == 5
    back = _step(_body(action="SLEEP"), _body(action="REST_AWAKE"), tick=20)
    assert [e.event_type for e in back] == ["awake_rest_started", "sleep_ended"]


def test_a_refused_rest_names_the_action():
    update = SimpleNamespace(
        entity_updates={WHO: SimpleNamespace(navigation=SimpleNamespace(failure_reason=ReasonCode.NO_BED_FREE.value))},
        rejection_events=[SimpleNamespace(actor_id=WHO, action_kind="REST_AWAKE", reason=ReasonCode.NO_BED_FREE)],
    )
    events = _step(_body(), _body(), update=update)
    assert [(e.event_type, e.payload["action"]) for e in events] == [("rest_refused", "REST_AWAKE")]


def test_the_main_sleep_of_a_day_is_its_longest_and_the_tally_reports_the_hour_it_started():
    awake, asleep = _body(debt=10.0), _body(action="SLEEP")
    day = TICKS_PER_DAY
    for start, end, world_time in ((100, 400, day - 100), (500, 530, 600), (3000, 3050, day + day // 2)):   # across midnight from 23h; a short one; noon the next day
        SleepLedger.observe(_state(awake, start - 1, world_time - 1), _state(asleep, start, world_time), SimpleNamespace(entity_updates={}))
        SleepLedger.observe(_state(asleep, end - 1, world_time + end - start - 1), _state(awake, end, world_time + end - start), SimpleNamespace(entity_updates={}))
    tally = SleepLedger.tally_event().payload
    assert tally["longest_sleep_per_body_day"] == {_species(): 300}
    assert tally["main_sleep_start_hour"] == {f"{_species()}|23": 1, f"{_species()}|12": 1}


def test_the_observer_leaves_the_state_as_it_was_and_reset_forgets_the_run():
    before, after = _state(_body()), _state(_body(action="SLEEP"), 11)
    kept = (before.entities[WHO], after.entities[WHO])
    SleepLedger.observe(before, after, SimpleNamespace(entity_updates={}))
    assert (before.entities[WHO], after.entities[WHO]) == kept
    header = {LEDGER_LIVE_EVENT: 1}
    tally = SleepLedger.closing_event(header)
    assert tally.event_type == SLEEP_TALLY_EVENT and tally.severity == "WARNING"
    assert SleepLedger.closing_event({}) is None  # a recorder that never saw the run's header writes no tally
    SleepLedger.reset_run_state()
    assert SleepLedger.closing_event(header) is None
    SleepLedger.configure(True)
    SleepLedger.observe(before, before, SimpleNamespace(entity_updates={}))
    assert SleepLedger.closing_event(header).payload["counts"] == {}  # a run in which nothing happened says so, with zeros
    SleepLedger.reset_run_state()
    SleepLedger.configure(False)
    assert SleepLedger.observe(before, after, SimpleNamespace(entity_updates={})) == []


def test_a_real_run_records_a_collapse_and_the_ledger_leaves_the_state_hash_unchanged(monkeypatch):
    """One body is put at the collapse line in a real kernel run, once with the ledger live and once with it silenced: the events appear only in the first, the final state
    hash is the same."""
    from src.core.species import occupation_of
    from src.engine.checkpoint import CanonicalHashScheduler
    from tests.integration.observability.test_gate_validity_checks_fire_through_the_real_kernel import _set_entities, run_gate_metrics

    def run(run_id):
        seen, seeded, last = [], [], {}

        def prepare(kernel):
            worker = next(e for e in kernel.state.entities.values() if occupation_of(e) == "worker" and e.combat.alive)
            seeded.append(worker.id)
            rest = replace(worker, biological=replace(worker.biological, hunger=0.0, sleep_debt=SLEEP_DEBT.collapse_line + 1.0))
            _set_entities(kernel, {**kernel.state.entities, worker.id: rest})
            kernel._event_listeners.append(seen.extend)

        def after_tick(kernel, n):
            last["hash"] = CanonicalHashScheduler(kernel.state.tick).compute_digest(kernel.state, kernel.state.tick).require_value()

        run_gate_metrics(run_id, 40, prepare, after_tick)
        return {e.event_type for e in seen if e.entity_id == seeded[0]}, last["hash"]

    live_events, live_hash = run("sleep_ledger_live")
    monkeypatch.setattr(SleepLedger, "configure", classmethod(lambda cls, live: None))  # reset leaves it not live
    silent_events, silent_hash = run("sleep_ledger_silent")
    assert {"sleep_started", "body_collapsed"} <= live_events
    assert not {"sleep_started", "body_collapsed"} & silent_events
    assert live_hash == silent_hash


def test_the_kernel_facade_hands_out_the_engine_s_own_sleep_tests_not_copies():
    from src.engine import need_pull, sleep_debt
    from src.engine.kernel import Kernel

    asleep, rested, hungry, flag = Kernel.sleep_rules()
    assert asleep is sleep_debt.is_asleep and rested is sleep_debt.is_rested_enough and hungry is need_pull.hunger_is_pressing and flag == sleep_debt.COLLAPSE_FLAG


def test_a_real_run_with_a_sleeper_writes_exactly_one_tally():
    import json
    import shutil
    from pathlib import Path

    from src.core.species import occupation_of
    from tests.integration.observability.test_gate_validity_checks_fire_through_the_real_kernel import SEED, WORLD, _set_entities
    from tools.test_architecture.rpg_gate_run import build_kernel

    run_dir = Path("data") / "runs" / "sleep_ledger_one_tally"
    kernel = build_kernel(WORLD, SEED, run_dir.name)
    try:
        worker = next(e for e in kernel.state.entities.values() if occupation_of(e) == "worker" and e.combat.alive)
        tired = replace(worker, biological=replace(worker.biological, hunger=0.0, sleep_debt=SLEEP_DEBT.collapse_line + 1.0))
        _set_entities(kernel, {**kernel.state.entities, worker.id: tired})
        for _ in range(40):
            kernel.tick_once()
    finally:
        kernel.shutdown()
    try:
        events = [json.loads(line) for line in (run_dir / "simulation_events.jsonl").read_text(encoding="utf-8").splitlines()]
        tallies = [e for e in events if e["event_type"] == SLEEP_TALLY_EVENT]
        assert len(tallies) == 1 and tallies[0]["payload"]["sleep_ticks"]
    finally:
        shutil.rmtree(run_dir, ignore_errors=True)


def test_a_real_hunger_wake_that_ends_in_a_meal_reads_hunger():
    """A sleeper with a travel ration and pressing hunger is woken by the real kernel, eats in the same tick, and the ledger reads ``hunger`` from the body as it was before the meal."""
    from src.core.species import occupation_of
    from src.core.state import ItemStack
    from tests.integration.observability.test_gate_validity_checks_fire_through_the_real_kernel import _set_entities, run_gate_metrics

    seen, seeded, last = [], [], {}

    def prepare(kernel):
        worker = next(e for e in kernel.state.entities.values() if occupation_of(e) == "worker" and e.combat.alive)
        seeded.append(worker.id)
        sleeper = replace(worker, biological=replace(worker.biological, hunger=90.0, sleep_debt=70.0), task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "SLEEP"}),
                          inventory=replace(worker.inventory, items=[ItemStack(item_id="travel_ration", quantity=1)]))
        _set_entities(kernel, {**kernel.state.entities, worker.id: sleeper})
        kernel._event_listeners.append(seen.extend)

    def after_tick(kernel, n):
        last["hunger"] = kernel.state.entities[seeded[0]].biological.hunger

    run_gate_metrics("sleep_ledger_hunger_wake", 30, prepare, after_tick)
    ended = [e for e in seen if e.event_type == "sleep_ended" and e.entity_id == seeded[0]]
    assert ended and ended[0].payload["ended_by"] == "hunger" and last["hunger"] < 90.0 - 10.0
