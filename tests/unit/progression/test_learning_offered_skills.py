"""Any body that meets what an offered skill requires learns it: asked at each level-up (TCK-20261227-SKILLS-BY-NATURE-AND-NEED)."""
import dataclasses
import pickle

import pytest

import src.content.common_knowledge_seed as seed
from src.content.progression_settings import progression_settings
from src.content.requirements import LearnerFacts, body_facts, meets
from src.content.settings_schema import BodyRequirement, SkillDefinition
from src.content.skills import Offer, learnable, level_offers
from src.core.birth_gift import BirthGift
from src.core.state import AttributeComponent, AuthoritativeState, PersonalityComponent
from src.core.updates import EntityUpdate, IdentityUpdate, StateUpdate
from src.engine.apply import ApplyPath
from src.engine.evolution import EvolutionSystem
from src.progression.leveling import LevelingService
from tests.helpers.entities import make_entity


class _Proxy:
    """The warmed catalog with some skill rows' requirements changed."""

    def __init__(self, real, requires):
        self._real = real
        self.skills = {key: SkillDefinition(**{**row.model_dump(), "requires": requires[key]}) if key in requires else row for key, row in real.skills.items()}

    def __getattr__(self, name):
        return getattr(self._real, name)


def _use_requirements(monkeypatch, requires):
    proxy = _Proxy(seed.warmed_catalog(), requires)
    monkeypatch.setattr(seed, "_warm_catalog_provider", lambda: proxy)


def _level_up(body, levels=1):
    """The body after ``levels`` level-ups, one at a time, through the evolution phase and the apply path."""
    for tick in range(1, levels + 1):
        state = AuthoritativeState(tick=tick, seed=1, entities={body.id: body})
        xp = LevelingService.get_xp_required(body.identity.evolution_level) - body.identity.evolution_points
        update = StateUpdate(entity_updates={body.id: EntityUpdate(entity_id=body.id, identity=IdentityUpdate(evolution_points_delta=xp))})
        body = ApplyPath.apply_generation(state, EvolutionSystem.evaluate(state, update), tick + 1, tick + 1).entities[body.id]
    return body


def _ordinary(kind, **more):
    """A body neither careful nor bold. The default bravery is 0, the most careful there is, which puts eight of ten points into vitality."""
    return make_entity(1, kind=kind, evolution_level=1, personality=PersonalityComponent(bravery=0.5), **more)


def _no_taste_no_chance(monkeypatch):
    settings = progression_settings()
    plain = dataclasses.replace(settings, level_up_choice=dataclasses.replace(settings.level_up_choice, taste=0.0, chance=0.0))
    monkeypatch.setattr("src.engine.evolution.progression_settings", lambda: plain)
    return plain


def _goblin(**more):
    return _ordinary("goblin", **more)


def _power_strike_strength():
    return next(need.at_least for need in seed.warmed_catalog().skills["power_strike"].requires if need.attribute == "strength")


def test_later_is_not_never(monkeypatch):
    _no_taste_no_chance(monkeypatch)
    least = _power_strike_strength()
    low = _level_up(_goblin(strength=least - 4))
    assert low.identity.evolution_level == 2 and low.attributes.strength < least
    assert set(low.identity.learned_skills) == set()
    later = _level_up(low)
    assert later.attributes.strength >= least and set(later.identity.learned_skills) == {"power_strike"}


def test_this_levels_own_points_count(monkeypatch):
    _no_taste_no_chance(monkeypatch)
    body = _goblin(strength=5)
    grown = _level_up(body)
    assert body.attributes.strength < _power_strike_strength() <= grown.attributes.strength
    assert set(grown.identity.learned_skills) == {"power_strike"}


def test_a_gifted_body_gets_the_skill_sooner_than_its_equal_brother(monkeypatch):
    """The gift's extra points of the level are placed before the skills are asked."""
    _no_taste_no_chance(monkeypatch)
    brother = _goblin(strength=4)
    gifted = dataclasses.replace(brother, lifecycle=dataclasses.replace(brother.lifecycle, birth_gift=BirthGift("legendary")))
    assert set(_level_up(brother).identity.learned_skills) == set()
    assert set(_level_up(gifted).identity.learned_skills) == {"power_strike"}


@pytest.mark.parametrize("first, second", [("swift_reflexes", "fireball"), ("fireball", "swift_reflexes")])
def test_a_chain_takes_two_levels_whatever_the_ids(monkeypatch, first, second):
    _use_requirements(monkeypatch, {second: [BodyRequirement(skill=first)], first: []})
    chain = dataclasses.replace(progression_settings(), skill_unlocks={2: (second, first)})
    monkeypatch.setattr("src.engine.evolution.progression_settings", lambda: chain)
    once = _level_up(_goblin())
    assert set(once.identity.learned_skills) == {first}
    assert set(_level_up(once).identity.learned_skills) == {first, second}


def test_the_order_of_the_offers_does_not_matter():
    offers = level_offers(10, progression_settings())
    facts = body_facts("goblin", {"magic_sensitive"}, AttributeComponent(strength=9), ["power_strike"])
    both = (Offer("fireball", "level"), Offer("swift_reflexes", "level"))
    assert learnable(offers, facts) == learnable(tuple(reversed(offers)), facts) == both


def test_learnable_names_no_source_and_no_level():
    facts = LearnerFacts(traits=frozenset({"magic_sensitive"}), attributes={"strength": 1}, skills=frozenset(), wits="large")
    offers = (Offer("fireball", "scroll"), Offer("power_strike", "scroll"))
    assert learnable(offers, facts) == (Offer("fireball", "scroll"),)
    assert learnable(offers, dataclasses.replace(facts, traits=frozenset())) == ()


def test_the_event_source_is_carried_and_merged():
    ours = IdentityUpdate(learned_skills=["fireball"], skill_sources=(("fireball", "level"),))
    theirs = IdentityUpdate(learned_skills=["power_strike"], skill_sources=(("power_strike", "scroll"),))
    assert ours.merge(theirs).skill_sources == (("fireball", "level"), ("power_strike", "scroll"))


def test_a_body_loaded_with_its_skills_keeps_them():
    """A checkpoint is a pickle of the state; the stored field is the one from before the change, so what a saved body holds needs no rule."""
    old = pickle.loads(pickle.dumps(make_entity(1, kind="troll", evolution_level=1, learned_skills={"fireball"})))
    assert set(_level_up(old).identity.learned_skills) == {"fireball"}


def test_a_saved_body_that_knows_fireball_without_the_feeling_for_magic_keeps_it():
    """It learned Fireball before the row asked for the trait: restore and the level-up that offers the skill again leave it known."""
    saved = make_entity(1, kind="human", evolution_level=9, learned_skills={"fireball"})
    old = pickle.loads(pickle.dumps(saved))
    assert not old.identity.traits
    grown = _level_up(old)
    assert grown.identity.evolution_level == 10 and "fireball" in grown.identity.learned_skills


def test_every_least_attribute_is_reachable_by_an_ordinary_body_of_each_kind_of_its_wits(monkeypatch):
    """A kind is born with the default attributes; an ordinary body (middling bravery, no taste, no chance) places the level's points."""
    settings = _no_taste_no_chance(monkeypatch)
    catalog = seed.warmed_catalog()
    checked = []
    for level, skill_ids in settings.skill_unlocks.items():
        for skill_id in skill_ids:
            requires = catalog.skills[skill_id].requires
            least = [need for need in requires if need.attribute is not None]
            wits = [need for need in requires if need.wits is not None]
            for species_id, species in catalog.species.items():
                if not least or not meets(wits, body_facts(species_id, (), AttributeComponent(), ())):
                    continue
                body = _level_up(_ordinary(species_id), levels=level - 1)
                for need in least:
                    checked.append((skill_id, species_id, getattr(body.attributes, need.attribute)))
                    assert getattr(body.attributes, need.attribute) >= need.at_least, (skill_id, species_id, need)
    assert checked, "no skill row asks for a least attribute"


def test_data_alone_gives_a_dull_kind_the_skill(monkeypatch):
    troll = make_entity(1, kind="troll", evolution_level=1, strength=8)
    assert set(_level_up(troll).identity.learned_skills) == set()
    _use_requirements(monkeypatch, {"power_strike": [BodyRequirement(wits="small")]})
    assert set(_level_up(troll).identity.learned_skills) == {"power_strike"}
