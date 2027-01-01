"""The one "can I win?" judgement (M1 item 2): the observer's band for another body against its own, read from what the observer can know.

A pure read of state: nothing is stored or changed. Every "can I win?" read of the simulation calls it (posture, the outmatched check, hunting, target order). The result carries its inputs, so the verdict can be recomputed from them.
Both sides count company by the same data numbers and the same nearness (``_near_enough``): near the body whose company it is, or near the body it is judged against.
This module imports neither ``appraisal``, ``tactical_threat`` nor ``hostility``: they call it.

The band of the other body is its own true band only when the observer is clever enough (kind wits medium or large) and either has a recorded fight
outcome against that body (FOUGHT), or already holds a memory entry for it and perceives it now or was just hit by it (OBSERVED). Otherwise it is what the observer believes
about the other's kind (KIND_BELIEF). Limit: OBSERVED does not require the entry to be older than this tick; a typed first-seen record is later work.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from src.cognition.common_knowledge import believed_danger_rank
from src.content.blow_settings import normal_attack_row
from src.content.power_settings import PowerSettings, band_of, power_settings
from src.content.schema import DANGER_BANDS, PROPERTY_BANDS
from src.core.calendar import is_night
from src.core.skills import SkillCategory
from src.core.species import species_of
from src.domains.combat_engagement.memory_store import opponent_subject_key
from src.domains.combat_engagement.power import true_power
from src.domains.combat_engagement.schema import PowerBasis, PowerJudgement
from src.engine.behavior_consumers import get_kind_properties
from src.engine.blow_numbers import defence_against, ordinary_blow
from src.engine.body_verdicts import (
    can_eat,
    faction_hostile_in,
    perceives,
    relation_context,
    source_identity,
)
from src.engine.observed_acts import attacked_me_recently, drew_away
from src.engine.perceived_neighbours import UncappedPerceived, uncapped_perceived
from src.engine.tile_distance import manhattan_tile_distance

if TYPE_CHECKING:
    from src.core.state import EntityState
    from src.engine.judgement_context import JudgementContext

__all__ = ["PowerBasis", "PowerJudgement", "judge_power"]

_TOP_BAND = len(DANGER_BANDS) - 1
_LEAST_WITS = PROPERTY_BANDS.index("medium")


def judge_power(
    observer: "EntityState",
    other: "EntityState",
    state: "JudgementContext",
    *,
    settings: Optional[PowerSettings] = None,
    perceived: Optional[UncappedPerceived] = None,
) -> PowerJudgement:
    """Judge ``other`` as ``observer`` can. A tie is "cannot overcome".

    ``perceived`` is the observer's uncapped perceived set, for a caller that already holds it; None reads it here."""
    if perceived is not None and not isinstance(perceived, UncappedPerceived):
        raise TypeError("judge_power takes perceived= from uncapped_perceived(observer, state), not a capped or hand-built list")
    rules = power_settings() if settings is None else settings
    night, tick = is_night(state.world_time), state.tick
    seen = _gated(observer, other, night, tick, perceived)

    basis = _basis(observer, other, known_now=seen or attacked_me_recently(other, observer, tick))
    base = believed_danger_rank(observer, other) if basis is PowerBasis.KIND_BELIEF else band_of(fighting_power(other, observer), rules.band_cuts)
    # What is not perceived is not read: neither the other's hp nor who stands near it. No company of the observer's own counts against it either.
    condition = -1 if seen and _is_worn(other, rules) else 0
    company = own_company = 0
    if seen:
        if perceived is None:
            perceived = uncapped_perceived(observer, state)  # read once for both counts
        company = _company(observer, other, state, rules, perceived)
        own_company = _own_company(observer, other, state, rules, perceived)

    perceived_band = _clamp(base + condition + (1 if company >= rules.company_min_bodies else 0))
    own_power = fighting_power(observer, other if seen else None)  # what an unperceived body strikes with is not read
    own_base = band_of(own_power, rules.band_cuts)
    own_condition = -1 if _is_worn(observer, rules) else 0
    own_company_delta = 1 if own_company >= rules.company_min_bodies else 0
    own_band = _clamp(own_base + own_condition + own_company_delta)
    confidence = {
        PowerBasis.OBSERVED: rules.observed_confidence,
        PowerBasis.FOUGHT: rules.fought_confidence,
        PowerBasis.KIND_BELIEF: rules.kind_belief_confidence,
    }[basis]
    return PowerJudgement(
        perceived_band=perceived_band, own_band=own_band, can_overcome=own_band > perceived_band, basis=basis, confidence=confidence,
        base_band=base, condition_delta=condition, company_count=company, own_base_band=own_base, own_condition_delta=own_condition,
        own_power=own_power, own_company_count=own_company, own_company_delta=own_company_delta,
    )


def fighting_power(body: "EntityState", foe: Optional["EntityState"] = None) -> float:
    """The true power of ``body`` by the normal attack it really has (sort and strength, over its pace), with the defence it has against the sort ``foe``
    strikes with (physical with no foe)."""
    blow = ordinary_blow(body)
    row = normal_attack_row(blow.row_id)
    sort = SkillCategory.PHYSICAL if foe is None else ordinary_blow(foe).sort
    return true_power(body, attack=blow.attack / (1.0 if row is None else row.pace), defence=defence_against(body, sort))


def _clamp(band: int) -> int:
    return max(0, min(_TOP_BAND, band))


def _is_worn(body: "EntityState", rules: PowerSettings) -> bool:
    return body.combat.hp < body.combat.max_hp * rules.condition_fraction


def _basis(observer: "EntityState", other: "EntityState", *, known_now: bool) -> PowerBasis:
    """``known_now``: the observer perceives ``other``, or carries a fresh hit of it, so one that runs with its back turned does not forget who strikes it."""
    species, _ = get_kind_properties(species_of(observer))
    if species is None or species.wits is None or PROPERTY_BANDS.index(species.wits) < _LEAST_WITS:
        return PowerBasis.KIND_BELIEF
    model = observer.cognition.memory.combat.opponent_stats.get(opponent_subject_key(other.id))
    if model is None:
        return PowerBasis.KIND_BELIEF
    if model.outcomes:
        return PowerBasis.FOUGHT
    return PowerBasis.OBSERVED if known_now else PowerBasis.KIND_BELIEF


def _near_enough(body: "EntityState", friend: "EntityState", enemy: "EntityState", rules: PowerSettings) -> bool:
    """Whether ``body`` is near enough to be company: of ``friend``, whose company it would be, or of ``enemy``, the body that side is judged against (Manhattan)."""
    position = body.navigation.position
    return (
        manhattan_tile_distance(position, friend.navigation.position) <= rules.company_radius_tiles
        or manhattan_tile_distance(position, enemy.navigation.position) <= rules.company_enemy_radius_tiles
    )


def _company(
    observer: "EntityState",
    other: "EntityState",
    state: "JudgementContext",
    rules: PowerSettings,
    perceived: UncappedPerceived,
) -> int:
    """Perceived living bodies near ``other`` or near the observer (``_near_enough``) that read to the observer as ``other`` does and share its faction or species,
    counted up to the data's minimum.

    The perceived set has no saliency cap, so the count does not depend on the order of the bodies."""
    night, tick = is_night(state.world_time), state.tick
    # D2: a counted body is one the observer perceives by the gate; an unseen body that only felt-hit the observer is in the set but is not counted.
    near = [
        body for body in perceived
        if body.id not in (observer.id, other.id) and body.combat.alive
        and _near_enough(body, other, observer, rules)  # before the gate: cheaper
        and _gated(observer, body, night, tick, perceived)
    ]
    count = 0
    for body in near:
        count += _reads_alike(observer, other, body, state)
        if count >= rules.company_min_bodies:
            break
    return count


def _own_company(
    observer: "EntityState",
    other: "EntityState",
    state: "JudgementContext",
    rules: PowerSettings,
    perceived: UncappedPerceived,
) -> int:
    """The observer's own companions against ``other``, counted up to the data's minimum (the uncapped set, so body order does not matter).

    A companion is a living body, not the observer or ``other``, near the observer or near ``other`` (``_near_enough``) and perceived by the observer, that
    ``_sides_with``."""
    night, tick = is_night(state.world_time), state.tick
    near = (
        body for body in perceived
        if body.id not in (observer.id, other.id) and body.combat.alive
        and _near_enough(body, observer, other, rules)  # before the gate: cheaper
        and _gated(observer, body, night, tick, perceived)
    )
    count = 0
    for body in near:
        count += _sides_with(observer, other, body, tick)
        if count >= rules.company_min_bodies:
            break
    return count


def _sides_with(observer: "EntityState", other: "EntityState", body: "EntityState", tick: int) -> bool:
    """Whether a near, perceived body is the observer's companion against ``other``: of the same faction, answering ``can_eat`` about ``other`` as
    the observer does, and not moving away from ``other``. It need not be fighting.

    The same faction only; the other body's company (``_reads_alike``) still counts faction or species."""
    if source_identity(body)[0] != source_identity(observer)[0]:
        return False
    if can_eat(body, other) != can_eat(observer, other):
        return False
    return not drew_away(body, other, tick)


def _gated(observer: "EntityState", body: "EntityState", night: bool, tick: int, perceived: Optional[UncappedPerceived]) -> bool:
    """``perceives``, asked once per body when the caller holds the observer's perceived set."""
    if perceived is None:
        return perceives(observer, body, night=night, tick=tick)
    if body.id not in perceived.gate:
        perceived.gate[body.id] = perceives(observer, body, night=night, tick=tick)
    return perceived.gate[body.id]


def _reads_alike(observer: "EntityState", other: "EntityState", body: "EntityState", state: "JudgementContext") -> bool:
    faction, species = source_identity(other)[0], species_of(other)
    if not ((faction and source_identity(body)[0] == faction) or (species and species_of(body) == species)):
        return False
    if can_eat(body, observer) != can_eat(other, observer):
        return False
    night, tick = is_night(state.world_time), state.tick
    # D1: one context for both bodies, the target's distance from the observer and not engaged, so only the faction decides.
    distance = float(manhattan_tile_distance(observer.navigation.position, other.navigation.position))
    return (
        faction_hostile_in(observer, body, relation_context(observer, body, distance=distance, engaged=False), night=night, tick=tick)
        == faction_hostile_in(observer, other, relation_context(observer, other, distance=distance, engaged=False), night=night, tick=tick)
    )
