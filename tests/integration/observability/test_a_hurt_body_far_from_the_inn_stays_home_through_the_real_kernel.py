"""TCK-20261117-RECOVER-SCORER-FALLS-BACK-TO-THE-TOWN-CENTRE-AT-ANY-DISTANCE: through the real kernel, at night, a hurt body 190 tiles from the only inn takes up recovering where it is and does not walk to it."""
from __future__ import annotations

from dataclasses import replace

import pytest

pytestmark = pytest.mark.integration

BODY, INN, TICKS = 1, 20003, 80
HOME = (10.0, 10.0)


def test_a_hurt_body_far_from_the_inn_stays_home_at_night():
    from src.config.profiles import PROD_SMALL
    from src.core.builder import V2EntityBuilder
    from src.core.enums import Faction
    from src.core.state import AuthoritativeState, BuildingState
    from src.core.strategic import REST_HERE_TARGET_ID
    from src.engine.executor import LocalSequentialExecutor
    from src.engine.kernel import Kernel
    from src.platform.rng import DeterministicRNG
    from tests.helpers.kernel_pinning import PinnedNormalGovernor

    body = (V2EntityBuilder(BODY).kind("human").location(*HOME).identity(faction=Faction.HERO_GUILD).combat(hp=20, max_hp=100, alive=True, readiness=100.0)
            .lifecycle(active=True).biological(hunger=0.0, sleep_debt=0.0).build())
    body = replace(body, inventory=replace(body.inventory, gold=100))  # it could pay: distance alone decides
    inn = BuildingState(id=INN, kind="inn", position=(200.0, 10.0))
    state = AuthoritativeState(tick=1, seed=42, entities={BODY: body}, buildings={INN: inn}, town_center=HOME, world_time=0)
    kernel = Kernel(profile=PROD_SMALL.model_copy(update={"max_tick_budget_ms": 1e9}), state=state, rng=DeterministicRNG(42), flags={"audit_mode": True, "no_frame_pacing": True},
                    executor=LocalSequentialExecutor(), governor=PinnedNormalGovernor())
    recover_targets, farthest = set(), 0.0
    try:
        for _ in range(TICKS):
            kernel.tick_once()
            ent = kernel.state.entities[BODY]
            farthest = max(farthest, abs(ent.navigation.position[0] - HOME[0]) + abs(ent.navigation.position[1] - HOME[1]))
            strat = ent.strategic
            project = strat.projects.get(strat.current_project_id) if strat.current_project_id else None
            if project is not None and str(getattr(project.kind, "value", project.kind)) == "recover":
                recover_targets.update(o.target for o in project.objectives)
    finally:
        kernel.shutdown()

    assert recover_targets == {REST_HERE_TARGET_ID}, "non-vacuity: the body took up recovering, and only where it stands"
    assert farthest <= 2.0
