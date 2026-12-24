"""
TCK-20261224-RESPAWNED-BODIES-AND-BOSSES-ARE-MADE-WITHOUT-A-PERSONALITY

`EntityState.to_readonly()` and the apply step's fast copies rebuild components by hand, and the kernel keeps the rebuilt bodies, so a field
left out of a rebuild is lost from the world. Every init field of every rebuilt component is filled here, taken from the dataclass field
list, so a field added later fails this test until the rebuild carries it.
"""
from __future__ import annotations

from dataclasses import fields

import pytest

from src.core.state import (
    CombatComponent,
    EntityState,
    EquipmentComponent,
    IdentityComponent,
    InventoryComponent,
    NavigationComponent,
    StaminaComponent,
)
from src.engine.apply import ApplyPath

# The read-only view empties status effects on purpose when wounds or scars are still lists:
# TCK-20261224-THE-READ-ONLY-VIEW-EMPTIES-STATUS-EFFECTS-AND-THE-KERNEL-KEEPS-THE-VIEW.
_DROPPED_ON_PURPOSE = {(CombatComponent, "status_effects")}


def _names(cls) -> list[str]:
    return [f.name for f in fields(cls) if f.init and not f.name.startswith("_")]


def _filled(component):
    """`component` with every init field set to a value unlike its default; containers stay the plain mutable kind, which triggers a rebuild."""
    for name in _names(type(component)):
        default = getattr(component, name)
        if isinstance(default, list):
            value = ["x"]
        elif isinstance(default, dict):
            value = {"x": 1}
        elif isinstance(default, (set, frozenset)):
            value = {"x"}
        else:
            value = object()
        object.__setattr__(component, name, value)
    return component


def _plain(value):
    if isinstance(value, (list, tuple)):
        return list(value)
    if isinstance(value, dict):
        return dict(value)
    if isinstance(value, (set, frozenset)):
        return set(value)
    return value


def _assert_kept(before, after, replaced: tuple[str, ...] = ()) -> None:
    cls = type(before)
    lost = [name for name in _names(cls)
            if name not in replaced and (cls, name) not in _DROPPED_ON_PURPOSE and _plain(getattr(after, name)) != _plain(getattr(before, name))]
    assert not lost, f"{cls.__name__} rebuild loses {lost}"


@pytest.mark.parametrize("name,cls", [
    ("identity", IdentityComponent), ("inventory", InventoryComponent), ("combat", CombatComponent), ("equipment", EquipmentComponent),
])
def test_the_read_only_view_keeps_every_field_of_a_rebuilt_component(name, cls):
    component = _filled(cls())
    body = EntityState(id=1, kind="goblin", **{name: component})
    after = getattr(body.to_readonly(), name)
    assert after is not component, "the component was not rebuilt, so this proves nothing"
    _assert_kept(component, after)


def test_the_fast_identity_copy_keeps_every_field():
    component = _filled(IdentityComponent())
    _assert_kept(component, ApplyPath._fast_replace_identity(component, ()), replaced=("latest_intent_results",))


def test_the_fast_navigation_copy_keeps_every_field():
    component = _filled(NavigationComponent())
    _assert_kept(component, ApplyPath._fast_replace_navigation(component, (1.0, 2.0), "r"), replaced=("position", "region_id"))


def test_the_fast_stamina_copy_keeps_every_field():
    component = _filled(StaminaComponent())
    _assert_kept(component, ApplyPath._fast_replace_stamina(component, 1.0), replaced=("current",))


_REBUILT = ("identity", "inventory", "combat", "equipment")


def _marked_body() -> EntityState:
    """A body whose every init field other than the hand-rebuilt components carries a value of its own."""
    body = EntityState(id=1, kind="goblin")
    for name in _names(EntityState):
        if name not in _REBUILT:
            object.__setattr__(body, name, object())
    return body


@pytest.mark.parametrize("copy", [EntityState.to_readonly, lambda body: ApplyPath._fast_replace_entity(body, {})], ids=["read_only", "fast_copy"])
def test_a_rebuilt_body_keeps_every_field(copy):
    body = _marked_body()
    after = copy(body)
    assert after is not body
    lost = [name for name in _names(EntityState) if name not in _REBUILT and getattr(after, name) is not getattr(body, name)]
    assert not lost, f"EntityState rebuild loses {lost}"
