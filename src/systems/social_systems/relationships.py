# Compliance IDs: SOC-193, SOC-194, SOC-195, SOC-196, SOC-217, SOC-248
from __future__ import annotations
from typing import Dict, Any, TYPE_CHECKING
from src.core.state import SocialComponent
from src.core.models.social import RelationshipRole
from src.core.social_counts import add_rejection_counts
from src.core.trust import moved, stored_trust

if TYPE_CHECKING:
    from src.core.updates import SocialUpdate

class RelationshipService:
    """
    Authoritative service for directed social bonds between entities.
    In V2, these are stored in each entity's SocialComponent.
    """

    # Logic ID: SOC-248 (TCK-20260907-SOCIALBOND-ROLE-WRITE-PATH). Mirrors appraisal.py's
    # own real, already-established TOTAL_DISTRUST extreme-sentiment bound (`bond.sentiment
    # < -0.8`) rather than inventing an unrelated threshold -- a sustained, extreme sentiment
    # swing in either direction is exactly as significant here as it already is there.
    FRIEND_SENTIMENT_THRESHOLD: float = 0.8
    RIVAL_SENTIMENT_THRESHOLD: float = -0.8

    @staticmethod
    def process_update(social: SocialComponent, update: SocialUpdate) -> SocialComponent:
        """
        Authoritatively apply deltas to social histories.
        Logic ID: SOC-217 (Social updates are authoritative / not direct mutation)
        """
        from dataclasses import replace
        
        new_trust = dict(social.trust_history)
        new_fam = dict(social.familiarity_history)
        new_grudge = dict(social.grudge_history)

        # Apply deltas with clamping (-1.0 to 1.0 or 0.0 to 1.0)
        for eid, delta in update.trust_delta.items():
            # Logic ID: SOC-196 (Trust/sentiment changes through interaction evidence)
            new_trust[eid] = moved(stored_trust(new_trust, eid), delta)
            
        for eid, delta in update.familiarity_delta.items():
            # Logic ID: SOC-195 (Familiarity changes through interaction evidence)
            new_fam[eid] = max(0.0, min(1.0, new_fam.get(eid, 0.0) + delta))
            
        for eid, delta in update.grudge_delta.items():
            new_grudge[eid] = max(0.0, min(5.0, new_grudge.get(eid, 0.0) + delta))

        from src.core.state import SocialBond
        new_bonds = dict(social.bonds)
        for b_upd in update.bond_updates:
            tid = b_upd.target_id
            bond = new_bonds.get(tid, SocialBond(target_id=tid))
            new_sentiment = max(-1.0, min(1.0, bond.sentiment + b_upd.sentiment_delta))

            # Logic ID: SOC-248. role_set (explicit) always wins. Otherwise, only a real
            # sentiment change (b_upd.sentiment_delta != 0) can promote role -- a
            # familiarity-only/tick-only update must never silently reset an existing role,
            # exactly like last_interaction_tick_set's own set-if-provided semantics
            # (TCK-20260824-RELATIONSHIP-ROLE-FIELD's own precedent). Promotion is one-way
            # per crossing: a sentiment change that doesn't reach either extreme leaves the
            # existing role untouched rather than demoting it back to NEUTRAL.
            if b_upd.role_set is not None:
                new_role = b_upd.role_set
            elif b_upd.sentiment_delta != 0:
                if new_sentiment >= RelationshipService.FRIEND_SENTIMENT_THRESHOLD:
                    new_role = RelationshipRole.FRIEND
                elif new_sentiment <= RelationshipService.RIVAL_SENTIMENT_THRESHOLD:
                    new_role = RelationshipRole.RIVAL
                else:
                    new_role = bond.role
            else:
                new_role = bond.role

            new_bonds[tid] = replace(
                bond,
                familiarity=max(0.0, min(1.0, bond.familiarity + b_upd.familiarity_delta)),
                sentiment=new_sentiment,
                last_interaction_tick=b_upd.last_interaction_tick_set if b_upd.last_interaction_tick_set is not None else bond.last_interaction_tick,
                role=new_role
            )

        new_nemesis = set(social.nemesis_ids)
        new_nemesis.update(update.nemesis_promotion)

        new_regional_rep = dict(social.regional_reputation)
        for rid, delta in update.regional_reputation_delta.items():
            new_regional_rep[rid] = max(0.0, min(2.0, new_regional_rep.get(rid, 0.0) + delta))

        new_combat_loss = dict(social.combat_loss_counts)
        for eid, count in update.combat_loss_delta.items():
            new_combat_loss[eid] = new_combat_loss.get(eid, 0) + count

        return replace(
            social,
            trust_history=new_trust,
            familiarity_history=new_fam,
            grudge_history=new_grudge,
            bonds=new_bonds,
            nemesis_ids=new_nemesis,
            regional_reputation=new_regional_rep,
            combat_loss_counts=new_combat_loss,
            betrayal_count=social.betrayal_count + update.betrayal_increment,
            # Logic ID: SOC-193 (Public reputation and private relationship are separate)
            public_reputation=update.reputation_set if update.reputation_set is not None else (
                max(0.0, min(2.0, social.public_reputation + update.heroism_delta - update.notoriety_delta))
            ),
            heroism_score=social.heroism_score + update.heroism_delta,
            notoriety_score=social.notoriety_score + update.notoriety_delta,
            last_offer_tick=update.last_offer_tick_set if update.last_offer_tick_set is not None else social.last_offer_tick,
            rejection_count=add_rejection_counts(social.rejection_count, update.rejection_increment)
        )
