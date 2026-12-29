"""Set iteration order must not decide simulation outcomes (TCK-20261029-STATE-SET-ORDER-FOLLOWS-PYTHONHASHSEED).

Each case runs in subprocesses at several PYTHONHASHSEED values and compares the result, because the order of a
set of str follows the process hash seed and cannot be varied inside one process.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap

import pytest

SEEDS = ("0", "1", "2", "3", "4")


def _run(code: str, seed: str) -> str:
    env = {**os.environ, "PYTHONHASHSEED": seed}
    out = subprocess.run([sys.executable, "-c", textwrap.dedent(code)], env=env, capture_output=True, text=True, check=True)
    return out.stdout.strip()


def _across_seeds(code: str) -> dict[str, str]:
    return {seed: _run(code, seed) for seed in SEEDS}


_SKILL_PICK = """
from src.content.skills import skill_row
from src.core.skills import SkillCategory
from src.engine.blow_choice import Blow, hardest_blow
blows = [Blow(skill_row(i), 20, 1) for i in frozenset(["HEAVY_STRIKE", "fireball"])]
print(hardest_blow(blows, dict.fromkeys(SkillCategory, 4)).skill.id)
"""


def test_equal_power_skills_pick_the_lowest_skill_id_at_every_seed():  # the name the parity ledger (COMB-264, COMB-265) points at
    """The two blows have equal attack, so equal damage: the tie goes by skill id."""
    picks = _across_seeds(_SKILL_PICK)
    assert set(picks.values()) == {"HEAVY_STRIKE"}, picks


def test_positive_control_the_unkeyed_sort_flips_with_the_seed():
    """The old shape (sort on power alone, stable over set order) picks differently across seeds."""
    code = """
from src.content.skills import skill_row
skills = [skill_row(i) for i in frozenset(["HEAVY_STRIKE", "fireball"])]
skills.sort(key=lambda s: s.power, reverse=True)
print(skills[0].id)
"""
    assert len(set(_across_seeds(code).values())) > 1, "no seed in SEEDS flips the old shape, so the control proves nothing"


def test_the_known_blows_come_in_one_order_at_every_seed():
    code = """
import dataclasses
from src.engine.blow_choice import known_blows
from tests.helpers.entities import make_entity
body = make_entity(1, kind="human", pos=(0.0, 0.0))
body = dataclasses.replace(body, identity=dataclasses.replace(body.identity, learned_skills=frozenset(["power_strike", "HEAVY_STRIKE", "fireball"])))
print([blow.skill.id if blow.skill else None for blow in known_blows(body)])
"""
    assert set(_across_seeds(code).values()) == {"[None, 'HEAVY_STRIKE', 'fireball', 'power_strike']"}


def test_more_damage_still_wins_over_a_lower_id():
    from src.content.skills import skill_row
    from src.engine.blow_choice import Blow, hardest_blow

    weaker = Blow(skill_row("HEAVY_STRIKE"), 10, 1)
    stronger = Blow(skill_row("fireball"), 30, 1)
    assert hardest_blow([weaker, stronger], dict.fromkeys((weaker.sort, stronger.sort), 4)) is stronger


_CONCERN_MERGE = """
import json
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState
from src.core.strategic import ConcernKind, ConcernState
from src.core.updates import StateUpdate
from src.systems.strategic_systems.intelligence import StrategicIntelligenceSystem
from src.systems.world_systems.routine import RoutineService

actor_id = 42
actor = V2EntityBuilder(actor_id).kind("hero").location(0.0, 0.0).build()
state = AuthoritativeState(seed=123, tick=(10 - (actor_id % 10)) % 10, entities={actor_id: actor})
concerns = [ConcernState(id=f"c{i:02d}", kind=ConcernKind.DANGER, urgency=0.5, created_tick=0) for i in range(12)]
RoutineService.evaluate_biological_needs = staticmethod(lambda *a, **k: list(concerns))
update = StrategicIntelligenceSystem.evaluate_all_concerns(state, StateUpdate())
print(json.dumps([c.id for c in update.entity_updates[actor_id].strategic.concerns_add_or_update]))
"""


def test_equal_urgency_concern_merge_is_ordered_by_id_at_every_seed():
    orders = _across_seeds(_CONCERN_MERGE)
    assert len(set(orders.values())) == 1, orders
    merged = json.loads(orders["0"])
    assert merged == sorted(merged) and len(merged) >= 12


def test_positive_control_the_set_merge_order_of_equal_urgency_concerns_flips_with_the_seed():
    code = """
import json
from src.core.strategic import ConcernKind, ConcernState
cs = [ConcernState(id=f"c{i:02d}", kind=ConcernKind.DANGER, urgency=0.5, created_tick=0) for i in range(12)]
print(json.dumps([c.id for c in list(set(cs))]))
"""
    assert len(set(_across_seeds(code).values())) > 1, "no seed flips the old set-order shape"


def test_update_merges_return_sorted_lists():
    from src.core.updates import IdentityUpdate

    a = IdentityUpdate(learned_skills=["z_skill", "b_skill"], traits_add=["t2"], traits_remove=["r2"])
    b = IdentityUpdate(learned_skills=["a_skill", "b_skill"], traits_add=["t1"], traits_remove=["r1"])
    merged = a.merge(b)
    assert merged.learned_skills == ["a_skill", "b_skill", "z_skill"]
    assert merged.traits_add == ["t1", "t2"]
    assert merged.traits_remove == ["r1", "r2"]


def _concern(cid: str, urgency: float):
    from src.core.strategic import ConcernKind, ConcernState

    return ConcernState(id=cid, kind=ConcernKind.DANGER, urgency=urgency, created_tick=0)


def test_enforce_bandwidth_drops_the_higher_id_on_an_urgency_tie_regardless_of_insertion_order():
    """An older, higher-id concern ties a newer, lower-id one at the cap: the higher id goes."""
    from dataclasses import replace

    from src.core.builder import V2EntityBuilder
    from src.systems.strategic_systems.detour import DetourSuggestionSystem

    entity = V2EntityBuilder(7).kind("hero").location(0.0, 0.0).build()
    cap = entity.strategic.profile.max_concerns
    fillers = {f"f{i:02d}": _concern(f"f{i:02d}", 0.9) for i in range(cap - 1)}
    older_high = _concern("z_old", 0.1)
    newer_low = _concern("a_new", 0.1)
    for order in ((older_high, newer_low), (newer_low, older_high)):
        concerns = {**fillers, **{c.id: c for c in order}}
        e = replace(entity, strategic=replace(entity.strategic, concerns=concerns))
        assert DetourSuggestionSystem.enforce_bandwidth(e, 0).concerns_remove == ["z_old"]


def test_capacity_trim_drops_the_higher_id_on_an_urgency_tie():
    from src.strategy.capacity import CapacityService

    data = {"z_old": _concern("z_old", 0.1), "a_new": _concern("a_new", 0.1), "m": _concern("m", 0.9)}
    ordered = dict(sorted(data.items(), key=lambda kv: kv[0], reverse=True))
    assert CapacityService.trim_dict(ordered, 2, lambda c: c.urgency) == ["z_old"]


def _capacity_run(phase_cls, first: str, second: str) -> list[str]:
    """Run the capacity phase on an entity at the concern cap, with a urgency tie at the boundary stored in the given order."""
    from dataclasses import replace

    from src.core.builder import V2EntityBuilder
    from src.core.state import AuthoritativeState
    from src.core.updates import EntityUpdate, StateUpdate, StrategicUpdate

    entity = V2EntityBuilder(7).kind("hero").location(0.0, 0.0).build()
    cap = entity.strategic.profile.max_concerns
    stored = {f"f{i:02d}": _concern(f"f{i:02d}", 0.9) for i in range(cap - 2)}
    stored[first] = _concern(first, 0.1)
    stored[second] = _concern(second, 0.1)
    entity = replace(entity, strategic=replace(entity.strategic, concerns=stored))
    state = AuthoritativeState(seed=1, tick=1, entities={7: entity})
    update = StateUpdate(entity_updates={7: EntityUpdate(entity_id=7, strategic=StrategicUpdate(concerns_add_or_update=[_concern("n_new", 0.9)]))})
    out = phase_cls.enforce(state, update)
    return list(out.entity_updates[7].strategic.concerns_remove)


@pytest.mark.parametrize("first, second", [("a_old", "z_new"), ("z_old", "a_new")])
def test_capacity_phase_drops_the_higher_id_of_an_urgency_tie_whatever_the_insertion_order(first, second):
    from src.engine.pipeline_phases.capacity_enforcement import CapacityEnforcementPhase

    removed = _capacity_run(CapacityEnforcementPhase, first, second)
    assert removed == [max(first, second)], removed
