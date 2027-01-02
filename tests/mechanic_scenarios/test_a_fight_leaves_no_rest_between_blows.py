"""TCK-20261229-WORK-COSTS-STAMINA, through the real kernel with default flags: no stamina comes back between two blows, and it does again after the fight. Two bodies stand
and fight; neither can die. Control: the named value of the blow settings set to ``returns``."""
from dataclasses import replace

import pytest

from src.content.blow_settings import blow_settings, full_readiness
from src.core.state import TaskComponent
from tests.helpers.changed_blow_data import BLOW_FILE, warm_changed_content
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

SHORT, LONG, AFTER = 60, 400, 100
PAIRS = {"human and goblin": (("human", "town_council", "adventurer_hero"), ("goblin", "goblin_warband", "goblin_raider")),
         "orc and human": (("orc", "orc_clan", "orc_brute"), ("human", "town_council", "village_worker"))}


def _bodies(pair):
    return [make_entity(eid, kind=kind, pos=(float(eid - 1), 0.0), hp=100000, max_hp=100000, atk=12, def_stat=4, readiness=100, attack_range=1,
                        properties={"faction_id": faction, "archetype_id": archetype})
            for eid, (kind, faction, archetype) in enumerate(PAIRS[pair], start=1)]


def _fight(pair, ticks):
    """The run, its trace being (bar, stamina) of both bodies after every tick."""
    def row(state):
        return {eid: (body.combat.readiness, body.stamina.current) for eid, body in state.entities.items()}

    return run_scenario(make_state(entities=_bodies(pair), tick=1, seed=42, world_time=1200), ticks=ticks, observe=row, trace=row)


def _rose_with_a_short_bar(run):
    """(tick, body) where stamina rose although the bar was short before the tick."""
    return [(n, eid) for n, (before, after) in enumerate(zip(run.trace, run.trace[1:]), start=2)
            for eid in before if before[eid][0] < full_readiness() and after[eid][1] > before[eid][1]]


@pytest.mark.parametrize("pair", PAIRS)
def test_no_stamina_comes_back_between_blows_and_all_of_it_after_the_fight(pair, monkeypatch, tmp_path):
    fought = _fight(pair, SHORT)

    assert _rose_with_a_short_bar(fought) == []
    for eid, (_bar, stamina) in fought.observed.items():
        assert stamina <= 100.0 - 3 * blow_settings().blow_stamina_cost, (eid, stamina)

    for eid, body in fought.final_state.entities.items():  # the fight is over: the other body is gone
        alone = replace(fought.final_state, entities={eid: replace(body, action=None, task=TaskComponent())})
        rested = run_scenario(alone, ticks=AFTER, observe=lambda state, who=eid: state.entities[who].stamina)
        assert rested.observed.current >= rested.observed.max_stamina - 1.0, (eid, rested.observed.current)

    warm_changed_content(monkeypatch, tmp_path, BLOW_FILE, lambda record: record.update(stamina_between_blows="returns"))
    control = _fight(pair, SHORT)
    assert _rose_with_a_short_bar(control)
    for eid, (_bar, stamina) in control.observed.items():
        assert stamina > fought.observed[eid][1], (eid, stamina, fought.observed[eid][1])


@pytest.mark.parametrize("pair", PAIRS)
def test_a_long_fight_leaves_both_bodies_out_of_breath_and_a_short_one_does_not(pair):
    short, long = _fight(pair, SHORT), _fight(pair, LONG)

    for eid in (1, 2):
        assert min(row[eid][1] for row in long.trace) < 10.0, eid
        assert min(row[eid][1] for row in short.trace) >= 10.0, eid


@pytest.mark.parametrize("pair", PAIRS)
def test_a_body_whose_bar_is_empty_and_that_never_struck_gets_its_stamina_back(pair):
    body = _bodies(pair)[0]
    body = replace(body, combat=replace(body.combat, readiness=0.0), stamina=replace(body.stamina, current=50.0))  # as after a meal or a change of gear

    run = run_scenario(make_state(entities=[body], tick=1, seed=42, world_time=1200), ticks=AFTER, observe=lambda state: state.entities[1].stamina)

    assert run.observed.current >= run.observed.max_stamina - 1.0
