"""What a flight is expected to cost a body in health: the blows the worst pursuer lands on the way, against the health left. A reading at decision time; nothing
is stored. Of a foe it reads where it stands, how far it reaches, its kind's pace and its band: not its load, its wounds, its health or its attack."""
from __future__ import annotations

from typing import TYPE_CHECKING, Collection, Sequence

from src.core.decision_bids import (
    BidRules,
    Chase,
    ThreatStanding,
    blows_on_the_way,
    expected_blow_share,
)
from src.engine.engagement_hold import attack_interval
from src.engine.legality import LegalityServiceV2
from src.engine.walking_clock import own_pace, seen_pace

if TYPE_CHECKING:
    from src.core.state import AuthoritativeState, EntityState
    from src.engine.decision.danger_reading import DangerThreat


def flight_loss(
    entity: "EntityState", state: "AuthoritativeState", fled: Sequence["DangerThreat"], on_me: Collection[int], rules: BidRules,
) -> float:
    """The expected loss as a multiple of the health left, over the engaged and closing bodies of ``fled``; the one that would cost most counts. A body in
    ``on_me`` has caught up whatever the distance."""
    hunters = [t for t in fled if t.standing in (ThreatStanding.ENGAGED, ThreatStanding.CLOSING)]
    if not hunters:
        return 0.0
    pace = own_pace(entity)
    interval = attack_interval()
    worst = 0.0
    for threat in hunters:
        reach = LegalityServiceV2.effective_attack_range(threat.body, state)
        gap = 0.0 if threat.body.id in on_me else max(0.0, threat.distance - reach)
        blows = blows_on_the_way(Chase(pace, seen_pace(threat.body), gap, max(0.0, reach - threat.distance)), interval, rules)
        worst = max(worst, blows * expected_blow_share(threat.band_gap, rules))
    return worst * entity.combat.max_hp / max(1, entity.combat.hp)
