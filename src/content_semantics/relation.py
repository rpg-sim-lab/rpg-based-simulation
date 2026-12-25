# Compliance IDs: WORLD-SEM-003, WORLD-SEM-004
from __future__ import annotations

import logging
from typing import Dict, List, Optional, Set, Tuple
from pydantic import BaseModel, Field, ConfigDict

from src.content.repository import CatalogRepository
from src.content.schema import FactionRelationshipDefinition, PerspectiveDefinition, SpeciesRelationRecord

logger = logging.getLogger(__name__)

# The labels a species entry can raise. Any other label ("ally", "protected", "opportunity", "ignored",
# "prey", or a future one) is left alone. Do not default a missing label to rank 0: a species entry would
# then turn a perspective-declared ally hostile (test_species_relations_never_overrides_ally_label).
_SPECIES_LABEL_LADDER_RANK = {"neutral": 0, "threat": 1, "intruder": 1, "enemy": 2}


class RelationContext(BaseModel):
    """Contextual parameters used to project dynamic relationship states."""
    model_config = ConfigDict(arbitrary_types_allowed=True)

    distance: Optional[float] = None
    location: Optional[str] = None
    intruding: Optional[bool] = None
    combat_engaged: Optional[bool] = None
    target_species: Optional[str] = None
    source_species: Optional[str] = None


class RelationProjection(BaseModel):
    """Result of relationship label projection."""
    model_config = ConfigDict(arbitrary_types_allowed=True)

    label: str
    axes: Dict[str, str] = Field(default_factory=dict)
    confidence: float = 1.0
    relationship_model: Optional[str] = None
    source_records: List[str] = Field(default_factory=list)


class RelationLookup:
    """First-match indexes over the catalog's perspective / faction-relationship / species-relation tables.

    The hot path (``is_hostile_compat`` per pair per tick) used to scan these tables linearly, several
    times per call, to find the first record matching a key. The tables do not change after
    ``load_all``, so each lookup is built once. Every index keeps the FIRST record per key in table
    iteration order (``setdefault``), which is exactly the record the linear scan returned, so a
    lookup and a scan can never disagree (``tests/unit/content_semantics/test_relation_lookup_matches_scan.py``).

    The index is rebuilt when a table object or its size changes (tests inject fixtures into copies of
    the repo); a same-size in-place replacement of an existing key is not detected, and the catalog
    does not do that.
    """

    def __init__(self, repo: CatalogRepository) -> None:
        self._repo = repo
        self._signature: Optional[Tuple[Tuple[object, ...], Tuple[int, ...]]] = None
        self._by_chosen_faction: Dict[str, PerspectiveDefinition] = {}
        self._has_perspective_key: Set[str] = set()
        self._relationship: Dict[Tuple[str, str], FactionRelationshipDefinition] = {}
        self._species_relation: Dict[Tuple[str, str], SpeciesRelationRecord] = {}

    def _current_signature(self) -> tuple:
        # The tables themselves (not ``id()``) so a reloaded table that reuses a freed id cannot match.
        r = self._repo
        return (r.perspectives, r.faction_relationships, r.species_relations)

    def _signature_matches(self, other: tuple) -> bool:
        mine = self._signature
        if mine is None:
            return False
        return all(a is b for a, b in zip(mine[0], other)) and mine[1] == tuple(len(t) for t in other)

    def _ensure(self) -> None:
        tables = self._current_signature()
        if self._signature_matches(tables):
            return
        r = self._repo
        by_chosen: Dict[str, PerspectiveDefinition] = {}
        keys: Set[str] = set()
        for p in r.perspectives.values():
            by_chosen.setdefault(p.chosen_faction, p)
            keys.add(p.chosen_faction)
            keys.add(p.id)
        rel: Dict[Tuple[str, str], FactionRelationshipDefinition] = {}
        for fr in r.faction_relationships.values():
            rel.setdefault((fr.source_faction, fr.target_faction), fr)
        spec: Dict[Tuple[str, str], SpeciesRelationRecord] = {}
        for sr in r.species_relations.values():
            spec.setdefault((sr.source_species, sr.target_species), sr)
        self._by_chosen_faction = by_chosen
        self._has_perspective_key = keys
        self._relationship = rel
        self._species_relation = spec
        self._signature = (tables, tuple(len(t) for t in tables))

    def perspective_for(self, perspective_id: str) -> Optional[PerspectiveDefinition]:
        """``repo.get_perspective(id)``, else the first perspective whose ``chosen_faction`` is ``id``."""
        self._ensure()
        found = self._repo.perspectives.get(perspective_id)
        if found:
            return found
        return self._by_chosen_faction.get(perspective_id)

    def perspective_id_for_faction(self, faction_id: str) -> str:
        """Id of the first perspective choosing ``faction_id``; ``faction_id`` itself when none does."""
        self._ensure()
        p = self._by_chosen_faction.get(faction_id)
        return p.id if p is not None else faction_id

    def has_perspective(self, faction_id: str) -> bool:
        """Some perspective has ``chosen_faction == faction_id`` or ``id == faction_id``."""
        self._ensure()
        return faction_id in self._has_perspective_key

    def relationship(self, source_faction_id: str, target_faction_id: str) -> Optional[FactionRelationshipDefinition]:
        """The first faction relationship from ``source_faction_id`` to ``target_faction_id``, else None."""
        self._ensure()
        return self._relationship.get((source_faction_id, target_faction_id))

    def species_relation(self, source_species: str, target_species: str) -> Optional[SpeciesRelationRecord]:
        """The first species relation from ``source_species`` to ``target_species``, else None."""
        self._ensure()
        return self._species_relation.get((source_species, target_species))


class RelationProjectionService:
    """
    Projects relationship labels between factions using perspectives
    and faction relationship definitions.
    """

    def __init__(self, repo: CatalogRepository) -> None:
        self.repo = repo
        self.lookup = RelationLookup(repo)

    def project_relation(
        self,
        perspective_id: str,
        source_faction_id: str,
        target_faction_id: str,
        context: Optional[RelationContext] = None,
    ) -> RelationProjection:
        """
        Projects relationship label from a given perspective point of view
        between a source faction and target faction.
        """
        source_records: List[str] = []
        axes: Dict[str, str] = {}
        relationship_model: Optional[str] = None
        confidence = 1.0

        # 1. Resolve perspective
        perspective = self.lookup.perspective_for(perspective_id)

        if perspective:
            source_records.append(f"perspective:{perspective.id}")

        # 2. Resolve faction relationship
        relationship = self.lookup.relationship(source_faction_id, target_faction_id)

        if relationship:
            source_records.append(f"faction_relationship:{relationship.id}")
            axes = dict(relationship.axes)
            relationship_model = relationship.relationship_model

        # 3. Determine label
        label = None

        # Check perspective projected labels first
        if perspective:
            labels_dict = perspective.projected_labels or {}
            for group_name, factions in labels_dict.items():
                if target_faction_id in factions:
                    if group_name == "ally_groups":
                        label = "ally"
                    elif group_name == "hostile_groups":
                        label = "enemy"
                    elif group_name == "neutral_groups":
                        label = "neutral"
                    elif group_name == "contextual_threat_groups":
                        label = "threat"
                    elif group_name == "contextual_intruder_groups":
                        if context is not None and context.intruding is False:
                            label = "neutral"
                        else:
                            label = "intruder"
                    elif group_name == "opportunity_groups":
                        label = "opportunity"
                    elif group_name == "threat_groups":
                        label = "threat"
                    elif group_name == "ignored_groups":
                        label = "ignored"
                    elif group_name == "protected_groups":
                        label = "protected"
                    elif group_name == "trade_groups":
                        label = "neutral"
                    elif group_name == "prey_or_threat_by_context":
                        if context and (context.combat_engaged or (context.distance is not None and context.distance <= 5.0)):
                            label = "threat"
                        else:
                            label = "prey"
                    break

        # Check relationship axes if perspective did not resolve a label
        if not label and relationship:
            hostility = axes.get("hostility", "none")
            if hostility == "high":
                label = "enemy"
            elif hostility == "medium":
                label = "enemy"
            elif hostility in ("medium_contextual", "high_contextual", "low_base_contextual"):
                if context and context.combat_engaged:
                    label = "enemy"
                elif context and context.intruding:
                    label = "threat"
                elif context and context.distance is not None and context.distance <= 5.0:
                    label = "threat"
                else:
                    label = "threat"
            elif axes.get("territorial_conflict") == "high_if_intruding":
                if context and context.intruding:
                    label = "intruder"
                else:
                    label = "neutral"
            else:
                label = "neutral"

        # 3.5 Fallback to legacy semantics. It runs before the species step, so that step only ever raises.
        from_fallback = False
        if not label:
            from_fallback = True
            from src.content_semantics.faction import FactionSemanticsService
            legacy_service = FactionSemanticsService(self.repo)
            is_legacy_hostile = legacy_service.is_hostile(source_faction_id, target_faction_id)
            label = "enemy" if is_legacy_hostile else "neutral"

        # 4. Species-hostility escalation (upgrade-only). The records name what decided the label.
        raised = self._species_escalation(label, source_faction_id, target_faction_id, context)
        if raised:
            label, species_record_id = raised
            source_records.append(f"species_relationship:{species_record_id}")
        elif from_fallback:
            confidence = 0.5
            source_records.append("legacy_fallback")

        return RelationProjection(
            label=label,
            axes=axes,
            confidence=confidence,
            relationship_model=relationship_model,
            source_records=source_records,
        )

    def _species_escalation(
        self,
        label: str,
        source_faction_id: str,
        target_faction_id: str,
        context: Optional[RelationContext],
    ) -> Optional[Tuple[str, str]]:
        """The raised label and the species record id, or None when the species entry raises nothing.

        A same-faction pair is never raised (Friendly Fire law, docs/mechanics/02_combat_laws.md), and
        only a label on the ladder can be: fail-closed, see ``_SPECIES_LABEL_LADDER_RANK``.
        """
        if (
            source_faction_id == target_faction_id
            or not (context and context.source_species and context.target_species)
            or label not in _SPECIES_LABEL_LADDER_RANK
        ):
            return None
        species_rel = self.lookup.species_relation(context.source_species, context.target_species)
        if not species_rel:
            return None
        species_hostility = species_rel.axes.get("hostility", "none")
        current_rank = _SPECIES_LABEL_LADDER_RANK[label]
        if species_hostility == "high" and current_rank < 2:
            return "enemy", species_rel.id
        if species_hostility in ("medium", "medium_contextual", "high_contextual", "low_base_contextual") and current_rank < 1:
            return "threat", species_rel.id
        return None
