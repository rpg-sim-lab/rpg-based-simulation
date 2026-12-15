"""5-episode Culture Drift acceptance test (E62D / WORLD-CULT-003).

Proves that two regions with different narrative histories produce measurably
different CultureState values and entity motivation deltas.

  calamity_region — 3 calamity events (significance=0.85 each)
  hero_region     — 3 entity_death events labelled HERO (significance=0.8 each); the label adds nothing (item 8 stage 8c)

No engine is started. Derivation uses synthetic NarrativeLedgerEntry objects
grouped by ChronicleGrouper and derived by CultureDeriver.
"""

import pytest

from src.domains.campaigns.state import NarrativeLedgerEntry
from src.domains.chronicle.grouper import ChronicleGrouper
from src.domains.culture.applicator import CulturalBiasApplicator
from src.domains.culture.deriver import CultureDeriver


def _ledger_entry(
    event_type: str,
    significance: float,
    region_id: str,
    episode: int,
    tick: int,
    subject_id: str = "1",
    payload_extra: dict | None = None,
) -> NarrativeLedgerEntry:
    payload = {"region_id": region_id}
    if payload_extra:
        payload.update(payload_extra)
    return NarrativeLedgerEntry(
        episode=episode,
        tick=tick,
        event_type=event_type,
        subject_id=subject_id,
        payload=payload,
        significance=significance,
        entry_id=f"{episode}:{tick}:{event_type}:{subject_id}:{region_id}",
    )


def _build_synthetic_ledger() -> list[NarrativeLedgerEntry]:
    """5 episodes: 3 calamity events in calamity_region, 3 HERO deaths in hero_region."""
    entries = []
    for episode in range(3):
        entries.append(_ledger_entry(
            event_type="calamity",
            significance=0.85,
            region_id="calamity_region",
            episode=episode,
            tick=50,
        ))
        entries.append(_ledger_entry(
            event_type="entity_death",
            significance=0.8,
            region_id="hero_region",
            episode=episode,
            tick=80,
            subject_id=str(episode + 10),
            payload_extra={"entity_role": "HERO"},
        ))
    return entries


@pytest.mark.integration
def test_a_calamity_region_drifts_and_a_region_of_hero_labelled_deaths_does_not():
    """Calamity region develops fatalism; labelled deaths add no culture, so hero_region derives nothing (item 8 stage 8c)."""
    entries = _build_synthetic_ledger()
    hierarchy = ChronicleGrouper().group(entries)
    cultures = CultureDeriver.derive(hierarchy)

    assert "calamity_region" in cultures, "calamity_region must be in derived cultures"
    assert cultures["calamity_region"].fatalism > 0.3
    assert cultures["calamity_region"].hero_veneration == 0.0
    hero_cs = cultures.get("hero_region")
    assert hero_cs is None or (hero_cs.fatalism == 0.0 and hero_cs.hero_veneration == 0.0)


@pytest.mark.integration
def test_calamity_region_has_a_caution_delta_and_labelled_deaths_have_none():
    """Caution-tag motivation delta exists for the calamity region; a region of labelled deaths derives no culture."""
    entries = _build_synthetic_ledger()
    hierarchy = ChronicleGrouper().group(entries)
    cultures = CultureDeriver.derive(hierarchy)

    calamity_delta = CulturalBiasApplicator.compute_culture_delta(cultures["calamity_region"], ["caution"])
    assert calamity_delta > 0.1
    assert "hero_region" not in cultures
