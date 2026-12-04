"""`replay_digest_every_tick` leaves every existing profile hash alone and keeps replay-on records of different cadences apart
(TCK-20261129-REPLAY-STATE-HASH-FOLLOWS-A-DECLARED-CADENCE).

The literals were computed with `profile_hash` at 13a648fd0, before the field existed.
"""
from __future__ import annotations

import dataclasses
from typing import Dict

import pytest

from src.certification.models import HardwareClass
from src.config.profiles import PROD_DEFAULT, PROD_LARGE, PROD_SMALL, PROD_STRESS, RuntimeProfile
from src.perf.benchmark_record import OutcomeState, RunSubject, collect_identity, compare, profile_hash
from src.perf.profiles import make_perf_profile
from tests.unit.perf.test_benchmark_record import make_record

PROD_HASHES = [
    (PROD_SMALL, "2e780d78a3be0b079f73655484461f64485dab79e6db57739705e688dcb44a47"),
    (PROD_DEFAULT, "d1568bf623a13e03dcbe7909877cc5a93243914eab956d59a02fb3ed527424d7"),
    (PROD_LARGE, "d595614396143862e602a67b7e5dbf0f5c6b7b84b42fcb214014a4f84189b4ce"),
    (PROD_STRESS, "55dd462b4a3e63cfdd7010b5de121ace72d4de435469eff00ec77c1a8c16083b"),
]
# `make_perf_profile` writes the host's hardware class into the profile, so the pin fixes the class.
PERF_PIN_CLASS_B = "bf5e9c655456365dcea7e82375fd70bc78368998f498085578b4bd7efaaea6ab"


def _perf_pin(monkeypatch) -> RuntimeProfile:
    monkeypatch.setattr("src.perf.profiles.detected_hardware_class", lambda: HardwareClass.CLASS_B)
    return make_perf_profile("perf_pin", ram_mb=2048, workers=0)


@pytest.mark.parametrize("profile,expected", PROD_HASHES, ids=[p.name for p, _ in PROD_HASHES])
def test_the_prod_profile_hashes_did_not_move(profile: RuntimeProfile, expected: str) -> None:
    assert profile.replay_digest_every_tick is False
    assert profile_hash(profile) == expected


def test_the_perf_profile_hash_did_not_move(monkeypatch) -> None:
    assert profile_hash(_perf_pin(monkeypatch)) == PERF_PIN_CLASS_B


def test_the_switch_on_gives_another_hash(monkeypatch) -> None:
    on = _perf_pin(monkeypatch).model_copy(update={"replay_digest_every_tick": True})
    assert profile_hash(on) != PERF_PIN_CLASS_B


def test_only_the_named_field_is_left_out_and_only_when_false() -> None:
    """No general omit-defaults rule: another field that holds its default still counts."""
    assert profile_hash(PROD_SMALL.model_copy(update={"lod_enabled": False})) != profile_hash(PROD_SMALL)
    assert profile_hash(PROD_SMALL.model_copy(update={"enable_behavior_analytics_api": True})) != profile_hash(PROD_SMALL)


def _identity(flags: Dict[str, bool], every_tick: bool):
    profile = PROD_SMALL.model_copy(update={"replay_digest_every_tick": every_tick})
    return collect_identity(profile, RunSubject(scenario_id="unit", entity_count=20, seed=42, flags=flags, warmup_ticks=5))


@pytest.mark.parametrize("every_tick", [False, True])
def test_a_replay_on_record_carries_the_switch_in_its_own_copy_of_the_flags(every_tick: bool) -> None:
    flags = {"no_frame_pacing": True}
    identity = _identity(flags, every_tick)
    assert identity.config.flags == {"no_frame_pacing": True, "replay_digest_every_tick": every_tick}
    assert flags == {"no_frame_pacing": True}, "the caller's flags (the kernel's) must not gain the key"


@pytest.mark.parametrize("every_tick", [False, True])
def test_a_replay_off_record_is_unchanged(every_tick: bool) -> None:
    flags = {"no_replay": True, "no_frame_pacing": True}
    assert _identity(flags, every_tick).config.flags == flags


def test_a_replay_on_record_without_the_key_does_not_compare_with_one_that_has_it() -> None:
    record = make_record()
    old = dataclasses.replace(record.identity.config, flags={"no_frame_pacing": True})
    new = dataclasses.replace(record.identity.config, flags={"no_frame_pacing": True, "replay_digest_every_tick": False})
    base = dataclasses.replace(record, identity=dataclasses.replace(record.identity, config=old))
    head = dataclasses.replace(record, identity=dataclasses.replace(record.identity, config=new))
    outcome = compare(base, head)
    assert outcome.state is OutcomeState.INCONCLUSIVE and "identity.config.flags" in outcome.reason
