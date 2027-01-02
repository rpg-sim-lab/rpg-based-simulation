"""`export-runtime --names` (`TCK-20270102-THE-EXPORT-CARRIES-NAMES-AND-ALIASES`; ADR D26).

`names.json` is the opt-in file with every registry key's aliases, English name, safety class and fallback. No flag, no file, and the manifest and every PNG are byte-identical either way.
The real release is exported to show that the names of the written rule reach their pictures; a made-up catalogue covers a target without a picture.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from tests.visual_assets import adopted_facts as af
from tests.visual_assets.store import adoption_support as s
from visual_assets.store import cli, config
from visual_assets.store.build import exporter
from visual_assets.store.catalog.registry import load_registry
from visual_assets.store.contracts import RuntimeManifest, parse_record
from visual_assets.store.contracts.names import RuntimeNameEntry, RuntimeNames
from visual_assets.store.release import assemble_release
from visual_assets.store.runtime_export import export_runtime

PICTURED, UNPICTURED, LABELLED = "fixture.rehearsal.rock", "fixture.rehearsal.tree", "fixture.rehearsal.mark"
HASH = "sha256:" + "0" * 64


def _export_real(out, **kwargs):
    export_runtime("pilot", af.LATEST_RELEASE_ID, out, names=True, **kwargs)
    return (
        parse_record(RuntimeNames, (out / "names.json").read_bytes()),
        parse_record(RuntimeManifest, (out / "runtime_manifest.json").read_bytes()),
    )


def test_the_real_release_leads_recorded_names_to_their_pictures_by_the_written_rule(tmp_path):
    names, manifest = _export_real(tmp_path / "out")
    keys = {e.visual_key for e in names.entries}
    by_alias = {alias: e.visual_key for e in names.entries for alias in e.aliases}
    pictured = {e.visual_key for e in manifest.entries}
    for prefix, name, expected in (
        ("terrain.", "plain", "terrain.grassland"), ("terrain.", "ruin", "terrain.ruins"), ("terrain.", "river", "terrain.shallow_water"),
        ("icon.building.", "shop", "icon.building.store"), ("icon.building.", "guild_hall", "icon.building.guild"), ("icon.marker.", "camp", "icon.marker.enemy_camp"),
        ("icon.marker.", "dungeon", "icon.marker.dungeon_entrance"), ("icon.marker.", "lair", "icon.marker.boss_arena"),
    ):
        key = prefix + name.lower().replace(" ", "_").replace("-", "_")
        target = key if key in keys else by_alias[key]
        assert target == expected and target in pictured, name


def test_the_real_file_holds_every_key_and_alias_once_with_the_registry_s_values(tmp_path):
    names, manifest = _export_real(tmp_path / "out")
    registry = load_registry(config.CATALOG_ROOT / "definitions" / "visual_keys.yaml")
    assert names.registry_hash == manifest.registry_hash == registry.file_hash
    assert [e.visual_key for e in names.entries] == sorted(registry.keys)
    assert {alias: e.visual_key for e in names.entries for alias in e.aliases} == dict(registry.aliases)
    assert sum(len(e.aliases) for e in names.entries) == len(registry.aliases)
    for entry in names.entries:
        definition = registry.keys[entry.visual_key]
        assert (entry.label, entry.safety_class, entry.fallback) == (definition.label, definition.safety_class, definition.fallback)
        assert (b'"label"' in entry.model_dump_json().encode()) == (definition.label is not None)


@pytest.fixture
def catalog(env):
    """Three keys: one with a picture, one optional key without (the alias target), one with an English name and no picture."""
    s.CALLS.clear()
    s.write_export_config(env.catalog)
    s.write_store_format(env.catalog)
    text = "\n".join([
        "record_type: visual_key_registry", "schema_version: 1", "keys:",
        f"  - {{key: {PICTURED}, family: terrain, description: synthetic pictured, variant_axes: [], optional: false}}",
        f"  - {{key: {UNPICTURED}, family: terrain, description: synthetic unpictured, variant_axes: [], optional: true, safety_class: identifying, fallback: {{kind: text, text: the name as text}}}}",
        f"  - {{key: {LABELLED}, family: terrain, description: synthetic labelled, variant_axes: [], optional: true, label: Mark}}",
        "aliases:",
        "  - {alias: fixture.rehearsal.wood, target: " + UNPICTURED + "}",
        "  - {alias: fixture.rehearsal.grove, target: " + UNPICTURED + "}",
    ])
    path = env.catalog / "definitions" / "visual_keys.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n")
    registry = load_registry(path, allow_fixture_namespace=True)
    rock = s.make_intake(env.tmp, 17)
    s.do_adopt(rock.intake_id, source_asset_id="rock", visual_key=PICTURED, registry=registry)
    exporter.build(renderer=s.HashRenderer())
    assemble_release("pilot", release_id="rc-0001", allow_fixture_namespace=True)
    return env


def test_the_opt_in_export_adds_names_json_and_changes_nothing_else_and_is_repeatable(catalog):
    plain, one, two = catalog.tmp / "plain", catalog.tmp / "one", catalog.tmp / "two"
    export_runtime("pilot", "rc-0001", plain, allow_fixture_namespace=True)
    export_runtime("pilot", "rc-0001", one, allow_fixture_namespace=True, names=True)
    export_runtime("pilot", "rc-0001", two, allow_fixture_namespace=True, names=True)
    assert not (plain / "names.json").exists(), "no flag, no file"
    assert sorted(p.name for p in one.iterdir()) == sorted([*(p.name for p in plain.iterdir()), "names.json"])
    for path in plain.iterdir():
        assert (one / path.name).read_bytes() == path.read_bytes(), path.name
    assert (one / "names.json").read_bytes() == (two / "names.json").read_bytes()


def test_an_alias_of_a_target_without_a_picture_is_listed_with_its_fallback(catalog):
    out = catalog.tmp / "out"
    export_runtime("pilot", "rc-0001", out, allow_fixture_namespace=True, names=True)
    names = parse_record(RuntimeNames, (out / "names.json").read_bytes())
    manifest = parse_record(RuntimeManifest, (out / "runtime_manifest.json").read_bytes())
    assert [e.visual_key for e in manifest.entries] == [PICTURED]
    entries = {e.visual_key: e for e in names.entries}
    assert list(entries) == [LABELLED, PICTURED, UNPICTURED]
    target = entries[UNPICTURED]
    assert target.aliases == ("fixture.rehearsal.grove", "fixture.rehearsal.wood")
    assert target.safety_class == "identifying" and target.fallback.model_dump() == {"kind": "text", "text": "the name as text"}
    assert entries[LABELLED].label == "Mark" and entries[PICTURED].label is None
    assert entries[PICTURED].model_dump() == {"visual_key": PICTURED, "aliases": ()}  # no label, class or fallback field at all


def _record(*entries: tuple[str, tuple[str, ...]]) -> RuntimeNames:
    return RuntimeNames(
        record_type="runtime_names", schema_version=1, catalog_id="pilot", release_id="rc-0001", registry_hash=HASH,
        entries=tuple(RuntimeNameEntry(visual_key=key, aliases=aliases) for key, aliases in entries),
    )


@pytest.mark.parametrize("entries", [
    (("a.one", ()), ("a.one", ())),
    (("a.one", ("a.old",)), ("a.two", ("a.old",))),
    (("a.one", ("a.two",)), ("a.two", ())),
    (("a.two", ()), ("a.one", ())),
    (("a.one", ("a.z", "a.b")),),
], ids=["doubled key", "doubled alias", "alias is a key", "unsorted entries", "unsorted aliases"])
def test_the_record_refuses_an_ambiguous_or_unsorted_list(entries):
    assert _record(("a.one", ("a.old",)), ("a.two", ())).entries  # the control: a legal list is accepted
    with pytest.raises(ValidationError):
        _record(*entries)


def test_the_cli_flag_reaches_the_export_and_is_off_by_default(monkeypatch, tmp_path):
    seen = []

    def stub(catalog_id, release_id, out, **kwargs):
        seen.append(kwargs)
        return SimpleNamespace(catalog_id=catalog_id, release_id=release_id, entries=())

    monkeypatch.setattr(cli.runtime_export, "export_runtime", stub)
    base = ["export-runtime", "--catalog-id", "pilot", "--release-id", "rc-0001", "--out", str(tmp_path / "o")]
    assert cli.main(base) == 0 and cli.main([*base, "--names"]) == 0
    assert [k["names"] for k in seen] == [False, True]
