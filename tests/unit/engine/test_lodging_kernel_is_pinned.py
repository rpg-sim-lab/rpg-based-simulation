"""TCK-20261116-A-TEST-KERNEL-DOES-NOT-DEGRADE-BECAUSE-AN-EARLIER-TEST-USED-MEMORY: the lodging test kernel does not read the process's live memory.

The default governor derives its tier from the process RSS against ``max_ram_mb``. A whole-tree AST scan in an earlier test raised the RSS for good, so the next kernel
started DEGRADED and decided less often (a decision count of 1 where a test of this kernel needs 2). The helper pins ``PinnedNormalGovernor`` by default. Here the RSS signal is
raised above the profile's ``max_ram_mb`` directly, so no heavy run is needed."""
from __future__ import annotations

from dataclasses import replace

import pytest

from src.core.builder import V2EntityBuilder
from src.core.enums import Faction
from src.core.state import TaskComponent
from src.engine.tactical import TacticalDecisionSystem
from src.engine.observability import SignalCollector
from tests.unit.engine.lodging_kernel import REACH, hero, kernel, profile


@pytest.fixture
def huge_rss(monkeypatch):
    """What the process looks like after a large scan: the sampled RSS far above the profile's limit."""
    over = profile().max_ram_mb * 20.0
    monkeypatch.setattr(SignalCollector, "collect_platform_signals", lambda self, tick, interval_override=None: {"rss_mb": over, "memory_trend": 0.0})


def test_the_helper_kernel_stays_normal_when_the_process_rss_is_over_the_profile_limit(huge_rss):
    k = kernel([hero(1, REACH[0])])
    try:
        for _ in range(3):
            k.tick_once()
        assert k._status.current_mode.name == "NORMAL"
    finally:
        k.shutdown()


def test_a_caller_can_still_pass_its_own_governor(huge_rss):
    from src.engine.governor import ResourceGovernor
    own = ResourceGovernor()
    k = kernel([hero(1, REACH[0])], governor=own)
    try:
        assert k._governor is own
    finally:
        k.shutdown()


def test_a_hurt_body_beside_an_attacker_decides_at_least_twice_with_the_rss_over_the_limit(huge_rss, monkeypatch):
    """The scene that first failed, run under the raised RSS: a DEGRADED kernel decided it only once in 16 ticks."""
    decisions = []
    real = TacticalDecisionSystem.evaluate_entity_intent

    def spy(state, entity, *a, **kw):
        if entity.id == 1:
            decisions.append(state.tick)
        return real(state, entity, *a, **kw)

    monkeypatch.setattr(TacticalDecisionSystem, "evaluate_entity_intent", staticmethod(spy))
    me = hero(1, (15.0, 15.0), debt=0.0, action=None, project=False)
    me = replace(me, combat=replace(me.combat, hp=8, max_hp=100, def_stat=50))
    foe = (V2EntityBuilder(2).kind("MONSTER").location(15.0, 16.0).identity(faction=Faction.MONSTER_HORDE)
           .combat(hp=300, max_hp=300, atk=1, def_stat=5, alive=True, readiness=100.0).lifecycle(active=True).build())
    foe = replace(foe, task=TaskComponent(work_kind="ENTITY_ACT", payload={"action": "ATTACK", "target_id": 1}))
    k = kernel([me, foe])
    try:
        for _ in range(16):
            k.tick_once()
    finally:
        k.shutdown()
    assert len(decisions) >= 2, f"decided at ticks {decisions}"
