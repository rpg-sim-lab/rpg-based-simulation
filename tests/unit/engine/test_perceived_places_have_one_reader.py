"""Nothing but the known-places writer reads what it writes (M1 item 4 S1; designer BLOCKER, ruling 5c5f5476 (1)), sharpened in S2a.

OWNER-APPROVED TEST CHANGE (asked #1045 7509610684, answered 7510347234, FC "Sharpen it"): the S1 guard matched the NAME ``known_places``, which every reader of the S2a readers
(``known_place_of``, ``known_place``, ``known_places_of`` in ``src/engine/known_places.py``) must import, so it could not pass once a decision site read through them. The purpose is unchanged: a
decision never reads the record store directly. So the guard now forbids ATTRIBUTE access to ``.known_places`` (the store on a spatial memory) outside the typed memory and the writer, imports allowed,
and keeps the ``PerceivedPlaces`` allowlist (the writer's own typed output) as it was. A new reader needs no list edit; a direct dict read is still caught (what the three sites fixed in S2a were).
"""
import ast
import re
from pathlib import Path

PERCEIVED = re.compile(r"\bPerceivedPlaces\b")
PERCEIVED_ALLOWED = {
    "src/engine/known_places.py": "the writer (the only module that builds PerceivedPlaces and the only reader of it)",
}
STORE_ACCESS_ALLOWED = {
    "src/core/cognition.py": "the typed memory (SpatialMemory.known_places and its canonical dict)",
    "src/engine/known_places.py": "the writer and its readers (known_place, known_places_of, known_place_of, known_nodes_view)",
}
PERCEPTION_READERS = ("src/domains/perception/phase.py", "src/engine/perceived_neighbours.py", "src/engine/appraisal.py", "src/engine/body_verdicts.py", "src/ai/goals/perceived_view.py")


def _store_accesses(path: Path):
    return [n.lineno for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))) if isinstance(n, ast.Attribute) and n.attr == "known_places"]


def test_only_the_typed_memory_and_the_writer_access_the_known_places_store():
    found = {p.as_posix(): _store_accesses(p) for p in sorted(Path("src").rglob("*.py"))}
    found = {k: v for k, v in found.items() if v}
    assert set(found) <= set(STORE_ACCESS_ALLOWED), (
        f"files reading the `.known_places` store directly: {sorted(set(found) - set(STORE_ACCESS_ALLOWED))}. "
        "Read through known_place / known_places_of / known_place_of (src/engine/known_places.py); imports are allowed, attribute access is not."
    )


def test_only_the_writer_mentions_perceived_places():
    found = {p.as_posix() for p in sorted(Path("src").rglob("*.py")) if PERCEIVED.search(p.read_text(encoding="utf-8"))}
    assert found == set(PERCEIVED_ALLOWED), f"files mentioning PerceivedPlaces: new {sorted(found - set(PERCEIVED_ALLOWED))}, gone {sorted(set(PERCEIVED_ALLOWED) - found)}"


def test_perceived_places_never_enter_the_perception_model_or_the_neighbour_query():
    for rel in PERCEPTION_READERS:
        text = Path(rel).read_text(encoding="utf-8")
        assert not PERCEIVED.search(text) and not _store_accesses(Path(rel)), rel
