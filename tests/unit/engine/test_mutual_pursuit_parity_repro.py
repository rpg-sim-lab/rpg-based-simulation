"""Reproduction: two hostile bodies that each hold a pursuit of the other, from an even and an odd distance.

The asserts state the SUSPECTED DEFECT, so a pass means the claim is confirmed (A: the pair stays at Manhattan 2 and
never hits; B, the control: it closes to 1 and hits). Cases C and D assert nothing beyond the run finishing. Run with
``-s`` to read the per-tick trace.
"""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.config.profiles import PROD_SMALL
from src.core.builder import V2EntityBuilder
from src.core.enums import EntityRole, Faction
from src.core.movement_modes import MovementMode
from src.core.navigation_purpose import purpose_of
from src.core.state import AuthoritativeState, TaskComponent
from src.domains.combat_engagement.phase import CombatEngagementPhase
from src.engine.combat import CombatResolutionSystem
from src.engine.executor import LocalSequentialExecutor
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG
from tests.helpers.kernel_pinning import PinnedNormalGovernor

ORIGIN = (10.0, 10.0)
EVEN = (11.0, 11.0)  # offset (1, 1): Manhattan 2
ODD = (12.0, 11.0)  # offset (2, 1): Manhattan 3
A, B = 1, 2
MAX_HP = 300


def _fighter(eid, pos, faction):
    """Identical stats on both sides, so nothing but the geometry (and the id order) differs between the two."""
    role = EntityRole.HERO if faction == Faction.HERO_GUILD else EntityRole.MONSTER
    return (
        V2EntityBuilder(eid)
        .kind("hero" if role == EntityRole.HERO else "monster")
        .location(*pos)
        .identity(role=role, faction=faction)
        .combat(hp=MAX_HP, max_hp=MAX_HP, atk=60, def_stat=30, attack_range=1, readiness=100.0, alive=True)
        .lifecycle(active=True)
        .build()
    )


def _with_pursuit(entity, target):
    """The held pursuit in the shape the tactical pass writes it (src/engine/tactical.py, ReflexId.PURSUIT)."""
    pos = target.navigation.position
    navigation = replace(entity.navigation, target=pos, movement_mode=MovementMode.PURSUE,
                         target_purpose=purpose_of(entity, None, MovementMode.PURSUE), target_gated=True)
    task = TaskComponent(work_kind="ENTITY_MOVE", payload={
        "target_position": pos, "target_id": target.id, "stale_ticks": 1,
        "recent_positions": [entity.navigation.position], "target_identity_source": "legacy_fallback",
    })
    return replace(entity, navigation=navigation, task=task)


def _state(b_pos, *, pursuits, engagement):
    """Open map, the two bodies only. ``engagement``: "OFF" / "ON" sets the flag, None leaves the default."""
    a = _fighter(A, ORIGIN, Faction.HERO_GUILD)
    b = _fighter(B, b_pos, Faction.MONSTER_HORDE)
    if pursuits:
        a, b = _with_pursuit(a, b), _with_pursuit(b, a)
    state = AuthoritativeState(tick=1, seed=42, entities={A: a, B: b})
    if engagement is not None:
        state = replace(state, feature_flags={**(state.feature_flags or {}), "ENABLE_COMBAT_ENGAGEMENT": engagement})
    return state


def _row(state, eid):
    e = state.entities[eid]
    props = e.identity.properties or {}
    return dict(
        pos=tuple(e.navigation.position), hp=e.combat.hp, kind=e.task.work_kind, target=e.task.payload.get("target_id"),
        action=e.task.payload.get("action"), reason=e.task.payload.get("reason"), nav_target=e.navigation.target,
        osc=e.navigation.oscillation_count, failure=e.navigation.last_failure_reason, readiness=e.combat.readiness,
        posture=props.get("last_combat_posture"), posture_target=props.get("last_combat_posture_target"),
    )


def _run(monkeypatch, label, state, ticks):
    """Tick the real kernel; return one row per tick. ``hits`` in a row counts the bodies whose hp fell that tick."""
    attacks = []
    engagement_runs = []
    original_attack = CombatResolutionSystem.resolve_attack
    original_multi = CombatResolutionSystem.resolve_multi_attack
    original_engagement = CombatEngagementPhase.apply

    def attack_spy(attacker, defender, *args, **kwargs):
        attacks.append(("single", attacker.id, defender.id))
        return original_attack(attacker, defender, *args, **kwargs)

    def multi_spy(attackers, target, *args, **kwargs):
        attacks.append(("multi", tuple(x.id for x in attackers), target.id))
        return original_multi(attackers, target, *args, **kwargs)

    def engagement_spy(*args, **kwargs):
        engagement_runs.append(1)
        return original_engagement(*args, **kwargs)

    monkeypatch.setattr(CombatResolutionSystem, "resolve_attack", staticmethod(attack_spy))
    monkeypatch.setattr(CombatResolutionSystem, "resolve_multi_attack", staticmethod(multi_spy))
    monkeypatch.setattr(CombatEngagementPhase, "apply", staticmethod(engagement_spy))

    kernel = Kernel(
        profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(42),
        flags={"no_frame_pacing": True, "no_replay": True, "audit_mode": True}, executor=LocalSequentialExecutor(),
        governor=PinnedNormalGovernor(),
    )
    rows = []
    print(f"\n=== {label} ===")
    try:
        previous = {eid: state.entities[eid].combat.hp for eid in (A, B)}
        for _ in range(ticks):
            attacks_before = len(attacks)
            kernel.tick_once()
            current = kernel._state
            a, b = _row(current, A), _row(current, B)
            dist = abs(a["pos"][0] - b["pos"][0]) + abs(a["pos"][1] - b["pos"][1])
            hits = sum(1 for eid, r in ((A, a), (B, b)) if r["hp"] < previous[eid])
            previous = {A: a["hp"], B: b["hp"]}
            rows.append(dict(tick=current.tick, a=a, b=b, dist=dist, hits=hits))
            print(f"tick={current.tick} dist={dist} hits={hits} attack_calls={attacks[attacks_before:]} "
                  f"engagement_phase_runs={len(engagement_runs)}")
            for name, r in (("A", a), ("B", b)):
                print(f"    {name} pos={r['pos']} hp={r['hp']} task={r['kind']} target={r['target']} action={r['action']} "
                      f"reason={r['reason']} nav_target={r['nav_target']} osc={r['osc']} failure={r['failure']} "
                      f"readiness={r['readiness']} posture={r['posture']}->{r['posture_target']}")
    finally:
        kernel.shutdown()
    print(f"--- {label}: distances={[r['dist'] for r in rows]} total_hits={sum(r['hits'] for r in rows)}")
    return rows


def _assert_held_pursuit(row):
    """A setup error (the injected pursuit dropped at once) must not read as "no hits"."""
    for me, other in (("a", B), ("b", A)):
        assert row[me]["kind"] == "ENTITY_MOVE" and row[me]["target"] == other, f"{me} lost the held pursuit: {row[me]}"


def test_a_even_distance_mutual_pursuit_never_closes(monkeypatch):
    rows = _run(monkeypatch, "A: even distance, held pursuits, engagement OFF", _state(EVEN, pursuits=True, engagement="OFF"), 20)

    _assert_held_pursuit(rows[0])
    assert [r["dist"] for r in rows] == [2] * len(rows), "the pair did not stay at Manhattan 2"
    assert sum(r["hits"] for r in rows) == 0, "a hit landed"


def test_b_control_odd_distance_mutual_pursuit_closes_and_hits(monkeypatch):
    rows = _run(monkeypatch, "B: odd distance, held pursuits, engagement OFF", _state(ODD, pursuits=True, engagement="OFF"), 20)

    assert any(r["dist"] == 1 for r in rows), "the pair never became adjacent"
    assert sum(r["hits"] for r in rows) >= 1, "no hit landed"


@pytest.mark.parametrize("engagement", ["OFF", None], ids=["engagement_off", "engagement_default"])
def test_c_even_distance_real_decisions_print_only(monkeypatch, engagement):
    rows = _run(monkeypatch, f"C: even distance, no injected task, engagement {engagement or 'default'}",
                _state(EVEN, pursuits=False, engagement=engagement), 40)

    assert len(rows) == 40


@pytest.mark.parametrize("engagement", ["ON", None], ids=["engagement_on", "engagement_default"])
def test_d_even_distance_held_pursuit_with_the_engagement_phase_print_only(monkeypatch, engagement):
    """Does the combat-engagement phase run in this harness and write the posture properties (see the trace)?"""
    rows = _run(monkeypatch, f"D: even distance, held pursuits, engagement {engagement or 'default'}",
                _state(EVEN, pursuits=True, engagement=engagement), 20)

    assert len(rows) == 20
