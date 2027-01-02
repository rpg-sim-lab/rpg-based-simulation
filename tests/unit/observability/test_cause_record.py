"""The cause record (TCK-20261220-A-RUN-RECORDS-WHY-EACH-BODY-DIED-ATE-OR-STARVED-SO-KITS-STOP-WRITING-PROBES): one row type per question, staged on two states and an update."""
from __future__ import annotations

import json
import os
from dataclasses import replace
from typing import Any, Dict, Iterator, List, Optional

import pytest

import src.core.registries  # noqa: F401  (seeds the item registry from content)
from src.core.state import InventoryComponent
from src.content.repository import CatalogRepository
from src.core import need_lines
from src.core.builder import V2EntityBuilder
from src.core.death_cause import DeathCause, DeathRecord
from src.core.enums import EntityRole, Faction, ReasonCode
from src.core.intent_result import IntentResult
from src.core.models.inventory import ItemStack
from src.core.state import AuthoritativeState, CorpseState, EntityState
from src.core.strategic import ObjectiveKind, ObjectiveState, ProjectState
from src.core.updates import EntityUpdate, RejectionEvent, StateUpdate
from src.core.update_models.combat import FightBlow
from src.engine import behavior_consumers
from src.engine.carcass import RAW_MEAT_ITEM
from src.observability.tick_facts import loot_food
from src.observability import cause_record
from src.observability.cause_record import CauseRecord, CauseSettings, load_cause_settings
from src.observability.run_ledger import RunLedger
from src.observability.starvation_watch import WatchSettings
from tools.rpg_measure import cause_record_reader as reader

TILE = (10.0, 10.0)
CORPSE_ID = 1000002
SETTINGS = CauseSettings(hunger_sample_every=50, food_reach_tiles=20)


@pytest.fixture(scope="module", autouse=True)
def _consumers() -> Iterator[None]:
    repo = CatalogRepository("data/content")
    repo.load_all()
    behavior_consumers.configure_behavior_consumers(repo)
    yield
    behavior_consumers.reset_behavior_consumers()


def _body(eid: int, species: str = "human", faction_id: str = "town_council", pos=TILE, hunger: float = 10.0, items=()) -> EntityState:
    body = (V2EntityBuilder(eid).kind(species).location(*pos)
            .identity(role=EntityRole.MONSTER, faction=Faction.MONSTER_HORDE, properties={"species_id": species, "faction_id": faction_id})
            .combat(hp=100, max_hp=100, attack_range=1, readiness=100.0, alive=True).lifecycle(active=True).biological(hunger=hunger).build())
    return replace(body, inventory=replace(body.inventory, items=list(items))) if items else body


def _hungry(body: EntityState, hunger: float) -> EntityState:
    return replace(body, biological=replace(body.biological, hunger=hunger))


def _dead(body: EntityState, cause: DeathCause = DeathCause.COMBAT, attacker: Optional[int] = None, tick: int = 11) -> EntityState:
    record = DeathRecord(cause=cause, tick=tick, last_attacker_id=attacker)
    return replace(body, combat=replace(body.combat, alive=False, hp=0), lifecycle=replace(body.lifecycle, death_record=record))


def _corpse(dead_eid: int = 7, items=None, pos=TILE) -> CorpseState:
    stacks = [ItemStack(RAW_MEAT_ITEM, 3)] if items is None else items
    return CorpseState(id=CORPSE_ID, original_entity_id=dead_eid, position=pos, items=stacks, decay_tick=500)


def _state(tick: int, bodies: List[EntityState], corpses: List[CorpseState] = ()) -> AuthoritativeState:
    return AuthoritativeState(tick=tick, seed=42, entities={e.id: e for e in bodies}, corpses={c.id: c for c in corpses})


def _ate(source_kind: str, source_id: Any = "x", accepted: bool = True) -> IntentResult:
    return IntentResult(transaction_id=None, accepted=accepted, reason=None, source_kind=source_kind, source_id=source_id)


def _results(eid: int, *results: IntentResult) -> StateUpdate:
    return StateUpdate(entity_updates={eid: EntityUpdate(entity_id=eid, intent_results=list(results))})


class _Run:
    def __init__(self, tmp_path, run_id: str = "r1") -> None:
        self.record = CauseRecord(str(tmp_path), run_id, SETTINGS, WatchSettings(stuck_ticks=8, meal_min_drop=5.0))

    def tick(self, prior, current, update=None) -> "_Run":
        self.record.observe(prior, current, update or StateUpdate())
        return self

    def close(self) -> reader.Record:
        self.record.close()
        return reader.load(self.record.file.path)


def _rows(record: reader.Record, row_type: str, **match: Any) -> List[Dict[str, Any]]:
    return [r for r in record.of(row_type) if all(r.get(k) == v for k, v in match.items())]


def test_a_death_names_its_cause_and_its_killer_for_any_victim(tmp_path):
    victim, killer = _body(1, "goblin", "goblin_warband"), _body(2, "human", "bandit_company")
    out = _Run(tmp_path).tick(_state(10, [victim, killer]), _state(11, [_dead(victim, attacker=2), killer])).close()
    (death,) = out.of("death")
    assert death["cause"] == "COMBAT" and death["killer"] == {"eid": 2, "species": "human", "culture": "bandit_company"}
    assert out.footer["unknown_killers"] == 0 and out.footer["unknown_deaths"] == 0


def test_a_killer_gone_from_the_state_keeps_its_kind_and_a_hit_by_nobody_is_counted(tmp_path):
    victim, other, killer = _body(1), _body(3), _body(2, "goblin", "goblin_warband")
    run = _Run(tmp_path)
    run.tick(_state(9, [victim, killer, other]), _state(10, [victim, killer, other]))
    run.tick(_state(10, [victim, other]), _state(11, [_dead(victim, attacker=2), _dead(other, attacker=None)]))
    out = run.close()
    assert _rows(out, "death", eid=1)[0]["killer"]["species"] == "goblin"
    assert _rows(out, "death", eid=3)[0]["killer"] is None
    assert out.footer["unknown_killers"] == 1


def test_a_death_that_is_not_a_kill_keeps_its_last_attacker_and_a_removed_body_has_a_row(tmp_path):
    a, b = _body(1), _body(2)
    out = _Run(tmp_path).tick(_state(10, [a, b]), _state(11, [_dead(a, DeathCause.STARVATION, attacker=2)])).close()
    assert _rows(out, "death", eid=1)[0] | {"killer": None, "last_attacker": 2} == _rows(out, "death", eid=1)[0]
    assert _rows(out, "death", eid=2)[0]["cause"] == "REMOVED" and out.footer["removed_alive"] == 1


def test_a_carried_meal_names_the_food_that_left_and_no_other_goods(tmp_path):
    before = _body(1, hunger=60.0, items=[ItemStack("travel_ration", 1), ItemStack("iron_ore", 1)])
    after = replace(_hungry(before, 30.0), inventory=replace(before.inventory, items=[]))
    out = _Run(tmp_path).tick(_state(10, [before]), _state(11, [after]), _results(1, _ate("CARRIED_FOOD"))).close()
    (meal,) = out.of("meal")
    assert meal["ate"] == [{"way": "CARRIED_FOOD", "item": "travel_ration"}]
    assert (meal["hunger_before"], meal["hunger_after"]) == (60.0, 30.0)


def test_a_corpse_meal_names_the_body_even_when_the_meal_empties_the_corpse(tmp_path):
    eater, dead = _body(1, "goblin", "goblin_warband", hunger=60.0), _dead(_body(7, "human"))
    out = _Run(tmp_path).tick(_state(10, [eater, dead], [_corpse(items=[ItemStack(RAW_MEAT_ITEM, 1)])]), _state(11, [_hungry(eater, 40.0), dead]),
                              _results(1, _ate("CORPSE_FOOD", CORPSE_ID))).close()
    assert out.of("meal")[0]["ate"] == [{"way": "CORPSE_FOOD", "item": RAW_MEAT_ITEM, "corpse": CORPSE_ID, "dead_eid": 7, "species": "human"}]


def test_a_drop_with_no_source_is_counted_and_a_small_drop_from_a_purchase_is_no_meal(tmp_path):
    a, b = _body(1, hunger=60.0), _body(2, hunger=60.0)
    out = _Run(tmp_path).tick(_state(10, [a, b]), _state(11, [_hungry(a, 40.0), _hungry(b, 59.0)]), _results(2, _ate("SHOP_BUY"))).close()
    assert [r["eid"] for r in out.of("meal")] == []  # a body with no update has no results to read
    out = _Run(tmp_path, "r2").tick(_state(10, [a]), _state(11, [_hungry(a, 40.0)]), _results(1)).close()
    assert out.of("meal")[0]["ate"] == [] and out.footer["unsourced_meals"] == 1


def _eater_with_objective(hunger: float = 90.0, payload=None, target: str = str(CORPSE_ID), pos=TILE) -> EntityState:
    project = ProjectState(id="p", kind="hunger", active_objective_id="o",
                           objectives=[ObjectiveState(id="o", kind=ObjectiveKind.REACH_LOCATION, target=target)])
    body = _body(1, hunger=hunger, pos=pos)
    return replace(body, strategic=replace(body.strategic, projects={"p": project}, current_project_id="p"),
                   task=replace(body.task, payload=payload or {}))


def _eat_failed(reason=ReasonCode.SOURCE_DEPLETED, action: str = "EAT", target=None) -> StateUpdate:
    return StateUpdate(rejection_events=[RejectionEvent(tick=10, actor_id=1, action_kind=action, reason=reason, target_id=target)])


@pytest.mark.parametrize("species,pos,items,expected", [
    ("human", TILE, [ItemStack(RAW_MEAT_ITEM, 1)], "food_taboo"),
    ("wolf", (20.0, 10.0), [ItemStack(RAW_MEAT_ITEM, 1)], "out_of_reach"),
    ("wolf", TILE, [], "nothing_edible"),
])
def test_a_failed_eat_is_one_derived_row_with_the_reason_the_action_had(tmp_path, species, pos, items, expected):
    eater, dead = _eater_with_objective(pos=pos), _dead(_body(7, species, "town_council" if species == "human" else "wolf_pack"))
    state = _state(10, [eater, dead], [_corpse(items=items)])
    out = _Run(tmp_path).tick(state, _state(11, [eater, dead], [_corpse(items=items)]), _eat_failed()).close()
    (row,) = [r for r in out.of("refusal") if r["verb"] == "eat"]
    assert (row["basis"], row["reason"], row["emitted_reason"], row["target"]) == ("derived", expected, "SOURCE_DEPLETED", f"CORPSE:{CORPSE_ID}")


def test_the_held_task_corpse_wins_over_the_objective_and_an_unnamed_corpse_is_counted(tmp_path):
    dead = _dead(_body(7, "goblin", "goblin_warband"))
    held = _eater_with_objective(target="999", payload={"action": "EAT", "corpse_id": CORPSE_ID})
    out = _Run(tmp_path).tick(_state(10, [held, dead], [_corpse(items=[])]), _state(11, [held, dead]), _eat_failed()).close()
    assert out.of("refusal")[0]["target"] == f"CORPSE:{CORPSE_ID}"
    none = _body(1, hunger=90.0)
    out = _Run(tmp_path, "r2").tick(_state(10, [none]), _state(11, [none]), _eat_failed()).close()
    assert out.of("refusal")[0] | {"target": None, "basis": "emitted"} == out.of("refusal")[0]
    assert out.footer["unresolved_eat_targets"] == 1


def test_an_emitted_refusal_keeps_its_reason_and_other_town_services_are_no_meal_refusal(tmp_path):
    body = _body(1)
    update = StateUpdate(rejection_events=[
        RejectionEvent(tick=10, actor_id=1, action_kind="EAT", reason=ReasonCode.INSUFFICIENT_GOLD),
        RejectionEvent(tick=10, actor_id=1, action_kind="REST", reason=ReasonCode.NO_BED_FREE, target_id="inn"),
        RejectionEvent(tick=10, actor_id=1, action_kind="INTERACT", reason=ReasonCode.SOURCE_DEPLETED, target_id="NODE:4"),
    ])
    out = _Run(tmp_path).tick(_state(10, [body]), _state(11, [body]), update).close()
    assert [(r["verb"], r["reason"], r["basis"]) for r in out.of("refusal")] == [("eat", "INSUFFICIENT_GOLD", "emitted")]


def _looter(pos=TILE, target=TILE) -> EntityState:
    body = _body(1, pos=pos)
    return replace(body, navigation=replace(body.navigation, target=target))


def test_a_refused_loot_gives_at_most_two_rows_first_asked_and_first_asked_on_arrival(tmp_path):
    dead, corpses = _dead(_body(7)), [_corpse()]
    run = _Run(tmp_path)
    for tick, pos in enumerate(((15.0, 10.0), (13.0, 10.0), TILE, TILE), start=10):
        run.tick(_state(tick, [_looter(pos), dead], corpses), _state(tick + 1, [_looter(pos), dead], corpses))
    out = run.close()
    assert [(r["arrived"], r["reason"], r["units"], r["species"]) for r in out.of("refusal")] == [(False, "food_taboo", 3, "human"), (True, "food_taboo", 3, "human")]


def test_a_body_with_no_taboo_on_the_corpse_gives_no_loot_row(tmp_path):
    dead = _dead(_body(7, "wolf", "wolf_pack"))
    state = _state(10, [_looter(), dead], [_corpse()])
    assert _Run(tmp_path).tick(state, _state(11, [_looter(), dead], [_corpse()])).close().of("refusal") == []


def test_an_accepted_corpse_transfer_is_a_loot_row_with_the_food_taken(tmp_path):
    body, dead = _body(1), _dead(_body(7, "wolf", "wolf_pack"))
    before = _corpse(items=[ItemStack(RAW_MEAT_ITEM, 3), ItemStack("iron_ore", 1)])
    holds = replace(body, inventory=InventoryComponent(items=[ItemStack(RAW_MEAT_ITEM, 3), ItemStack("iron_ore", 1)]))
    out = _Run(tmp_path).tick(_state(10, [body, dead], [before]), _state(11, [holds, dead]), _results(1, _ate("CORPSE", CORPSE_ID))).close()
    (row,) = out.of("loot")
    assert row["food"] == [{"item": RAW_MEAT_ITEM, "quantity": 3}] and row["dead_eid"] == 7 and row["species"] == "wolf"


def test_lines_are_crossed_up_and_down_at_exactly_the_line_and_the_values_come_from_their_owner(tmp_path, monkeypatch):
    monkeypatch.setattr(need_lines, "WEAKENED_LINE", 70.0)
    body = _body(1, hunger=70.0)  # first seen at the line
    run = _Run(tmp_path)
    for tick, hunger in ((10, 70.0), (11, need_lines.STARVING_LINE), (12, 0.0)):
        run.tick(_state(tick - 1, [body]), _state(tick, [_hungry(body, hunger)]))
    out = run.close()
    assert [(r["tick"], r["line"], r["direction"]) for r in out.of("line")] == [
        (10, "pressing", "up"), (10, "weakened", "up"), (11, "starving", "up"), (12, "pressing", "down"), (12, "weakened", "down"), (12, "starving", "down")]
    assert {r["need"] for r in out.of("line")} == {"hunger"} and out.header["lines"]["hunger"]["weakened"] == 70.0


def test_the_food_rows_at_a_starving_crossing_keep_what_is_known_apart_from_what_is_true(tmp_path):
    body = _body(1, "goblin", "goblin_warband", hunger=90.0, pos=(10.0, 10.0))
    dead = _dead(_body(7, "wolf", "wolf_pack"))
    corpses = [_corpse(pos=(12.0, 10.0))]
    state = _state(10, [body, dead], corpses)
    out = _Run(tmp_path).tick(state, _state(11, [_hungry(body, 96.0), dead], corpses)).close()
    (known,), (true,) = out.of("food_known"), out.of("food_true")
    assert known["places"] == [] and known["nearest_in_reach"] is None
    assert true["label"] == "TRUE" and [p["id"] for p in true["places"]] == [f"carcass:{CORPSE_ID}"]


def test_the_attack_rows_count_the_same_as_the_run_ledger(tmp_path):
    attacker, victim = _body(1, "goblin", "goblin_warband"), _body(2)
    update = StateUpdate(entity_updates={2: EntityUpdate(entity_id=2, combat=_hit(attacker_id=1, hp_delta=-7, kind="KILL"))})
    prior, current = _state(10, [attacker, victim]), _state(11, [attacker, victim])
    (row,) = _Run(tmp_path).tick(prior, current, update).close().of("attack")
    RunLedger.reset_run_state()
    RunLedger._count_attacks(prior, current, update)
    try:
        assert list(RunLedger._attacks.values()) == [1] and list(RunLedger._attacks)[0].endswith("|1|1|kill" if row["attacker"]["person"] else "|0|1|kill")
    finally:
        RunLedger.reset_run_state()
    assert (row["attacker"]["eid"], row["victim"]["eid"], row["outcome"], row["damage"]) == (1, 2, "kill", 7)
    assert "skills" not in row and "normal_attacks" not in row  # a hit with no blow records names neither


def test_the_attack_row_names_the_skill_and_the_normal_attack_of_the_blows_that_landed(tmp_path):
    attacker, victim = _body(1, "goblin", "goblin_warband"), _body(2)
    blow = FightBlow(attacker_id=1, defender_id=2, damage=3, tick=11, attacker_level=1, attacker_band=None, defender_level=1, defender_band=None)
    combat = replace(_hit(attacker_id=1, hp_delta=-6, kind="SURVIVE"), fight_blows=(replace(blow, normal_attack_id="sword_blow"), replace(blow, skill_id="power_strike")))
    update = StateUpdate(entity_updates={2: EntityUpdate(entity_id=2, combat=combat)})
    (row,) = _Run(tmp_path).tick(_state(10, [attacker, victim]), _state(11, [attacker, victim]), update).close().of("attack")
    assert (row["normal_attacks"], row["skills"]) == (["sword_blow"], ["power_strike"])


def _hit(attacker_id: int, hp_delta: int, kind: str):
    from src.core.updates import CombatUpdate

    return CombatUpdate(attacker_id=attacker_id, hp_delta=hp_delta, outcome_kind=kind)


def test_two_runs_of_one_seed_write_equal_rows_and_a_taken_name_gets_a_suffix(tmp_path):
    body = _body(1, hunger=96.0)
    state = _state(50, [body])
    first = _Run(tmp_path).tick(state, state).close()
    second = _Run(tmp_path).tick(state, state).close()
    assert first.rows == second.rows
    assert sorted(os.listdir(tmp_path)) == ["cause_record_r1.jsonl", "cause_record_r1_2.jsonl"]


def test_an_error_inside_observe_is_counted_and_the_reader_refuses_the_record(tmp_path):
    run = _Run(tmp_path)
    run.tick(object(), object())
    with pytest.raises(reader.IncompleteRecord, match="errors = 1"):
        run.close()


def test_a_full_queue_and_a_failed_write_are_counted(tmp_path, monkeypatch):
    monkeypatch.setattr(cause_record, "QUEUE_SIZE", 1)
    bodies = [_body(i) for i in range(1, 50)]
    state = _state(10, bodies)
    run = _Run(tmp_path)
    run.record.file._worker.stop()
    run.tick(state, state)
    with pytest.raises(reader.IncompleteRecord, match="dropped"):
        run.close()


def test_rows_a_stopped_writer_never_wrote_make_the_counts_differ(tmp_path):
    run = _Run(tmp_path)
    state = _state(10, [_body(1)])
    run.tick(state, state)
    run.record.file.enqueued += 1
    with pytest.raises(reader.IncompleteRecord, match="rows_enqueued"):
        run.close()


@pytest.mark.parametrize("text", ["", "hunger_sample_every: 0\nfood_reach_tiles: 2\n", "hunger_sample_every: -1\nfood_reach_tiles: 2\n", "hunger_sample_every: true\nfood_reach_tiles: 2\n"])
def test_a_bad_settings_file_raises(tmp_path, text):
    path = tmp_path / "s.yaml"
    path.write_text(text)
    with pytest.raises(ValueError):
        load_cause_settings(path)


def test_the_record_is_off_without_a_directory_and_raises_when_asked_and_unable(tmp_path, monkeypatch):
    for key in ("OBS_CAUSE_RECORD_DIR", "SIM_OBS_CAUSE_RECORD_DIR", "RPG_OBS_CAUSE_RECORD_DIR"):
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(cause_record, "SETTINGS_FILE", tmp_path / "missing.yaml")
    assert CauseRecord.open_for("r") is None
    monkeypatch.setenv("SIM_OBS_CAUSE_RECORD_DIR", str(tmp_path / "out"))
    with pytest.raises(OSError):
        CauseRecord.open_for("r")


def test_the_shipped_settings_load():
    assert load_cause_settings() == SETTINGS


def test_a_body_that_died_with_no_record_stays_an_unknown_death_after_it_is_removed(tmp_path):
    alive = _body(1)
    unrecorded = replace(alive, combat=replace(alive.combat, alive=False, hp=0))  # dead, no DeathRecord
    run = _Run(tmp_path)
    run.tick(_state(10, [alive]), _state(11, [unrecorded]))
    out = run.tick(_state(11, [unrecorded]), _state(12, [])).close()
    assert out.footer["unknown_deaths"] == 1 and [r["cause"] for r in _rows(out, "death", eid=1)] == ["REMOVED"]


def test_a_corpse_refused_whole_is_the_refusal_even_when_another_corpse_there_is_taken(tmp_path):
    mapped_dead, other_dead = _dead(_body(7)), _dead(_body(8, "wolf", "wolf_pack"))
    mapped = _corpse(dead_eid=7)  # the corpse map keeps the last corpse inserted per tile, so ``mapped`` is listed last below
    other = CorpseState(id=CORPSE_ID + 1, original_entity_id=8, position=TILE, items=[ItemStack(RAW_MEAT_ITEM, 2)], decay_tick=500)
    state = _state(10, [_looter(), mapped_dead, other_dead], [other, mapped])
    out = _Run(tmp_path).tick(state, _state(11, [_looter(), mapped_dead, other_dead], [other, mapped])).close()
    (row,) = out.of("refusal")
    assert row["target"] == f"CORPSE:{CORPSE_ID}" and row["reason"] == "food_taboo" and row["units"] == 3


def test_a_loot_row_credits_only_what_the_looter_bag_gained_not_all_that_left_the_corpse(tmp_path):
    body, dead = _body(1), _dead(_body(7, "wolf", "wolf_pack"))
    before = _corpse(items=[ItemStack(RAW_MEAT_ITEM, 3)])
    emptied = _corpse(items=[])  # an eater took the other two units in the same tick
    holds = replace(body, inventory=InventoryComponent(items=[ItemStack(RAW_MEAT_ITEM, 1)]))
    out = _Run(tmp_path).tick(_state(10, [body, dead], [before]), _state(11, [holds, dead], [emptied]), _results(1, _ate("CORPSE", CORPSE_ID))).close()
    assert out.of("loot")[0]["food"] == [{"item": RAW_MEAT_ITEM, "quantity": 1}]


@pytest.mark.parametrize("name, first_gets, second_gets, meat_left", [
    ("the first takes all", 3, 0, 0),
    ("they share", 2, 1, 0),
    ("an eater had one unit and the rest is split", 1, 1, 0),
    ("one takes a part and some stays", 1, 0, 2),
])
def test_the_food_in_the_loot_rows_of_one_corpse_adds_up_to_no_more_than_left_it(name, first_gets, second_gets, meat_left):
    corpse = _corpse(items=[ItemStack(RAW_MEAT_ITEM, 3)])
    after = {corpse.id: _corpse(items=[ItemStack(RAW_MEAT_ITEM, meat_left)])} if meat_left else {}
    bags = {1: [ItemStack(RAW_MEAT_ITEM, first_gets)], 2: [ItemStack(RAW_MEAT_ITEM, second_gets)]}
    update = StateUpdate(entity_updates={i: EntityUpdate(entity_id=i, intent_results=[_ate("CORPSE", corpse.id)]) for i in bags})

    rows = loot_food(update, {corpse.id: corpse}, after, {i: [] for i in bags}, bags)

    assert [sum(part["quantity"] for part in rows[(i, corpse.id)]) for i in bags] == [first_gets, second_gets], name


def test_a_close_that_fails_to_write_never_raises_and_leaves_a_file_the_reader_refuses(tmp_path, monkeypatch):
    run = _Run(tmp_path).tick(_state(10, [_body(1)]), _state(11, [_body(1)]))
    real_close = run.record.file.close

    def refuse(footer: Dict[str, Any]) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(run.record.file, "close", refuse)
    run.record.close()  # logged, not raised: shutdown goes on
    with pytest.raises(reader.IncompleteRecord, match="no footer|no header"):
        reader.load(run.record.file.path)
    real_close({"type": "footer", "tick": 11, "counts": {}})  # stops the drain worker the failed close left running


def test_the_food_reach_setting_is_the_scavenge_radius():
    """The config value is a copy of the scavenge radius; if either moves alone the record's "in reach" stops meaning the scavenge reach."""
    from src.ai.goals.opening_steps import SCAVENGE_RADIUS

    assert load_cause_settings().food_reach_tiles == SCAVENGE_RADIUS
