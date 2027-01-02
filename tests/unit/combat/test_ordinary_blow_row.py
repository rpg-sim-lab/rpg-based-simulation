"""The ordinary blow takes its sort and strength from the row of the normal attack, and a swing's record keeps that row (TCK-20261229-THE-WEAPON-IN-THE-HAND-DECIDES-THE-NORMAL-ATTACK).

The attacker is a hero, whose blow with a sword is the ``slash`` row (TCK-20261229-MAGIC-USERS-STRIKE-WITH-MAGIC)."""
from __future__ import annotations

import dataclasses

import pytest

from src.content.actions import swing_length
from src.content.common_knowledge_seed import warmed_catalog
from src.content.resolver import EntityArchetypeResolver
from src.content.skills import skill_of_record
from src.core.state import EquipSlot
from src.core.updates import StateUpdate
from src.engine.apply import ApplyPath
from src.engine.blow_choice import choose_blow
from src.engine.domain.combat_actions import CombatActions
from src.engine.engagement_hold import (
    MIN_RECOVERY_SCALE,
    attack_interval,
    longest_default_attack_interval,
    swing_spread,
)
from src.engine.pipeline_phases.actions import ActionRoutingPhase
from src.engine.pipeline_phases.body_actions import BodyActionPhase
from src.engine.swing import BLOW_ROW
from src.entities.archetype_factory import ArchetypeEntityFactory, EntitySpawnContext
from src.entities.contract_builder import resolved_archetype_to_contract
from src.observability.review_record import _fight_marks
from src.observability.shapers.combat import CombatShaper
from tests.helpers.entities import make_entity, make_state

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("unit")]

ME, FOE = 1, 2
TICK = 7


def _me(weapon: str | None = "iron_sword"):
    me = make_entity(ME, kind="human", pos=(0.0, 0.0), atk=20, attack_range=1, hp=100, max_hp=100, readiness=100.0,
                     properties={"faction_id": "town_council", "archetype_id": "adventurer_hero"})
    slots = {} if weapon is None else {EquipSlot.MAIN_HAND: weapon}
    return dataclasses.replace(me, equipment=dataclasses.replace(me.equipment, slots=slots, durability={slot: 100.0 for slot in slots}))


def _foe():
    return make_entity(FOE, kind="goblin", pos=(1.0, 0.0), atk=5, def_stat=0, attack_range=1, hp=1000, max_hp=1000,
                       properties={"faction_id": "goblin_warband", "archetype_id": "goblin_raider"})


def _change_row(monkeypatch: pytest.MonkeyPatch, row_id: str, **changes) -> None:
    rows = warmed_catalog().normal_attacks
    monkeypatch.setitem(rows, row_id, rows[row_id].model_copy(update=changes))


def _mid_swing(me):
    state = make_state(entities=[me, _foe()], tick=TICK, world_time=1200)
    started = CombatActions.execute_attack(me, {"target_id": FOE}, TICK, None, state)[ME]
    return dataclasses.replace(me, action=started.action.set_record)


def _landing(me, foe=None):
    state = make_state(entities=[me, foe or _foe()], tick=me.action.until_tick, world_time=1200)
    return state, BodyActionPhase.run(state, ActionRoutingPhase.route(state, StateUpdate()))


def _damage(me) -> int:
    return _landing(me)[1].entity_updates[FOE].combat.damage_taken


def test_the_strength_of_the_row_is_in_the_blow_and_in_the_choice_of_a_blow(monkeypatch: pytest.MonkeyPatch) -> None:
    plain = _damage(_mid_swing(_me()))
    _change_row(monkeypatch, "slash", strength=2.0)
    assert _damage(_mid_swing(_me())) > plain
    state = make_state(entities=[_me(), _foe()], tick=TICK, world_time=1200)
    assert choose_blow(state, _me(), _foe()).attack == 40.0


def test_a_magical_ordinary_blow_does_not_wear_the_weapon(monkeypatch: pytest.MonkeyPatch) -> None:
    assert _landing(_mid_swing(_me()))[1].entity_updates[ME].equipment is not None
    _change_row(monkeypatch, "slash", sort="magical")
    assert _landing(_mid_swing(_me()))[1].entity_updates[ME].equipment is None


def test_a_swing_lands_with_the_row_it_began_with_and_is_logged_as_an_attack(monkeypatch: pytest.MonkeyPatch) -> None:
    _change_row(monkeypatch, "slash", strength=3.0)
    me = _mid_swing(_me())
    assert me.action.what == "slash"
    broken = dataclasses.replace(me, equipment=dataclasses.replace(me.equipment, durability={EquipSlot.MAIN_HAND: 0.0}))
    assert _damage(broken) == _damage(me)
    task = _landing(me)[1].entity_updates[ME].task.payload_set
    assert (task["action"], "skill_id" in task) == ("ATTACK", False)


@pytest.mark.parametrize("what", ["", "a_row_no_catalog_has"])
def test_a_record_without_a_known_id_lands_with_the_row_of_the_moment(what: str) -> None:
    me = _mid_swing(_me())
    old = dataclasses.replace(me, action=dataclasses.replace(me.action, what=what))
    assert _damage(old) == _damage(me)
    assert _landing(old)[1].entity_updates[ME].task.payload_set["action"] == "ATTACK"


def test_a_lost_ordinary_swing_names_no_skill() -> None:
    me = _mid_swing(_me())
    dead = dataclasses.replace(_foe(), combat=dataclasses.replace(_foe().combat, alive=False, hp=0))
    state, update = _landing(me, dead)
    lost = [event.payload for event in CombatShaper().shape(state, update, state.tick) if event.event_type == "swing_lost"]
    assert lost == [{"reason": "target_dead"}]


def test_the_landed_blow_and_the_fight_mark_name_the_row_it_was_struck_by_not_the_weapon_of_the_moment() -> None:
    me = _mid_swing(_me())
    broken = dataclasses.replace(me, equipment=dataclasses.replace(me.equipment, durability={EquipSlot.MAIN_HAND: 0.0}))  # bare hands now
    state, update = _landing(broken)
    assert [blow.normal_attack_id for blow in update.entity_updates[FOE].combat.fight_blows] == ["slash"]
    (mark,) = _fight_marks(state, ApplyPath.apply_generation(state, update), update)
    assert (mark["normal_attacks"], "skills" in mark) == (["slash"], False)


def test_a_pace_of_one_and_a_half_slows_the_body_by_as_much(monkeypatch: pytest.MonkeyPatch) -> None:
    def speed() -> float:
        contract = resolved_archetype_to_contract(EntityArchetypeResolver(warmed_catalog()).resolve("village_worker"))
        return ArchetypeEntityFactory().build_entity(ME, contract, EntitySpawnContext(position=(0.0, 0.0)), 42).combat.readiness_speed

    plain = speed()
    _change_row(monkeypatch, "fists", pace=1.5)
    assert speed() == pytest.approx(plain / 1.5)


def test_no_normal_attack_row_has_the_id_of_a_skill() -> None:
    assert [row_id for row_id in warmed_catalog().normal_attacks if skill_of_record(row_id)] == []


def test_the_swing_of_a_slow_weapon_lies_inside_the_hold(monkeypatch: pytest.MonkeyPatch) -> None:
    cat = warmed_catalog()
    assert swing_spread(longest_default_attack_interval(cat)) == 0
    quick = attack_interval(recovery_scale=MIN_RECOVERY_SCALE, catalog=cat)
    _change_row(monkeypatch, "axe_blow", pace=2.0)
    longest = longest_default_attack_interval(cat)
    slow_swing, quick_swing = (swing_length(BLOW_ROW, ticks, None, cat) for ticks in (longest, quick))
    assert swing_spread(longest) >= slow_swing - quick_swing > 0
