"""Positive controls of the ``town_council_counts`` spy: every counter is shown counting a case built to happen. Constructed apply calls only, no world run."""
import importlib.util
from dataclasses import replace
from pathlib import Path

from src.core.builder import V2EntityBuilder
from src.core.death_cause import DeathCause, DeathRecord
from src.core.enums import Faction
from src.core.intent_result import IntentResult
from src.core.spawn_source import SpawnKind, SpawnSource
from src.core.state import AuthoritativeState, BuildingState, InventoryComponent, RegionState
from src.core.updates import EntityUpdate, StateUpdate
from src.core.update_models.combat import CombatUpdate
from src.domains.world_emergence.schema import WorldEvent, WorldEventCategory
from src.engine.apply import ApplyPath

SPIES = Path(__file__).resolve().parents[2] / "tools" / "rpg_measure" / "behaviour_probes" / "spies"


def _load(name):
    spec = importlib.util.spec_from_file_location(f"_t_{name}", SPIES / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


SPY = _load("town_council_counts")


def _body(eid, faction_id, pos, species="human", occupation=None, gold=0, hunger=0.0):
    builder = V2EntityBuilder(eid).kind(species).properties({"species_id": species, "faction_id": faction_id}).location(*pos).inventory(gold=gold)
    if occupation:
        builder = builder.identity(occupation=occupation)
    return builder.biological(hunger=hunger).build()


def _state(tick=1, **kwargs):
    entities = {
        1: _body(1, "town_council", (5.0, 5.0), gold=7, hunger=96.0),
        2: _body(2, "swamp_tribe", (5.0, 12.0), species="lizardfolk"),
        3: _body(3, "orc_clan", (6.0, 6.0), species="orc"),
        4: _body(4, "town_council", (5.0, 6.0), occupation="hero"),
    }
    base = {"tick": tick, "seed": 1, "entities": entities, "global_resources": {"faction_town_council_gold": 100.0, "faction_hero_guild_gold": 50.0}}
    return AuthoritativeState(**{**base, **kwargs})


def _strike(attacker, victim, hp_delta=-3, **combat):
    return StateUpdate(entity_updates={victim: EntityUpdate(entity_id=victim, combat=CombatUpdate(attacker_id=attacker, hp_delta=hp_delta, **combat))})


class _Kernel:
    def __init__(self, state):
        self.state = state


class _Ctx:
    def __init__(self, state):
        self.kernel = _Kernel(state)


def _apply(hooks, state, update):
    new = ApplyPath.apply_generation(state, update, next_tick=state.tick + 1)
    hooks.on_call(None, SPY.PATCH_TARGETS[0], (state, update), {}, new)
    return new


def test_classes_t0_coin_and_a_strike_counted_once_not_carried_to_later_ticks():
    hooks = SPY.make_hooks()
    state = _apply(hooks, _state(), _strike(1, 2, damage_taken=3))
    assert state.entities[2].combat.last_attacker_id == 1  # the STATE remembers the attacker; the count reads only the update
    for _ in range(3):
        state = _apply(hooks, state, StateUpdate())
    rec = hooks.records()
    assert rec["t0"]["classes"] == {"town": 1, "lizardfolk": 1, "orc": 1, "trio": 1}
    assert rec["t0"]["coin"]["bodies"] == 7 and rec["t0"]["total_coin"] == 157
    assert rec["strikes"] == {"town>lizardfolk": [1, 1, 0]}
    assert [(f["pair"], f["first"], f["distance"]) for f in rec["fights"]] == [("lizardfolk|town", "town", 7)]
    assert rec["coin"]["residual_ticks"] == 0 and rec["coin"]["gap_ticks"] == 0


def test_a_quiet_gap_starts_a_new_fight_two_strikes_on_one_tick_are_mutual_and_a_rejected_one_is_apart():
    hooks = SPY.make_hooks()
    both = StateUpdate(entity_updates={**_strike(1, 2).entity_updates, **_strike(2, 1).entity_updates})
    state = _apply(hooks, _state(), both)
    state = _apply(hooks, state, _strike(2, 1, hp_delta=0))  # a miss, same fight
    state = _apply(hooks, _state(tick=state.tick + SPY.FIGHT_GAP, entities=state.entities), _strike(2, 1))
    _apply(hooks, state, _strike(2, 4, outcome_kind="REJECTED"))
    rec = hooks.records()
    assert [f["first"] for f in rec["fights"]] == ["mutual", "lizardfolk"]
    assert rec["strikes"]["lizardfolk>town"] == [3, 2, 0] and rec["rejected_strikes"] == 1


def test_coin_leak_and_old_key_and_a_declared_mint():
    hooks = SPY.make_hooks()
    state = _apply(hooks, _state(), StateUpdate(resource_updates={"faction_hero_guild_gold": -20.0}))  # coin destroyed: a residual
    state = _apply(hooks, state, StateUpdate(resource_updates={"faction_hero_guild_gold": 5.0, "faction_town_council_gold": -5.0}))  # moved: no residual
    newcomer = _body(9, "town_council", (1.0, 1.0), gold=11)
    _apply(hooks, state, StateUpdate(entities_add=[newcomer], entity_spawn_sources={9: SpawnSource(kind=SpawnKind.BIRTH, parent_ids=(1, 4))}))
    rec = hooks.records()
    assert rec["coin"]["residual_ticks"] == 1 and rec["coin"]["residual_sum"] == -20 and rec["coin"]["mints"] == 11
    assert rec["old_key"] == {"rise": 5.0, "fall": 20.0, "ticks_in_update": 2}
    assert sum(rec["adds"].values()) == 1 and next(iter(rec["adds"])).startswith("BIRTH|")


def test_a_death_names_the_victim_and_the_killer_class():
    hooks = SPY.make_hooks()
    prior = _state()
    dead = prior.entities[1]
    record = DeathRecord(cause=DeathCause.COMBAT, tick=2, last_attacker_id=2)
    dead = replace(dead, combat=replace(dead.combat, hp=0, alive=False), lifecycle=replace(dead.lifecycle, death_record=record))
    hooks.on_call(None, SPY.PATCH_TARGETS[0], (prior, StateUpdate()), {}, _state(tick=2, entities={**prior.entities, 1: dead}))
    assert hooks.records()["deaths"] == {f"town|human|{DeathCause.COMBAT.value}|lizardfolk": 1}


def test_region_change_sovereignty_orc_intent_serves_targeting_and_hunger_and_serves_leaves_no_cache():
    region = RegionState(id="town", name="town", bounds=(0, 0, 20, 20), owner_faction_id=int(Faction.HERO_GUILD))
    inn = BuildingState(id=10, kind="inn", position=(5.0, 5.0), functional=True, inventory=InventoryComponent(gold=3))
    state = _state(tick=99, regions={"town": region}, buildings={10: inn})
    hooks = SPY.make_hooks()
    refused = IntentResult(transaction_id="t", accepted=False, reason=None, source_kind="WAGE", source_id=10)
    new = ApplyPath.apply_generation(state, StateUpdate(), next_tick=100)
    update = StateUpdate(
        entity_updates={3: EntityUpdate(entity_id=3, intent_results=[refused])},
        world_events_add=[WorldEvent(category=WorldEventCategory.SOVEREIGNTY_SHIFT, tick=100, region_id="town", subject="TOWN_COUNCIL")],
    )
    changed = _state(tick=100, regions={"town": RegionState(id="town", name="town", bounds=(0, 0, 20, 20), owner_faction_id=int(Faction.TOWN_COUNCIL))}, buildings={10: inn})
    hooks.on_call(None, SPY.PATCH_TARGETS[0], (state, update), {}, changed)
    fresh = _state(tick=100, regions=new.regions, buildings={10: inn})
    hooks.on_tick(_Ctx(fresh), SPY.SERVE_EVERY)
    rec = hooks.records()
    assert rec["region_changes"] == [[100, "town", int(Faction.HERO_GUILD), int(Faction.TOWN_COUNCIL)]]
    assert rec["sovereignty"] == [[100, "TOWN_COUNCIL", "town"]]
    assert rec["orc_intents"] == {"WAGE|rejected": 1}
    assert sum(rec["orc_serves"].values()) == 1
    assert rec["hunger"]["town"] == [1, 1, 1] and rec["hunger"]["trio"] == [1, 0, 0]
    assert fresh._region_index_cache is None  # the lookup cache went to the copy


def test_the_summary_prints_the_stop_rule_numbers():
    hooks = SPY.make_hooks()
    _apply(hooks, _state(), _strike(1, 2))
    lines = _load("town_council_counts_summary").summarise({"cells_head_w_one_s42": hooks.records()})
    assert any(line.startswith("STOP-RULE NUMBERS w_one head (1 cells): town/trio-lizardfolk fights 1, started by town or trio 1") for line in lines)
