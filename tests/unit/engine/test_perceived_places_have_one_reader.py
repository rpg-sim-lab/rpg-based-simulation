"""Nothing but the known-places writer reads what it writes (M1 item 4 S1; designer BLOCKER, ruling 5c5f5476 (1); spec F1 is S2's, this is its S1 half).

S1 changes no decision: ``SpatialMemory.known_places`` has no reader, and ``PerceivedPlaces`` (a place the writer perceived) is read only by ``remember``. This static allowlist names every source
file that mentions either, with why. A new file that mentions ``known_places`` or ``PerceivedPlaces`` fails here: it is either a reader (S2's work, with its own proof) or it must join the list
with a reason. The list only grows by a reviewed line."""
import re
from pathlib import Path

TOKENS = re.compile(r"\bknown_places\b|\bPerceivedPlaces\b")
ALLOWED = {
    "src/core/cognition.py": "the typed memory (KnownPlace, PlaceSign, SpatialMemory.known_places and its canonical dict)",
    "src/engine/known_places.py": "the writer (the only module that builds PerceivedPlaces and the only reader of it)",
    "src/engine/checkpoint_fields.py": "the restore row that fills an old checkpoint's empty known_places",
    "src/engine/pipeline.py": "registers the always-on known_places phase",
    "src/engine/access_audit/declarations.py": "declares the known_places phase's access",
    "src/worldbuilding/compiler.py": "calls with_starting_knowledge at the end of a compile (a write)",
    "src/world/births.py": "calls starting_places / with_known_places for a newborn (a write)",
}


def test_only_the_writer_and_its_registrations_mention_known_places():
    found = {}
    for path in sorted(Path("src").rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        if TOKENS.search(text):
            found[path.as_posix()] = True
    assert set(found) == set(ALLOWED), (
        f"files mentioning known_places / PerceivedPlaces: new {sorted(set(found) - set(ALLOWED))}, gone {sorted(set(ALLOWED) - set(found))}. "
        "S1 has no reader: a new mention is a reader (S2, with its own proof) or needs a reviewed allowlist line."
    )


def test_perceived_places_never_enter_the_perception_model_or_the_neighbour_query():
    for rel in ("src/domains/perception/phase.py", "src/engine/perceived_neighbours.py", "src/engine/appraisal.py", "src/ai/goals/perceived_view.py"):
        assert not TOKENS.search(Path(rel).read_text(encoding="utf-8")), rel
