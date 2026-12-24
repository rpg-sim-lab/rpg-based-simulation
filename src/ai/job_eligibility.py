"""Who may change to an open job or take one on coming of age (item 6 stage R3c).

It sits in ``src/ai`` so that its one role-number read stays in sight of the name-branch probe.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

from src.content.occupation_roles import role_of
from src.core.enums import EntityRole

if TYPE_CHECKING:
    from src.core.state import IdentityComponent


def may_take_open_job(identity: "IdentityComponent") -> bool:
    """True when the body's occupation may take up work.

    A body with no occupation yet (a newborn) may when its role is citizen: a newborn creature has no occupation either, and only the role keeps it out.
    """
    if not identity.occupation:
        return identity.role == EntityRole.CITIZEN
    role = role_of(identity.occupation)
    return role is not None and role.may_take_open_job
