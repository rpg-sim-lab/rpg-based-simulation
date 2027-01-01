"""Through the real kernel, default flags: a skill lands again and again in a long fight, not only as the first blow (TCK-20261229-A-BODY-PICKS-THE-BLOW-THAT-HURTS-THIS-ENEMY-MOST).

Two kinds of attacker, a human hero and an orc given Power Strike, each against a sturdy enemy that does not end the fight inside the run. Nothing forces a blow: the attacker's own decision picks
each one. Control: the same body without the skill strikes as often and never lands one."""
import dataclasses
import pickle

import pytest

from src.core.enums import ReasonCode
from src.engine.power_judgement import judge_power
from tests.helpers.entities import make_entity, make_state
from tests.helpers.scenario import run_scenario
from tests.helpers.swing import one_tick_swings

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]


@pytest.fixture(scope="module", autouse=True)
def _swings_land_at_once():
    """The scenes ask which blow is picked and when a skill has rested, not how long a swing takes."""
    with one_tick_swings():
        yield


SEED = 42
FLAGS = {"no_frame_pacing": True, "no_replay": True}
ATTACKER, TARGET = 1, 2
TICKS = 180
REST = 60
SKILL = "power_strike"
# attacker: (kind, faction, archetype, atk, def); target: (kind, faction, archetype)
ATTACKERS = {"orc brute": ("orc", "orc_clan", "orc_brute", 18, 5), "human": ("human", "town_council", "adventurer_hero", 12, 4)}
TARGETS = {"orc brute": ("human", "town_council", "village_worker"), "human": ("goblin", "goblin_warband", "goblin_raider")}


def _body(i, x, kind, faction, archetype, hp, atk, def_stat):
    return make_entity(i, kind=kind, pos=(float(x), 0.0), hp=hp, max_hp=hp, atk=atk, def_stat=def_stat, readiness=100, attack_range=1,
                       properties={"faction_id": faction, "archetype_id": archetype})


def _world(name, skills):
    kind, faction, archetype, atk, def_stat = ATTACKERS[name]
    attacker = _body(ATTACKER, 0, kind, faction, archetype, 600, atk, def_stat)
    attacker = dataclasses.replace(attacker, identity=dataclasses.replace(attacker.identity, learned_skills=frozenset(skills)))
    state = make_state(entities=[attacker, _body(TARGET, 1, *TARGETS[name], 500, 10, 4)], tick=1, seed=SEED, world_time=1200)
    assert judge_power(state.entities[ATTACKER], state.entities[TARGET], state).can_overcome, "the attacker must judge it can beat the target, or it never starts the fight"
    return state


def _seen(state):
    """The tick, the attacker's rest ticks, the target's last hit and why the attacker's task failed, if it did."""
    attacker, target = state.entities[ATTACKER], state.entities[TARGET].combat
    return state.tick, dict(attacker.identity.cooldowns), target.last_hit_tick, target.last_hit_attackers, attacker.task.payload.get("reason")


def _fight(name, skills):
    """The attacker's landed blows as (tick, the skill struck with or None), and the refusal words seen on its task."""
    run = run_scenario(_world(name, skills), ticks=TICKS, seed=SEED, flags=FLAGS, trace=_seen, observe=lambda final: final.entities[TARGET].combat)
    blows, reasons, seen, rests = [], [], None, {}
    for tick, cooldowns, hit_tick, attackers, reason in run.trace:
        used = [skill for skill, ready in sorted(cooldowns.items()) if ready > rests.get(skill, 0)]
        rests = cooldowns
        reasons.append(reason)
        if hit_tick != seen and ATTACKER in attackers:
            seen = hit_tick
            blows.append((hit_tick, used[0] if used else None))
    assert run.observed.alive, "the scene needs a target that lasts the whole run"
    print(f"BLOWS attacker={name!r} skills={sorted(skills)} blows={blows}")
    return blows, reasons


@pytest.mark.parametrize("name", sorted(ATTACKERS))
def test_a_skill_lands_again_and_again_and_never_before_it_has_rested(name):
    blows, reasons = _fight(name, {SKILL})
    skill_ticks = [tick for tick, skill in blows if skill == SKILL]
    gaps = [later - earlier for earlier, later in zip(skill_ticks, skill_ticks[1:])]
    assert 13 <= len(blows) <= 19, blows
    assert blows[0][1] == SKILL and len(skill_ticks) >= 3, blows
    assert all(REST <= gap <= REST + 15 for gap in gaps), gaps  # about every sixth blow, never early
    assert ReasonCode.SKILL_ON_COOLDOWN.value not in reasons

    plain, _ = _fight(name, set())  # control: the same body without the skill
    assert not any(skill for _tick, skill in plain)
    assert len(plain) == len(blows)


@pytest.mark.parametrize("name", sorted(ATTACKERS))
def test_two_skills_both_land_and_plain_blows_stay_most_of_the_fight(name):
    blows, reasons = _fight(name, {SKILL, "HEAVY_STRIKE"})
    used = [skill for _tick, skill in blows]
    assert used.count(SKILL) >= 2 and used.count("HEAVY_STRIKE") >= 2, blows
    assert used.count(None) > len(used) / 2, blows
    assert ReasonCode.SKILL_ON_COOLDOWN.value not in reasons


def _holds_a_skill(state):
    payload = state.entities[ATTACKER].task.payload
    return state.tick > REST / 2 and payload.get("action") == "SKILL" and payload.get("reason") == ReasonCode.INSUFFICIENT_READINESS.value


def test_a_save_and_load_in_the_middle_of_a_held_skill_changes_nothing():
    stopped = run_scenario(_world("human", {SKILL}), ticks=TICKS, seed=SEED, flags=FLAGS, until=_holds_a_skill, observe=_holds_a_skill)
    assert stopped.observed, "the scene needs a held skill"
    loaded = pickle.loads(pickle.dumps(stopped.final_state))

    def _rest_of_the_fight(state):
        return run_scenario(state, ticks=30, seed=SEED, flags=FLAGS, observe=lambda final: final.entities[ATTACKER].identity.cooldowns.get(SKILL, 0))

    unbroken, broken = _rest_of_the_fight(stopped.final_state), _rest_of_the_fight(loaded)
    assert unbroken.observed > stopped.final_state.entities[ATTACKER].identity.cooldowns.get(SKILL, 0), "the held skill must land"
    assert broken.final_hash == unbroken.final_hash


@pytest.mark.parametrize("name", sorted(ATTACKERS))
def test_stamina_lost_during_a_held_skill_costs_one_refusal_and_then_the_body_strikes_plainly(name):
    held = run_scenario(_world(name, {SKILL}), ticks=TICKS, seed=SEED, flags=FLAGS, until=_holds_a_skill, observe=_holds_a_skill)
    assert held.observed, "the scene needs a held skill"
    body = held.final_state.entities[ATTACKER]
    spent = dataclasses.replace(body, stamina=dataclasses.replace(body.stamina, current=0.0, max_stamina=5.0))  # it can never pay for the skill again

    def _after(attacker):
        """The rest ticks of the skill, the tick of the last landed blow, and how often a refusal for stamina began."""
        state = dataclasses.replace(held.final_state, entities={**held.final_state.entities, ATTACKER: attacker})
        run = run_scenario(state, ticks=40, seed=SEED, flags=FLAGS, trace=_seen, observe=lambda final: final.entities[TARGET].combat.last_hit_tick)
        reasons = [reason for *_rest, reason in run.trace]
        refused = [reason == ReasonCode.ACTION_EXHAUSTION.value for reason in reasons]
        return run.final_state.entities[ATTACKER].identity.cooldowns.get(SKILL, 0), run.observed, sum(now and not before for before, now in zip([False, *refused], refused))

    rested_until, last_hit, refusals = _after(spent)
    assert refusals == 1
    assert rested_until == body.identity.cooldowns.get(SKILL, 0), "the skill never landed"
    assert last_hit > held.final_state.tick + 20, "plain blows go on"
    control_rest, _hit, control_refusals = _after(body)  # control: the same moment with its stamina kept
    assert control_rest > rested_until and control_refusals == 0
