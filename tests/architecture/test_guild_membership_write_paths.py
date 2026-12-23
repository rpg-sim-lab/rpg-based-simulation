"""Guild membership is durable state written only by ApplyPath, never looked up as one id, and gives nothing (item 8 stages 8b and JOIN; ORG-05; owner Q3).

The producers (the join scorer and GuildJoinPhase) emit typed GuildUpdates; ApplyPath is the one writer; the compile seeds the empty halls of a new world.
"""
from __future__ import annotations

import re
from pathlib import Path

_SRC = Path(__file__).parent.parent.parent / "src"

# Files that may name the guild record at all: the record, its plumbing, the one writer, the producers and the shaped view.
_PLUMBING = {
    "src/core/guild_state.py", "src/core/state.py", "src/core/updates.py", "src/core/update_models/world.py", "src/core/worker_protocol.py",
    "src/engine/checkpoint.py", "src/engine/checkpoint_fields.py", "src/engine/executor.py", "src/engine/access_audit/declarations.py",
}
_WRITER = {"src/engine/apply.py", "src/engine/guild_clan_apply.py"}
_SEEDER = {"src/worldbuilding/compiler.py"}
_PRODUCERS = {"src/ai/goals/guild_join_scorer.py", "src/engine/pipeline_phases/guild_join.py"}
_VIEW = {"src/api/presenters/guilds.py", "src/api/schemas.py"}

_NAMES_THE_RECORD = re.compile(r"\.guilds\b|\bguilds=|\bguilds\[|guild_memberships_of|\bGuildState\b|\bGuildMembership\b|\bguild_updates\b")
_ASSIGNS_THE_RECORD = re.compile(r"\.guilds\s*=[^=]|\bguilds\[[^\]]+\]\s*=[^=]|\bguilds=(?!ReadOnlyDict)")


def _rel(path: Path) -> str:
    return path.relative_to(_SRC.parent).as_posix()


def _files_matching(pattern: re.Pattern) -> set:
    return {_rel(p) for p in _SRC.rglob("*.py") if pattern.search(p.read_text(encoding="utf-8"))}


def test_guild_record_written_only_by_apply():
    allowed_to_construct = _WRITER | _SEEDER | _PLUMBING | {"src/ai/goals/guild_join_scorer.py"}
    found = _files_matching(_ASSIGNS_THE_RECORD)
    assert "src/engine/apply.py" in found, "positive control: the scan must see the one writer"
    assert found <= allowed_to_construct, "a new site assigns the guild record; only ApplyPath (and the compile seed) may"
    for producer in _PRODUCERS:
        text = (_SRC.parent / producer).read_text(encoding="utf-8")
        assert not re.search(r"\.guilds\s*(\[[^\]]*\])?\s*=[^=]|guilds=", text), f"{producer} must emit GuildUpdates only"


def test_no_first_match_guild_lookup():
    for path in _SRC.rglob("*.py"):
        for name in re.findall(r"def\s+(\w*guild\w*)\s*\(", path.read_text(encoding="utf-8")):
            assert not re.fullmatch(r"(find|get)_\w*guild\w*_id\w*_for_\w+", name), f"{_rel(path)}: {name} returns one guild id for a person; a person can hold several memberships"


def test_membership_gives_nothing():
    """Q3 = A: no decision, price, service or quest path reads the membership record. Only the files below name it."""
    readers = _files_matching(_NAMES_THE_RECORD)
    assert readers <= _PLUMBING | _WRITER | _SEEDER | _PRODUCERS | _VIEW, f"a new reader of guild membership: {sorted(readers - (_PLUMBING | _WRITER | _SEEDER | _PRODUCERS | _VIEW))}"
