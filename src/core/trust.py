"""The one scale for trust in another body (``SocialComponent.trust_history``).

Trust is stored from -1.0 (total distrust) to 1.0 (total trust). A stranger is 0.0, "no opinion". A rule that works from 0 to 1 asks for the share, ``(trust + 1) / 2``,
so a stranger reads one half. These numbers define what a stored value means; they are not tuning. Readers ask by holder, so none of them keeps a default of its own."""
from __future__ import annotations

from typing import TYPE_CHECKING, AbstractSet, Mapping

if TYPE_CHECKING:
    from src.core.state import EntityState


def as_share(value: float) -> float:
    """A value on the -1..1 scale as a share from 0 to 1."""
    return (value + 1.0) / 2.0


def stored_trust(record: Mapping[int, float], other_id: int) -> float:
    """The stored value for ``other_id`` in a trust record; a stranger is 0."""
    return record.get(other_id, 0.0)


def known_ids(holder: "EntityState") -> AbstractSet[int]:
    """The ids ``holder`` has a stored trust value for, in the record's order."""
    return holder.social.trust_history.keys()


def trust_in(holder: "EntityState", other_id: int) -> float:
    """``holder``'s trust in ``other_id`` on the stored scale."""
    return stored_trust(holder.social.trust_history, other_id)


def trust_share_in(holder: "EntityState", other_id: int) -> float:
    """``holder``'s trust in ``other_id`` as a share."""
    return as_share(trust_in(holder, other_id))


def regard_in(holder: "EntityState", other_id: int) -> float:
    """The sentiment of ``holder``'s bond with ``other_id`` when there is one, else its trust, on the stored scale."""
    bond = holder.social.bonds.get(other_id)
    if bond:
        return bond.sentiment
    return trust_in(holder, other_id)


def regard_share_in(holder: "EntityState", other_id: int) -> float:
    """``regard_in`` as a share."""
    return as_share(regard_in(holder, other_id))


def moved(value: float, delta: float) -> float:
    """``value`` changed by ``delta``, kept on the scale."""
    return max(-1.0, min(1.0, value + delta))
