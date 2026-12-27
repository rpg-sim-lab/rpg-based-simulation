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
from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.state import TaskComponent
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.engine.world_dynamics import WorldDynamicsSystem
from src.platform.rng import DeterministicRNG
from src.world.environment import EnvironmentService
from src.worldbuilding.compiler import WorldCompiler
from src.worldbuilding.repository import WorldRepository
from tests.helpers.kernel_pinning import PinnedNormalGovernor

WORLD_ID = "mechanic_scenario_combat_judgement_withdrawal"
GOBLIN_ID = 1
ORC_ID = 2
SEED = 42


def _pinned_kernel(state, seed: int = SEED) -> Kernel:
    """A deterministic kernel: pinned governor, sequential executor, no tick budget. The corpus test below once read 0, 1 or 2 DEFEAT deaths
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


# The corpus run ends at the first terminal DEFEAT or at this many ticks, whichever comes first. It runs `frontier_marches` with the seeds of CORPUS_SEEDS in order and stops
# at the first seed that records a DEFEAT, so a passing run costs one seed's run (seed 44, see the next line).
# Seed 44 first (TCK-20261227-THE-DEFEAT-CORPUS-TEST-RUNS-OVER-ITS-TIME-LIMIT): first terminal DEFEAT on main 0d46379f8: s42 none in 400 ticks, s43 none, s44 t83, s45 t297, s46 t121. The order decides only the time.
# Re-sized as a seed sweep (TCK-20261214-THE-SLOW-DEFEAT-CORPUS-TEST-FINDS-NO-DEFEAT-IN-400-TICKS-ON-MAIN; rpg-designer's sweep ruling 2026-12-15, amending 1d139b12 for this test
# only; rpg-planner, owner #1045 7580614369): seed 45 had no DEFEAT in 400 ticks on main after #1123 (kinds rest by time of day, 5f3a0d0f1) and #1139 (held pursuits are re-decided,
# 9e5e06b1d); this test has now been re-sized four times, each by a behaviour change, so one seed is one observation of a code state. The whole 400-tick window is one night (is_night is
# true on every tick in the three arms measured), so #1123's rest rule applies throughout; #1139's reach-based decision-32 wake moves bodies from tick 2. The law the test proves is
# unchanged: DEFEATs still occur past 400 ticks (s45 t417 on 5f3a0d0f1, t625 on 9e5e06b1d). Measured with this test's own path and pinned kernel, first terminal DEFEAT tick up to 1200
# (host run q61, kit sha256 c58ef3710c55): main 9e5e06b1d: s42 102 (body 19, a SHOPKEEPER), s43 none, s44 295, s45 625, s46 none; for reference 5f3a0d0f1 (#1123 only): s42 311,
# s43 632, s44 1036, s45 417, s46 491. The earlier premise (s45 t87, bandit 16 killed by escort 20) no longer holds, not even on 22a3deb6d, where the first DEFEAT is t141 (body 40, hit
# by 49). If no seed in 42-46 records a DEFEAT within the window, that is a finding to report, not a reason to widen the window.
# History, the earlier sizings follow (each ran one seed).
# Re-sized for the caravan road fix (TCK-20261204-CARAVAN-GUARDS-ON-BANDIT-ROAD-ARE-GONE-BY-TICK-5-NOT-SLOW-ATTRITION: bandit_road's hazard 2.0 -> 0, owner
# #1045 7410894649; this re-size owner #1045 7417469589). Measured on branch 71885a45f (S9 #1045 7416844541; this test's own path and pinned kernel, to t2400),
# first terminal DEFEAT tick: s42 131, s43 96, s44 428, s45 87, s46 1418; no DEFEAT was hazard-only. rpg-designer's rule (fixed before the results,
# 1d139b12): step 1, a first DEFEAT at or before t200 keeps the window at 400, the earliest such seed wins: seed 45 (t87: bandit 16, killed by the
# caravan escort 20 on bandit_road, which now survives the road). Control: main 2dcceb49d s44 still showed its first DEFEAT at t158.
# History, the earlier sizings follow.
# Re-sized for levelling step 3's interim XP values (TCK-20261203-TUNE-THE-LEVELLING-PACE-TO-THE-OWNER-TARGET-ON-THE-GATE-WORLDS; owner #1045 7403334258).
# Measured figures (S9 #1045 7403038379), in this test's own path and pinned kernel, 1200 ticks, first terminal DEFEAT tick on main 5657dc16e -> the
# interim values: s42 196 -> 412, s43 393 -> 870, s44 158 -> 158, s45 225 -> 225, s46 260 -> 317. rpg-designer's rule (fixed before the results): step 1,
# a first DEFEAT at or before t200 keeps the window at 400, the earliest such seed wins: seed 44. Seed 44 is a seed the interim values did not move, so the
# new seed is not evidence that DEFEAT timing is unchanged (s42 and s43 moved later).
# Earlier sizing (S1, 2.204; rpg-designer ruling, 2026-11-12): seed 43, 1 DEFEAT by tick 400, the first at tick 110 on the fix tree.
CORPUS_SEEDS = (44, 42, 43, 45, 46)
CORPUS_DEFEAT_WINDOW = 400


@pytest.mark.slow
def test_defeat_deaths_are_recorded_in_unscripted_corpus_play():
    """C1's Q1/Q2 production finding, rewritten to the fixed contract by
    TCK-20261001-DEFEAT-REBIRTH-CONVERTED-TO-DEATH-BY-PASSIVE-HP-GATE. (History:) a `frontier_marches` seed-42 run once showed terminal
    `DEFEAT` outcomes (src/engine/combat.py forces is_lethal=False for HERO defenders) committed as combat-dead / lifecycle-alive with no
    death_reason. Now every terminal DEFEAT is a recorded death with its own reason, deactivated by resolve_lifecycle (hero rebirth was
    retired).

    The claim is that EVERY DEFEAT that occurs is a recorded death, not that one occurs by a given tick: for each seed of `CORPUS_SEEDS`, in order, the
    run goes on until the first DEFEAT, bounded at `CORPUS_DEFEAT_WINDOW` ticks, and the sweep stops at the first seed that records one. A sweep with no
    DEFEAT in any seed inside the bound still fails (so the test cannot pass vacuously), and the message lists each seed's first-DEFEAT tick or "none".

    The premise rests on one DEFEAT (s44, t83, body 25; see the comment above CORPUS_DEFEAT_WINDOW). If a later change
    removes it the sweep goes on to the next seed; if no seed records one, report it, do not widen the window. Do not delete the test or script the DEFEAT.

    The remaining combat-dead / lifecycle-active / unrecorded residue is the hazard route
    (world_dynamics.py:39 overwrites outcome_kind), owned by
    TCK-20261001-HAZARD-OVERWRITES-SAME-TICK-COMBAT-OUTCOME-KIND; pinned so its fix is visible."""
    repo = WorldRepository(os.path.join("data", "worlds"))
    spec, context = repo.load_world_with_context("frontier_marches")

    first_defeat_by_seed = {}
    entities = []
    defeated = []
    for seed in CORPUS_SEEDS:
        state, _report = WorldCompiler.compile(spec, seed, context=context)
        kernel = _pinned_kernel(state, seed)
        try:
            for _ in range(CORPUS_DEFEAT_WINDOW):
                kernel.tick_once()
                if any(e.lifecycle.death_reason == "DEFEAT" for e in kernel._state.entities.values()):
                    break
            entities = list(kernel._state.entities.values())
            defeated = [e for e in entities if e.lifecycle.death_reason == "DEFEAT"]
            first_defeat_by_seed[seed] = min((e.lifecycle.death_tick for e in defeated if e.lifecycle.death_tick is not None), default=None)
        finally:
            kernel.shutdown()
        if defeated:
            break

    assert defeated, (
        f"expected at least one terminal DEFEAT within {CORPUS_DEFEAT_WINDOW} ticks in one of the seeds {CORPUS_SEEDS}; first DEFEAT tick by seed: "
        + ", ".join(f"s{seed} {tick if tick is not None else 'none'}" for seed, tick in first_defeat_by_seed.items())
    )
    for victim in defeated:  # the record itself: who, when, why, and that the death is deactivated
        where = f"DEFEAT victim {victim.id} (seed {seed}, death_tick {victim.lifecycle.death_tick})"
        assert victim.lifecycle.death_reason == "DEFEAT", where
        assert victim.lifecycle.death_tick is not None and 0 < victim.lifecycle.death_tick <= CORPUS_DEFEAT_WINDOW, f"{where} has no death tick inside the window"
        assert victim.lifecycle.active is False and victim.combat.alive is False, f"{where} is not recorded as inactive and not alive"

    # Tightened by TCK-20261001-HAZARD-OVERWRITES-SAME-TICK-COMBAT-OUTCOME-KIND and
    # TCK-20261001-RETIRE-HERO-REBIRTH-UNDECLARED-RESURRECTION: hazard deaths are recorded and
    # deactivated by resolve_lifecycle and hero rebirth no longer exists, so NO HP-0 entity may be
    # left active without a death record.
    residue = [
        e.id for e in entities
        if not e.combat.alive and e.lifecycle.active and e.lifecycle.death_reason is None
    ]
    assert residue == [], f"HP-0 entities left active with no death record: {residue}"
