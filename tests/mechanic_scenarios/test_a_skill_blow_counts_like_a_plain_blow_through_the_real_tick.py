"""Through the real kernel, default flags: a skill blow counts for everything a plain blow counts for (TCK-20261201-A-SKILL-KILL-DOES-NOT-ADVANCE-A-HUNT).

Each body holds its blow, so the tick runs it. Two kinds of attacker: a hero and an orc given the skill. Each rule has its control: the same scene with a plain blow."""
import json

import pytest

from src.core.builder import V2EntityBuilder
from src.core.creature_cards import card_of
from src.core.enums import Faction
from src.core.models.quests import QuestKind, QuestState, QuestStatus
from src.core.movement_modes import MovementMode
from src.core.state import AuthoritativeState
from src.core.strategic import ProjectKind, ProjectStatus
from src.domains.world_emergence.schema import WorldEventCategory
from src.engine.apply import ApplyPath
from src.observability.review_record import ReviewRecord, load_review_settings
from tests.helpers.scenario import body_events, run_scenario
from tests.helpers.swing import one_tick_swings

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]


@pytest.fixture(scope="module", autouse=True)
def _swings_land_at_once():
    """The scenes ask what a landed blow counts for, not how long its swing takes."""
    with one_tick_swings():
        yield


SEED = 42
FLAGS = {"no_frame_pacing": True, "no_replay": True}
SKILL_ID = "power_strike"
A, A2, V = 1, 2, 10
# attacker kind: (faction, victim kind, victim faction)
SIDES = {"hero": (Faction.HERO_GUILD, "goblin", Faction.MONSTER_HORDE), "orc": (Faction.MONSTER_HORDE, "human", Faction.HERO_GUILD)}
BLOWS = ("plain", "skill")


def _payload(blow):
    return {"action": "ATTACK", "target_id": V} if blow == "plain" else {"action": "SKILL", "skill_id": SKILL_ID, "target_id": V}


def _attacker(kind, blow, *, eid=A, x=10.0, quarry=None, group=None, cooldown=0):
    faction, victim_kind, _ = SIDES[kind]
    b = (V2EntityBuilder(eid).kind(kind).location(x, 10.0).identity(faction=faction, learned_skills={SKILL_ID}, group_id=group, cooldowns={SKILL_ID: cooldown} if cooldown else {})
         .combat(hp=500, max_hp=500, atk=10, def_stat=5, readiness=100.0, attack_range=1).lifecycle(active=True).stamina(current=50.0)
         .task(work_kind="ENTITY_ACT", payload=_payload(blow)))
    quest = QuestState(id="hunt", kind=ProjectKind.QUEST, status=ProjectStatus.ACTIVE, created_tick=0, quest_kind=QuestKind.HUNT, quest_status=QuestStatus.ACTIVE,
                       goal_value=100.0, current_value=0.0, name="hunt", metadata={"target_kind": quarry or victim_kind})
    return b.strategic(projects={"hunt": quest}).build()


def _victim(kind, *, hp, x=11.0, group=None):
    _, victim_kind, faction = SIDES[kind]
    return (V2EntityBuilder(V).kind(victim_kind).location(x, 10.0).identity(faction=faction, group_id=group)
            .combat(hp=hp, max_hp=hp, atk=1, def_stat=0, readiness=0.0, attack_range=1).lifecycle(active=True).build())


def _run(*bodies):
    state = AuthoritativeState(tick=5, seed=SEED, entities={b.id: b for b in bodies})
    return run_scenario(state, ticks=1, seed=SEED, flags=FLAGS, observe=lambda final: final).final_state


def _down(state):
    return V not in state.entities or not state.entities[V].combat.alive


def _hunted(state, eid=A):
    return state.entities[eid].strategic.projects["hunt"].current_value


@pytest.mark.parametrize("blow", BLOWS)
@pytest.mark.parametrize("kind", sorted(SIDES))
def test_a_kill_advances_the_hunt_by_exactly_one(kind, blow):
    after = _run(_attacker(kind, blow), _victim(kind, hp=1))
    assert _down(after), "the scene needs a kill"
    assert _hunted(after) == 1.0


@pytest.mark.parametrize("blow", BLOWS)
@pytest.mark.parametrize("kind", sorted(SIDES))
def test_the_victim_counts_one_defeat_by_its_killer_and_holds_a_grudge(kind, blow):
    killed, hurt = _run(_attacker(kind, blow), _victim(kind, hp=1)), _run(_attacker(kind, blow), _victim(kind, hp=1000))
    assert _down(killed) and not _down(hurt), "the scene needs a kill, and a hit that is survived"
    assert card_of(killed.entities[V].social, A).defeats == 1
    assert card_of(hurt.entities[V].social, A).defeats == 0
    assert card_of(hurt.entities[V].social, A).grudge > 0


@pytest.mark.parametrize("blow", BLOWS)
@pytest.mark.parametrize("kind", sorted(SIDES))
def test_a_kill_of_another_kind_advances_no_hunt(kind, blow):
    after = _run(_attacker(kind, blow, quarry="wolf"), _victim(kind, hp=1))
    assert _down(after), "the scene needs a kill"
    assert _hunted(after) == 0.0


@pytest.mark.parametrize("blow", BLOWS)
@pytest.mark.parametrize("kind", sorted(SIDES))
def test_a_survived_hit_leaves_one_combat_loss_event(kind, blow):
    after = _run(_attacker(kind, blow), _victim(kind, hp=1000))
    assert after.entities[V].combat.hp < 1000, "the scene needs a landed hit"
    assert len(body_events(after, V, WorldEventCategory.COMBAT_LOSS)) == 1


@pytest.mark.parametrize("kind", sorted(SIDES))
def test_a_refused_skill_leaves_no_combat_loss_event(kind):
    after = _run(_attacker(kind, "skill", cooldown=100), _victim(kind, hp=1000))
    assert after.entities[V].combat.hp == 1000, "the scene needs a refused skill"
    assert body_events(after, V, WorldEventCategory.COMBAT_LOSS) == ()


@pytest.mark.parametrize("blow", BLOWS)
@pytest.mark.parametrize("kind", sorted(SIDES))
def test_the_kill_ends_the_task_and_the_killer_holds_its_tile(kind, blow):
    after = _run(_attacker(kind, blow), _victim(kind, hp=1))
    killer = after.entities[A]
    assert _down(after), "the scene needs a kill"
    assert (dict(killer.task.payload), killer.navigation.movement_mode, killer.navigation.position) == ({}, MovementMode.HOLD, (10.0, 10.0))


def _standing(state):
    """What a betrayal writes on the victim. Grudge is left out: it follows the damage, which differs between the two blows."""
    v = state.entities[V]
    social, strategic = v.social, v.strategic
    card = card_of(social, A)
    return (social.betrayal_count, 0.0 if card.trust is None else card.trust, None if card.feeling is None else (card.feeling, card.familiarity, card.role),
            sorted(t.kind for t in strategic.turning_points), sorted(d for d in strategic.directives if d.startswith("directive_avenge")), v.identity.group_id)


@pytest.mark.parametrize("kind", sorted(SIDES))
def test_a_skill_on_a_group_mate_betrays_it_as_a_plain_blow_does(kind):
    plain, skill = [_run(_attacker(kind, blow, group=7), _victim(kind, hp=1000, group=7)) for blow in BLOWS]
    enemy = _run(_attacker(kind, "skill"), _victim(kind, hp=1000))
    assert all(s.entities[V].combat.hp < 1000 for s in (plain, skill, enemy)), "the scene needs landed hits"
    assert _standing(plain)[0] == 1, "the plain blow betrays: the control of the scene"
    assert _standing(skill) == _standing(plain)
    assert (_standing(enemy)[0], _standing(enemy)[3], _standing(enemy)[4]) == (0, [], [])


@pytest.mark.parametrize("blow", BLOWS)
@pytest.mark.parametrize("kind", sorted(SIDES))
def test_a_held_blow_whose_target_is_out_of_reach_ends(kind, blow):
    after = _run(_attacker(kind, blow), _victim(kind, hp=1000, x=16.0))
    assert after.entities[V].combat.hp == 1000, "nothing is struck"
    assert dict(after.entities[A].task.payload) == {}


@pytest.mark.parametrize("blow", BLOWS)
@pytest.mark.parametrize("kind", sorted(SIDES))
def test_a_held_blow_whose_target_is_already_down_ends(kind, blow):
    after = _run(_attacker(kind, "plain"), _attacker(kind, blow, eid=A2, x=12.0), _victim(kind, hp=1))
    assert _down(after), "the first attacker's blow kills"
    second = after.entities[A2]
    assert (dict(second.task.payload), _hunted(after, A2)) == ({}, 0.0)


@pytest.mark.parametrize("blow", BLOWS)
@pytest.mark.parametrize("kind", sorted(SIDES))
def test_the_review_record_names_the_skill_on_the_fight_mark(kind, blow, monkeypatch, tmp_path):
    seen = []
    original = ApplyPath.apply_generation

    def apply_generation(state, refined, *args, **kwargs):
        after = original(state, refined, *args, **kwargs)
        seen.append((state, after, refined))
        return after

    monkeypatch.setattr(ApplyPath, "apply_generation", staticmethod(apply_generation))
    _run(_attacker(kind, blow), _victim(kind, hp=1000))
    record = ReviewRecord(str(tmp_path), "r1", load_review_settings())
    for prior, current, update in seen:
        record.observe(prior, current, update)
    record.close()
    with open(record.file.path, encoding="utf-8") as rows:
        marks = [row for row in map(json.loads, rows) if row["type"] == "mark" and row["kind"] == "fight" and row["attacker"] == A]
    assert len(marks) == 1
    assert marks[0].get("skills") == (None if blow == "plain" else [SKILL_ID])
    assert ("skills" in marks[0]) is (blow == "skill")
