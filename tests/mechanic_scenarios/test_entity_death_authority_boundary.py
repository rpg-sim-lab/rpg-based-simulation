"""Findings-pinning tests for TCK-20260928-ENTITY-DEATH-AUTHORITY-BOUNDARY-CHECK (Card C1).

This is an assessment/observation ticket, not a code fix. These tests pin the ticket's empirical
findings so they cannot silently regress or need re-deriving. They assert the CURRENT, DEFECTIVE
behaviour on purpose -- see the per-test docstrings. When the routed fix lands (primary owner
`TCK-20260928-PASSIVE-BIOLOGICAL-DEATH-DETECTION-GAP`, plus the separate `world_dynamics.py:39`
overwrite ticket), these tests are EXPECTED to fail and must be rewritten to the fixed contract,
not deleted -- their failure is the signal the fix actually changed the observed behaviour.

**Anti-drift caveat, load-bearing, not flavor text.** `test_hazard_drain_destroys_a_same_tick_
combat_kill_record` dispatches a SCRIPTED forced-lethal ATTACK through a real `Kernel.tick_once()`,
reusing the staging of `test_combat_death_trace_encounterability.py` (B0). It proves the mechanism
and the routing. It is NOT a claim this collision is common in unscripted play: C1's own corpus
probe saw ZERO `KILL`/`PERMADEATH` outcomes in 120 ticks of `frontier_marches`, consistent with
`registries/mechanisms.yaml`'s `tactical_decision` entry (0-2 real `resolve_attack()` calls per
1000-2000 ticks, corpus-verified 2026-09-19). Both facts are true and recorded separately.

The control arm is the negative control for the collision arm, and it is the same assertion
`test_combat_death_trace_encounterability.py::test_forced_combat_kill_produces_combat_death_
reason_in_one_tick` already makes -- deliberately duplicated here so the differential is a single
self-contained comparison rather than a cross-module inference.
"""
from __future__ import annotations

import os
from collections.abc import Callable
from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.death_cause import DeathCause
from src.core.state import EntityState, TaskComponent
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.world_dynamics import WorldDynamicsSystem
from src.platform.rng import DeterministicRNG
from src.world.environment import EnvironmentService
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository
from tests.helpers.kernel_pinning import PinnedNormalGovernor

pytestmark = [pytest.mark.usefixtures("blows_land_at_once")]  # who may record a death, not a swing's time

WORLD_ID = "mechanic_scenario_combat_judgement_withdrawal"
GOBLIN_ID = 1
ORC_ID = 2
SEED = 42


def _pinned_kernel(state, seed: int = SEED) -> Kernel:
    """A deterministic kernel: pinned governor, sequential executor, no tick budget. The corpus test below once read 0, 1 or 2 deaths
    from identical code because the default executor and governor made the 120-tick run timing-dependent."""
    return Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(seed),
                  flags={"no_frame_pacing": True}, governor=PinnedNormalGovernor(), executor=LocalSequentialExecutor())

# The same level in both arms, so the differential below changes exactly one field (hazard_kind).
# Far above any authored level: the drain is a share of max_hp over many ticks (Bible ch05), and
# this staging needs a loss on the very tick of the kill, from a body staged at 1 max_hp.
ARENA_HAZARD_LEVEL = 1200.0
# orc_clan declares NATURAL_TERRAIN endurance, so the arena's own compiled hazard_kind drains 0.
IMMUNE_KIND = "NATURAL_TERRAIN"
# A real catalog hazard_kind (data/worlds/) that orc_clan does NOT endure.
NON_IMMUNE_KIND = "ARCANE_CORRUPTION"


def _compile_world():
    repo = WorldRepository(os.path.join("data", "worlds"))
    spec, context = repo.load_world_with_context(WORLD_ID)
    state, _report = WorldCompiler.compile(spec, SEED, context=context)
    return state


def _force_lethal_attack(state):
    """Same staging as B0's module: goblin attacks a 1-HP orc at melee range."""
    goblin = replace(
        state.entities[GOBLIN_ID],
        navigation=replace(state.entities[GOBLIN_ID].navigation, position=(0.0, 0.0)),
        task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": ORC_ID}),
    )
    orc = replace(
        state.entities[ORC_ID],
        navigation=replace(state.entities[ORC_ID].navigation, position=(1.0, 0.0)),
        combat=replace(state.entities[ORC_ID].combat, hp=1.0, max_hp=1.0),
    )
    ents = dict(state.entities)
    ents[GOBLIN_ID] = goblin
    ents[ORC_ID] = orc
    object.__setattr__(state, "entities", ents)
    return state


def _set_region_hazard(state, kind):
    new_regions = {
        r_id: replace(region, hazard_level=ARENA_HAZARD_LEVEL, hazard_kind=kind)
        for r_id, region in state.regions.items()
    }
    object.__setattr__(state, "regions", new_regions)
    return state


def _run(kind, ticks):
    state = _set_region_hazard(_force_lethal_attack(_compile_world()), kind)

    orc = state.entities[ORC_ID]
    region = WorldDynamicsSystem._get_region_for_pos(state, orc.navigation.position)
    assert region is not None, "staging sanity: the orc must stand inside a real region"
    drain = EnvironmentService.calculate_hazard_drain(region, orc, state.tick)

    kernel = _pinned_kernel(state)
    try:
        snapshots = []
        for _ in range(ticks):
            kernel.tick_once()
            snapshots.append(kernel._state.entities[ORC_ID])
        regions_after = dict(kernel._state.regions)
    finally:
        kernel.shutdown()
    return drain, snapshots, regions_after


def test_immune_hazard_kind_is_the_negative_control_and_records_a_combat_death():
    """Control arm. With the arena's own compiled hazard_kind, orc_clan's declared endurance makes
    hazard drain 0, nothing overwrites the victim's outcome_kind, and the forced kill is recorded
    correctly: death_reason='COMBAT' in the same tick. Also pins the immunity itself as the reason
    drain is 0 -- the first version of C1's probe mistook this for "the defect is absent"."""
    drain, snapshots, _regions = _run(IMMUNE_KIND, ticks=1)

    assert drain == 0, (
        f"control sanity: orc_clan endures {IMMUNE_KIND!r}, so drain must be 0, got {drain}. "
        "If this fires, the immunity pairing changed and this arm is no longer a control."
    )
    orc = snapshots[0]
    assert orc.lifecycle.active is False
    assert orc.lifecycle.death_reason == "COMBAT"
    assert orc.lifecycle.death_tick == 0
    assert orc.lifecycle.is_permadeath is True


def test_hazard_drain_no_longer_destroys_a_same_tick_combat_kill_record():
    """Collision arm, rewritten to the fixed contract by
    TCK-20261001-HAZARD-OVERWRITES-SAME-TICK-COMBAT-OUTCOME-KIND (it asserted the defect before).
    Changing ONLY the region's hazard_kind to one orc_clan does not endure used to make
    `WorldDynamicsSystem.resolve_dynamics` overwrite the victim's own outcome_kind="KILL" with
    "HAZARD", so the death was never recorded. Combat resolves first and its terminal outcome now
    stands; hazard application stays observable through `CombatUpdate.hazard_damage`. The assertion
    that matters is equality with the control arm: the same death, recorded the same way.

    Residual realism caveat unchanged: this is a SCRIPTED forced-lethal attack (see module
    docstring), not a claim the collision is common in unscripted play."""
    drain, snapshots, regions_after = _run(NON_IMMUNE_KIND, ticks=2)
    _control_drain, control_snaps, control_regions = _run(IMMUNE_KIND, ticks=2)

    assert drain > 0, f"staging sanity: {NON_IMMUNE_KIND!r} must actually drain, got {drain}"
    first, second = snapshots[0], snapshots[1]
    control_first, control_second = control_snaps[0], control_snaps[1]

    assert first.combat.hp == 0 and first.combat.alive is False
    for got, want in ((first, control_first), (second, control_second)):
        assert got.lifecycle.active is want.lifecycle.active is False
        assert got.lifecycle.death_reason == want.lifecycle.death_reason == "COMBAT"
        assert got.lifecycle.death_tick == want.lifecycle.death_tick
        assert got.lifecycle.is_permadeath is want.lifecycle.is_permadeath is True
        assert got.lifecycle.heir_entity_id == want.lifecycle.heir_entity_id

    # The world, meanwhile, books the death: +1.0 regional trauma fires off alive_set=False
    # (world_dynamics.py:47-60), identically to the control arm. That asymmetry -- the region
    # scarred, the entity never recorded as dead -- is the observable inconsistency.
    #
    # Asserted as a differential against the control arm rather than against an absolute
    # threshold: the booked +1.0 is subject to per-tick trauma decay (it reads 0.9995 after two
    # ticks, not 1.0), so a hardcoded bound would be pinning the decay rate by accident. The
    # claim under test is "the world books this death the same either way", which is exactly an
    # equality between the arms.
    collision_trauma = {r: reg.trauma_score for r, reg in regions_after.items()}
    control_trauma = {r: reg.trauma_score for r, reg in control_regions.items()}
    assert collision_trauma == pytest.approx(control_trauma), (
        "regional trauma must be booked for this death identically to the control arm. collision={collision_trauma} control={control_trauma}"
    )
    assert all(v > 0.0 for v in collision_trauma.values()), (
        f"sanity: the death must leave a nonzero regional scar, got {collision_trauma}"
    )


def _died_by_a_blow(before: EntityState, after: EntityState, tick: int) -> bool:
    """A body that lived before `tick` and has no health after it, whose last hit is of that tick and took at least the health it had.
    Reads the health and hit fields of `CombatComponent` only, never `lifecycle`, so a death that was not recorded is still found."""
    return (before.combat.alive and before.combat.hp > 0 and after.combat.hp <= 0
            and after.combat.last_hit_tick == tick
            and after.combat.last_hit_damage is not None and after.combat.last_hit_damage >= before.combat.hp)


def _record_faults(after: EntityState, tick: int) -> list[str]:
    """What is wrong with the record of a body that died by a blow on `tick`; empty when nothing is. A lethal hit is recorded on its own tick."""
    life, record = after.lifecycle, after.lifecycle.death_record
    faults = []
    if life.death_reason != DeathCause.COMBAT.value:
        faults.append(f"death_reason is {life.death_reason!r}")
    if record is None:
        faults.append("no death_record")
    else:
        if record.cause is not DeathCause.COMBAT:
            faults.append(f"record cause is {record.cause.value}")
        if record.tick != tick or life.death_tick != tick:
            faults.append(f"recorded tick is {record.tick} / {life.death_tick}, the blow was on {tick}")
        if record.last_attacker_id not in after.combat.last_hit_attackers:
            faults.append(f"killer {record.last_attacker_id} is not among the attackers {after.combat.last_hit_attackers}")
    if after.combat.alive or life.active:
        faults.append(f"alive={after.combat.alive} active={life.active}")
    return faults


def test_a_faulty_record_of_a_death_by_a_blow_is_found() -> None:
    """The check of the corpus test below, on the staged kill: the good record passes, and each spoiled record fails."""
    state = _force_lethal_attack(_compile_world())
    before, tick = state.entities[ORC_ID], state.tick
    after = _run(IMMUNE_KIND, ticks=1)[1][0]
    life, record = after.lifecycle, after.lifecycle.death_record

    assert _died_by_a_blow(before, after, tick)
    assert _record_faults(after, tick) == []
    for spoiled in (
        replace(life, death_reason=None),
        replace(life, death_record=None),
        replace(life, death_record=replace(record, tick=tick + 1)),
        replace(life, death_record=replace(record, last_attacker_id=ORC_ID)),
        replace(life, active=True),
    ):
        assert _record_faults(replace(after, lifecycle=spoiled), tick) != [], spoiled


# `frontier_marches`, the seeds of CORPUS_SEEDS in order, each until its first death by a blow or CORPUS_WINDOW ticks; the sweep stops at the first seed that has
# one, so a passing run costs one seed's run. The order decides only the time. The window leaves room for a blow that lands some ticks after it starts. If no seed
# has a death by a blow within it, that is a finding to report, not a reason to widen the window.
# First death by a blow on f54a83e6e1 (main e05455a2b7): seed 44 at tick 97; the other seeds were not needed.
CORPUS_SEEDS = (44, 42, 43, 45, 46)
CORPUS_WINDOW = 400


@pytest.mark.slow
def test_every_death_by_a_blow_in_a_played_world_is_recorded(record_property: Callable[[str, object], None]) -> None:
    """C1's Q1/Q2 production finding at its fixed contract: every death by a blow in unscripted play is a recorded death (reason, killer, tick), the body neither
    alive nor active. The sweep must meet at least one, so it cannot pass with nothing to check. Do not script the death."""
    repo = WorldRepository(os.path.join("data", "worlds"))
    spec, context = repo.load_world_with_context("frontier_marches")

    first_death_by_seed = {}
    faults = {}
    entities = []
    for seed in CORPUS_SEEDS:
        state, _report = WorldCompiler.compile(spec, seed, context=context)
        kernel = _pinned_kernel(state, seed)
        deaths = []
        try:
            for _ in range(CORPUS_WINDOW):
                before, tick = dict(kernel._state.entities), kernel._state.tick
                kernel.tick_once()
                now = kernel._state.entities
                deaths = [now[i] for i, body in before.items() if i in now and _died_by_a_blow(body, now[i], tick)]
                if deaths:
                    break
            entities = list(kernel._state.entities.values())
        finally:
            kernel.shutdown()
        first_death_by_seed[seed] = tick if deaths else None
        faults.update({f"seed {seed}, tick {tick}, body {b.id}": _record_faults(b, tick) for b in deaths})
        if deaths:
            break

    record_property("first_death_by_a_blow_by_seed", str(first_death_by_seed))
    assert any(t is not None for t in first_death_by_seed.values()), (
        f"no death by a blow within {CORPUS_WINDOW} ticks in any of the seeds {CORPUS_SEEDS}; first by seed: {first_death_by_seed}")
    assert {where: f for where, f in faults.items() if f} == {}

    # No body is left without health, active and without a record (hazard deaths are recorded by resolve_lifecycle too).
    residue = [
        e.id for e in entities
        if not e.combat.alive and e.lifecycle.active and e.lifecycle.death_reason is None
    ]
    assert residue == [], f"HP-0 entities left active with no death record: {residue}"
