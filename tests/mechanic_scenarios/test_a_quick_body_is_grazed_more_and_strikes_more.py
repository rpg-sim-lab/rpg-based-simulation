"""Through the real kernel, default flags: a quick body is grazed more often and strikes more often (TCK-20261228-A-BLOW-MAY-ONLY-GRAZE-AND-AGILITY-GETS-A-USE).

A goblin of agility 15 and an orc of agility 5, each beside an ordinary human of equal strength. Walls stand on their other sides, so neither leaves, and health is so high
that nobody dies. The same number of ticks runs over seeds set far apart (neighbouring seeds share draws), and the counts are read from the fight marks of the review record.
Control: the goblin at agility 5, where the two fights differ by no more than a wide bound."""
import json

import pytest

from src.content.attribute_uses import attribute_uses
from src.content.blow_settings import graze_rule, readiness_gain
from src.content.common_knowledge_seed import default_self_model
from src.core.builder import V2EntityBuilder
from src.core.state import PersonalityComponent, RegionState
from src.engine.apply import ApplyPath
from src.observability.review_record import ReviewRecord, load_review_settings
from tests.helpers.clock import DAY_WORLD_TIME
from tests.helpers.entities import make_state
from tests.helpers.scenario import run_scenario

pytestmark = [pytest.mark.domain("combat"), pytest.mark.level("scenario")]

SEEDS = (1_000, 21_000, 41_000, 61_000, 81_000)
TICKS = 400
FLAGS = {"no_frame_pacing": True, "no_replay": True}
HUMAN, FIGHTER = 1, 2
HEALTH = 1_000_000
GOBLIN = ("goblin", "goblin_warband", "goblin_raider")
ORC = ("orc", "orc_clan", "orc_brute")
PERSON = ("human", "town_council", "village_worker")
WALLS = {tile: "WALL" for tile in ((9, 10), (10, 9), (10, 11), (12, 10), (11, 9), (11, 11))}  # the human stands at (10, 10), the fighter at (11, 10)


def _body(eid, x, who, agility):
    kind, faction, archetype = who
    return (V2EntityBuilder(eid).kind(kind).location(float(x), 10.0)
            .identity(personality=PersonalityComponent(bravery=0.5), properties={"faction_id": faction, "archetype_id": archetype})
            .attributes(strength=5, agility=agility)
            .lifecycle(active=True)
            .stamina(current=100_000.0, max_stamina=100_000.0)
            .combat(hp=HEALTH, max_hp=HEALTH, atk=10, def_stat=5, attack_range=1, readiness=100.0)
            .spawn_combat_stats_are_final(attribute_uses(), None, readiness_gain, graze_rule)
            .replace_self_model(default_self_model())
            .build())


def _fight(monkeypatch, tmp_path, name, who, agility, seed):
    """The review record's fight marks of one run, as (tick, attacker, victim, grazes)."""
    state = make_state(entities=[_body(HUMAN, 10, PERSON, 5), _body(FIGHTER, 11, who, agility)], tick=1, seed=seed, world_time=DAY_WORLD_TIME, terrain=WALLS,
                       regions={"field": RegionState(id="field", name="Field", bounds=(0, 0, 60, 60), hazard_level=0.0)})
    tmp_path.mkdir(exist_ok=True)
    record = ReviewRecord(str(tmp_path), f"{name}-{agility}-{seed}", load_review_settings())
    original = ApplyPath.apply_generation

    def apply_generation(prior, refined, *args, **kwargs):
        after = original(prior, refined, *args, **kwargs)
        record.observe(prior, after, refined)
        return after

    with monkeypatch.context() as patch:
        patch.setattr(ApplyPath, "apply_generation", staticmethod(apply_generation))
        run_scenario(state, ticks=TICKS, seed=seed, flags=FLAGS, observe=lambda final: None)
    record.close()
    with open(record.file.path, encoding="utf-8") as rows:
        return [(row["t"], row["attacker"], row["victim"], row.get("grazed", 0))
                for row in map(json.loads, rows) if row["type"] == "mark" and row["kind"] == "fight"]


def _counts(monkeypatch, tmp_path, name, who, agility):
    """(grazes of blows on the fighter, blows the fighter struck), summed over the seeds."""
    grazed = struck = 0
    for seed in SEEDS:
        marks = _fight(monkeypatch, tmp_path, name, who, agility, seed)
        grazed += sum(grazes for _, _, victim, grazes in marks if victim == FIGHTER)
        struck += sum(1 for _, attacker, _, _ in marks if attacker == FIGHTER)
    print(f"FIGHT fighter={name} agility={agility} grazed={grazed} struck={struck}")
    assert struck > 20 * len(SEEDS), "the scene needs a fight that goes on"
    return grazed, struck


@pytest.mark.parametrize(("agility", "quick"), [(15, True), (5, False)], ids=["quick goblin", "control: both ordinary"])
def test_a_quick_goblin_against_an_ordinary_orc(monkeypatch, tmp_path, agility, quick):
    goblin_grazed, goblin_struck = _counts(monkeypatch, tmp_path, "goblin", GOBLIN, agility)
    orc_grazed, orc_struck = _counts(monkeypatch, tmp_path, "orc", ORC, 5)

    if quick:
        assert goblin_grazed > orc_grazed + 8
        assert goblin_struck > orc_struck * 1.05
    else:
        assert abs(goblin_grazed - orc_grazed) <= 8
        assert abs(goblin_struck - orc_struck) <= orc_struck * 0.05


def test_the_same_seed_gives_the_same_blows_and_grazes(monkeypatch, tmp_path):
    first = _fight(monkeypatch, tmp_path / "first", "goblin", GOBLIN, 15, SEEDS[0])
    second = _fight(monkeypatch, tmp_path / "second", "goblin", GOBLIN, 15, SEEDS[0])

    assert first == second
    assert any(grazes for _, _, _, grazes in first), "the scene needs a graze"
