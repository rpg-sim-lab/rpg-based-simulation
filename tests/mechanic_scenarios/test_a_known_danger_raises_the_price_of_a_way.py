"""A body weighs the danger it knows of before it sets out: a curious one stays, a starving one still goes.
(TCK-20261222-A-NEED-WALK-WEIGHS-A-KNOWN-DANGER-ON-ITS-ROUTE)

The staging is that of the visit scenes: the subject alone on calm land. The enemy stands inside a ring of blocked tiles, so it stays where it was put, three tiles
beside the straight way to the place and in sight from the start."""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace

import pytest

from src.ai.goals import land_price
from src.ai.goals.base import GoalScore
from src.core.state import InventoryComponent, TaskComponent
from src.core.strategic import GoalKind
from src.engine.danger_cost import priced_dangers
from tests.helpers.scenario import run_scenario, run_with_control
from tests.helpers.staging import at, pick_body, stage, with_needs
from tests.mechanic_scenarios.test_a_body_sets_out_for_a_place_it_knows import (
    SEED,
    _alone,
    _compiled,
    _errands,
    _knowing,
    _remembered,
    _sites,
    _standing,
    _subject_and_profile,
    _trace,
)

pytestmark = [pytest.mark.domain("strategy"), pytest.mark.level("scenario")]

ALONG, ASIDE = 6, 3
TICKS = 200
STARVING = 96.0


def _spot():
    x, y = _sites()[0]
    return (x + ALONG, y + ASIDE)


def _mighty(body_id: int):
    """The walker with far more health and attack, so a higher power band than the foe's."""
    def apply(state):
        body = state.entities[body_id]
        combat = replace(body.combat, hp=body.combat.max_hp * 10, max_hp=body.combat.max_hp * 10, atk=body.combat.atk * 10)
        return replace(state, entities={**state.entities, body_id: replace(body, combat=combat)})

    return apply


def _enemy(species: str):
    """One body of ``species`` on the spot beside the way, rested and fed, walled in."""
    def apply(state):
        foe = _compiled().entities[pick_body(_compiled(), species=species)]
        x, y = _spot()
        foe = replace(foe, identity=replace(foe.identity, group_id=None), inventory=InventoryComponent(), task=TaskComponent(),
                      biological=replace(foe.biological, hunger=0.0, sleep_debt=0.0),
                      navigation=replace(foe.navigation, target=None, home_position=(x, y), leash_radius=0))
        ring = {(int(x) + dx, int(y) + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy}
        state = replace(state, entities={**state.entities, foe.id: foe}, blocked_tiles=set(state.blocked_tiles) | ring)
        return at(foe.id, (x, y))(state)

    return apply


def _scene(kind: str, enemy: str | None, *, mighty: bool = False, **needs: float):
    body_id, profile = (pick_body(_compiled(), species="goblin"), None) if kind == "goblin" else _subject_and_profile(kind)
    place = _remembered(1)
    steps = [_alone(body_id, profile=profile), _standing(1), _knowing(body_id, place)]
    if needs:
        steps.append(with_needs(body_id, **needs))
    if enemy:
        steps.append(_enemy(enemy))
    if mighty:
        steps.append(_mighty(body_id))
    return body_id, place, stage(*steps)


def _went(run, place) -> bool:
    return any(target == place.place_id for _, errands, _ in run.trace for target, _ in errands)


@pytest.mark.parametrize("walker, enemy", [("merchant", "goblin"), ("merchant", "wolf")])
def test_a_curious_body_does_not_set_out_past_a_known_enemy_and_without_one_it_does(walker, enemy):
    body_id, place, with_enemy = _scene(walker, enemy)
    _, _, without = _scene(walker, None)

    def check_setup(state, arm):
        seen = [d.perceived for d in priced_dangers(state.entities[body_id], state)]
        assert seen == ([True] if arm == "treatment" else []), seen
        return True

    result = run_with_control(_compiled, ticks=TICKS, seed=SEED, check_setup=check_setup, trace=_trace(body_id), observe=lambda s: s.entities[body_id],
                              stage_treatment=with_enemy, stage_control=without)

    assert _went(result.control, place), _errands(result.control.observed)
    assert not _went(result.treatment, place), _errands(result.treatment.observed)


@pytest.mark.parametrize("walker, enemy, mighty, price", [
    ("merchant", "goblin", False, 40.0), ("merchant", "wolf", False, 80.0), ("merchant", "goblin", True, 8.0), ("goblin", "wolf", False, 80.0)])
def test_the_price_follows_the_strength_of_the_foe(walker, enemy, mighty, price):
    body_id, place, steps = _scene(walker, enemy, mighty=mighty)
    state = steps(_compiled())
    score = GoalScore(kind=GoalKind.CURIOSITY, utility=90.0, target_id=place.place_id, target_pos=place.position)
    body = state.entities[body_id]

    priced = land_price.price_land(body, state, [score])[0]
    control = land_price.price_land(body, _scene(walker, None)[2](_compiled()), [score])[0]

    assert (priced.danger_price, priced.land_price, priced.utility) == (pytest.approx(price), 0.0, pytest.approx(90.0 - price))
    assert (control.danger_price, control.utility) == (0.0, 90.0)


@pytest.mark.parametrize("enemy", ["goblin", "wolf"])
def test_a_starving_body_past_a_known_enemy_is_still_offered_its_way_at_the_winner_floor_or_more(enemy):
    body_id, place, steps = _scene("merchant", enemy, hunger=STARVING)
    state = steps(_compiled())
    body = state.entities[body_id]
    weak = GoalScore(kind=GoalKind.HUNGER, utility=30.0, target_id=place.place_id, target_pos=place.position)
    fed = replace(body, biological=replace(body.biological, hunger=0.0))

    assert land_price.price_land(body, state, [weak])[0].utility == 20.0
    assert land_price.price_land(fed, state, [weak])[0].utility == 0.0, "control: not past the line, the same way is priced to nothing"


def _path(body_id: int):
    return lambda state: (state.entities[body_id].navigation.position, state.entities[body_id].biological.hunger)


@contextmanager
def _danger_not_priced():
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(land_price, "priced_dangers", lambda *_: ())
        yield


def test_with_no_known_danger_the_run_is_the_same_bit_for_bit():
    body_id, place, steps = _scene("merchant", None)

    result = run_with_control(_compiled, ticks=TICKS, seed=SEED, check_setup=lambda s, arm: priced_dangers(s.entities[body_id], s) == (),
                              trace=_trace(body_id), observe=lambda s: s, stage_treatment=steps, control_rule_off=_danger_not_priced)

    assert _went(result.treatment, place)
    assert result.treatment.final_hash == result.control.final_hash


def test_a_starving_body_goes_to_its_food_past_the_enemy():
    """The only way to food passes the goblin: no freeze, no starving by refusal."""
    body_id, profile = _subject_and_profile("merchant")
    steps = stage(_alone(body_id, profile=profile), _standing(1), _knowing(body_id, _remembered(1)),with_needs(body_id, hunger=STARVING), _enemy("goblin"))
    start = _sites()[0]

    run = run_scenario(steps(_compiled()), ticks=TICKS, seed=SEED, observe=lambda s: s.entities[body_id], trace=_path(body_id))

    farthest = max(abs(p[0] - start[0]) + abs(p[1] - start[1]) for p, _ in run.trace)
    assert farthest > ALONG, [p for p, _ in run.trace[::20]]
