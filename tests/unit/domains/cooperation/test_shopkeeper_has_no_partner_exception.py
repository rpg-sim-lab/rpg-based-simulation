"""A partner candidate is judged the same way whatever its occupation: no role passes the hostile filter or carries a hidden hire cost."""
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.state import AuthoritativeState
from src.domains.cooperation.evaluators import HelpNeed, PartnerFitEvaluator
from src.domains.cooperation.providers import CandidateBudget, PartnerCandidateProvider
from src.engine.agreed_task_phase import asking_view


def _candidates(**identity):
    req = V2EntityBuilder(1).kind("HERO").location(0.0, 0.0).identity(faction=Faction.HERO_GUILD).lifecycle(active=True).build()
    cand = (V2EntityBuilder(2).kind("NPC").location(1.0, 1.0).identity(role=EntityRole.SHOPKEEPER, **identity)
            .lifecycle(active=True).build())
    state = AuthoritativeState(entities={1: req, 2: cand}, tick=1, seed=123)
    need = HelpNeed("combat_support_needed", 0.8, "Test need")
    return PartnerCandidateProvider.get_candidates(req, asking_view(state), (need,), CandidateBudget(max_candidates=5, spatial_radius=15.0))


def test_a_hostile_shopkeeper_is_never_a_partner_candidate():
    assert _candidates(faction=Faction.MONSTER_HORDE) == ()


def test_a_shopkeeper_candidate_carries_no_hire_cost():
    assert [c.cost_gold for c in _candidates()] == [0]


def test_a_poor_requester_fits_a_shopkeeper_as_well_as_a_citizen():
    req = V2EntityBuilder(1).kind("HERO").location(0.0, 0.0).identity(faction=Faction.HERO_GUILD).inventory(gold=0).lifecycle(active=True).build()
    need = HelpNeed("combat_support_needed", 0.8, "Test need")

    def fit(role):
        cand = V2EntityBuilder(2).kind("NPC").location(1.0, 1.0).identity(role=role).lifecycle(active=True).build()
        state = AuthoritativeState(entities={1: req, 2: cand}, tick=1, seed=123)
        return PartnerFitEvaluator.evaluate(req, cand, (need,), state).fit_score

    assert fit(EntityRole.SHOPKEEPER) == fit(EntityRole.CITIZEN)
