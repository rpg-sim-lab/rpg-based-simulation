"""Through the real kernel, default flags: in a long duel of a human and a goblin every plain blow of a body does the same damage, although the two grow familiar
(TCK-20261229-THE-BODY-BEING-STRUCK-LENDS-NO-ALLY-BONUS).

Each body holds its blow. Control: a familiar friend beside the striker makes its blow stronger."""
import dataclasses

import pytest

from src.core.models.social import SocialBond
from tests.helpers.entities import make_entity, make_state, with_social
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

SEED = 42
FLAGS = {"no_frame_pacing": True, "no_replay": True}
HUMAN, GOBLIN, FRIEND = 1, 2, 3
KINDS = {HUMAN: ("human", "town_council"), GOBLIN: ("goblin", "goblin_warband")}
FOE = {HUMAN: GOBLIN, GOBLIN: HUMAN}
TICKS = 600


def _body(eid, x, kind, faction, *, fights=None, readiness=100):
    body = make_entity(eid, kind=kind, pos=(float(x), 10.0), hp=3000, max_hp=3000, atk=20, def_stat=5, readiness=readiness, attack_range=1,
                       properties={"faction_id": faction})
    body = dataclasses.replace(body, stamina=dataclasses.replace(body.stamina, current=5000.0, max_stamina=5000.0))
    if fights is None:
        return body
    return dataclasses.replace(body, task=dataclasses.replace(body.task, work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": fights}))


def _duellists():
    return [_body(HUMAN, 10, *KINDS[HUMAN], fights=GOBLIN), _body(GOBLIN, 11, *KINDS[GOBLIN], fights=HUMAN)]


def _hits(state):
    return {struck: (state.entities[struck].combat.last_hit_tick, state.entities[struck].combat.last_hit_damage) for struck in FOE}


def _blows(run):
    """The damage of each blow, by striker."""
    blows, seen = {HUMAN: [], GOBLIN: []}, {}
    for hits in run.trace:
        for struck, (tick, damage) in hits.items():
            if tick is not None and seen.get(struck) != tick:
                seen[struck] = tick
                blows[FOE[struck]].append(damage)
    return blows


def _run(bodies, ticks, until=None):
    return run_scenario(make_state(entities=bodies, tick=5, seed=SEED, world_time=1200), ticks=ticks, seed=SEED, flags=FLAGS, trace=_hits,
                        observe=lambda final: final, until=until)


def test_every_blow_of_a_long_duel_does_the_same_damage():
    run = _run(_duellists(), TICKS)
    blows, final = _blows(run), run.observed
    print(f"DUEL blows={blows}")
    for striker, foe in FOE.items():
        assert final.entities[striker].social.bonds[foe].familiarity > 0.5, "the duel must be long enough for the two to grow familiar"
        assert len(blows[striker]) >= 15, blows
        assert len(set(blows[striker])) == 1, blows


@pytest.mark.parametrize("striker", sorted(KINDS))
def test_a_familiar_friend_beside_the_striker_still_lends(striker):
    foe = FOE[striker]
    x = {HUMAN: 9, GOBLIN: 12}[striker]

    def first_blow(with_friend):
        bodies = _duellists()
        if with_friend:
            bodies = [with_social(b, bonds={FRIEND: SocialBond(target_id=FRIEND, familiarity=0.8)}) if b.id == striker else b for b in bodies]
            bodies.append(_body(FRIEND, x, *KINDS[striker], readiness=0))
        run = _run(bodies, 30, until=lambda state: state.entities[foe].combat.last_hit_tick is not None)
        return _blows(run)[striker]

    alone, beside = first_blow(False), first_blow(True)
    print(f"FRIEND striker={striker} alone={alone} beside={beside}")
    assert len(alone) == 1 and len(beside) == 1 and beside[0] > alone[0], (alone, beside)
