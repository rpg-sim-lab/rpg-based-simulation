"""Real kernel, default flags: a blocker that names no place is no errand, and a full bag still takes its body to town.

TCK-20261117-MATERIAL-AND-PARTNER-BLOCKERS-NAME-A-SUBJECT-NOTHING-CAN-MATCH. The blocker is staged on the body; the town centre is 15 tiles away."""
import pytest

from src.config.profiles import PROD_SMALL
from src.core.builder import V2EntityBuilder
from src.core.state import AuthoritativeState, ItemStack
from src.core.strategic import BlockerState
from src.engine.kernel import Kernel
from src.platform.rng import DeterministicRNG

SEED = 42
TOWN, START = (5.0, 5.0), (20.0, 5.0)


def _kinds_after(kind, *, subject, blocker_kind, items=()):
    body = (V2EntityBuilder(1).kind(kind).location(*START).combat(hp=100, max_hp=100).lifecycle(active=True)
            .inventory(items=list(items))
            .strategic(blockers={"b1": BlockerState(id="b1", kind=blocker_kind, subject=subject)})
            .build())
    state = AuthoritativeState(entities={1: body}, tick=1, seed=SEED, town_center=TOWN)
    kernel = Kernel(profile=PROD_SMALL, state=state, rng=DeterministicRNG(SEED), flags={"no_frame_pacing": True})
    try:
        kinds = set()
        for _ in range(40):  # the body is ready to act from about tick 12
            kernel.tick_once()
            kinds |= {project.kind for project in kernel._state.entities[1].strategic.projects.values()}
        return kinds, kernel._state.entities[1].navigation.position
    finally:
        kernel.shutdown()


@pytest.mark.parametrize("kind", ["human", "wolf"])
def test_a_blocker_with_no_place_starts_no_errand(kind):
    kinds, _ = _kinds_after(kind, subject="moonstone", blocker_kind="material")
    assert "resolve_blocker" not in kinds


@pytest.mark.parametrize("kind", ["human", "wolf"])
def test_a_blocker_that_names_a_place_is_still_walked_to(kind):
    kinds, position = _kinds_after(kind, subject="(26.0, 5.0)", blocker_kind="access")
    assert "resolve_blocker" in kinds
    assert position[0] > START[0]


def test_a_full_bag_still_takes_its_body_to_town_past_a_material_blocker():
    bag = [ItemStack(item_id=f"scrap_{n}", quantity=1) for n in range(20)]
    kinds, position = _kinds_after("human", subject="moonstone", blocker_kind="material", items=bag)
    assert "resolve_blocker" not in kinds
    assert "town_return" in kinds and position[0] < START[0]
