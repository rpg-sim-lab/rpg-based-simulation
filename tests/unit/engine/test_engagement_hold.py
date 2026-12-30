"""The engagement hold (PERC-02b, divergence 2.89 as amended by 2.211; designer ruling, option B).

``engagement_hold_ticks`` is one record of ``data/content/strategy/engagement_settings.yaml`` (a catalog family, so it is in the fingerprint). It is validated at load against the constants the apply path uses and is used
only by ``is_engaged``'s hit half: a pair that exchanged a hit within the hold is engaged, whatever the 10-tick ``ATTACKED_RECENTLY_WINDOW_TICKS`` says.
"""
from __future__ import annotations

import math
import shutil
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from src.content.repository import CatalogRepository
from src.content.schema import EngagementSettingsDefinition
from src.core.builder import V2EntityBuilder
from src.core.combat_constants import ATTACK_READINESS_COST
from src.core.enums import Faction
from src.engine.behavior_consumers import configure_behavior_consumers, reset_behavior_consumers
from src.engine.engagement_hold import DEFAULT_READINESS_SPEED, MIN_RECOVERY_SCALE, EngagementHoldError, attack_interval, closing_recent_ticks, engagement_hold_ticks, longest_default_attack_interval
from src.engine.hostility import is_engaged
from src.engine.sleep_debt import SLEEP_DEBT
from src.engine.starvation import STARVATION
from src.engine.tactical_threat import ATTACKED_RECENTLY_WINDOW_TICKS

REAL = Path("data/content")
FILE = "strategy/engagement_settings.yaml"


@pytest.fixture(scope="module", autouse=True)
def _consumers():
    repo = CatalogRepository(str(REAL))
    repo.load_all()
    configure_behavior_consumers(repo)
    yield
    reset_behavior_consumers()


def _content_with(tmp_path, name="c", **values):
    root = tmp_path / name
    shutil.copytree(REAL, root, ignore=shutil.ignore_patterns("world_modules", "simulation_scenarios"))
    path = root / "strategy" / "engagement_settings.yaml"
    records = yaml.safe_load(path.read_text())
    records[0].update(values)
    path.write_text(yaml.safe_dump(records))
    return root


def _load(root):
    repo = CatalogRepository(str(root))
    return repo, repo.load_all()


def test_the_named_default_speed_is_the_default_of_the_field_the_apply_path_regenerates():
    from src.core.combat_constants import DEFAULT_READINESS_SPEED as NAMED
    from src.core.state import CombatComponent

    assert CombatComponent().readiness_speed == NAMED == DEFAULT_READINESS_SPEED


def test_the_longest_default_interval_is_computed_from_the_constants_the_apply_path_uses():
    assert MIN_RECOVERY_SCALE == min(STARVATION.recovery_scale, SLEEP_DEBT.recovery_scale)
    assert longest_default_attack_interval() == math.ceil(ATTACK_READINESS_COST / (DEFAULT_READINESS_SPEED * MIN_RECOVERY_SCALE)) + 1 == 21


def test_the_attack_interval_of_a_default_body_is_eleven_ticks_and_the_weakened_one_is_the_longest():
    assert attack_interval() == 11  # ceil(100 / 10) + 1
    assert attack_interval(recovery_scale=MIN_RECOVERY_SCALE) == longest_default_attack_interval() == 21


def test_the_shipped_catalog_says_21_and_loads_without_a_schema_error():
    repo, report = _load(REAL)
    assert FILE not in report.schema_errors
    assert engagement_hold_ticks(repo) == 21 and engagement_hold_ticks(repo) >= longest_default_attack_interval()


@pytest.mark.parametrize("bad", ["21", 21.0, None, True, [21], 0, -1])
def test_a_value_that_is_not_an_integer_of_at_least_one_is_refused_by_the_schema(bad):
    with pytest.raises(ValueError):
        EngagementSettingsDefinition(id="engagement_settings", engagement_hold_ticks=bad, closing_recent_ticks=10)


def test_a_hold_below_the_longest_default_attack_interval_is_refused_naming_the_constants(tmp_path):
    repo, _ = _load(_content_with(tmp_path, engagement_hold_ticks=20))
    with pytest.raises(EngagementHoldError, match=r"ATTACK_READINESS_COST.*DEFAULT_READINESS_SPEED.*MIN_RECOVERY_SCALE"):
        engagement_hold_ticks(repo)
    with pytest.raises(EngagementHoldError, match="engagement_settings.yaml"):
        configure_behavior_consumers(repo)  # the load-time check
    configure_behavior_consumers(_load(REAL)[0])  # restore the shipped catalog for the other tests


def test_a_catalog_without_the_record_is_a_typed_error_not_a_default(tmp_path):
    root = _content_with(tmp_path)
    (root / "strategy" / "engagement_settings.yaml").unlink()
    repo, _ = _load(root)
    with pytest.raises(EngagementHoldError, match="no record"):
        engagement_hold_ticks(repo)


def test_changing_the_value_changes_the_catalog_fingerprint(tmp_path):
    a, _ = _load(_content_with(tmp_path, "a"))
    a_again, _ = _load(_content_with(tmp_path, "a_again"))
    b, _ = _load(_content_with(tmp_path, "b", engagement_hold_ticks=30))
    assert a.fingerprint == a_again.fingerprint
    assert a.fingerprint != b.fingerprint
    assert engagement_hold_ticks(b) == 30


def _body(eid, pos, faction):
    return (V2EntityBuilder(eid).kind("monster").location(*pos).identity(faction=faction).combat(hp=100, max_hp=100, alive=True, readiness=100.0).lifecycle(active=True).build())


def _struck(entity, attacker_id, tick):
    return replace(entity, combat=replace(entity.combat, last_hit_tick=tick, last_hit_attackers=(attacker_id,)))


def test_a_pair_is_engaged_for_the_hold_after_a_hit_and_released_one_tick_later():
    """A weakened default-speed attacker strikes every 21 ticks: the pair stays engaged across the gap (held), and with no new hit and no closing step it is released at hold + 1."""
    now = 100
    me = _body(1, (10.0, 10.0), Faction.HERO_GUILD)
    foe = _body(2, (10.0, 11.0), Faction.MONSTER_HORDE)
    hold = engagement_hold_ticks()
    assert hold > ATTACKED_RECENTLY_WINDOW_TICKS
    assert is_engaged(_struck(me, 2, now - hold), foe, now) is True  # exactly the hold: held
    assert is_engaged(_struck(me, 2, now - hold - 1), foe, now) is False  # hold + 1, no new hit, no closing: released
    assert is_engaged(foe, _struck(me, 2, now - hold), now) is True  # either way: the hit is read both directions


def test_the_ten_tick_window_alone_would_have_released_the_pair_inside_the_hold():
    now = 100
    me = _body(1, (10.0, 10.0), Faction.HERO_GUILD)
    foe = _body(2, (10.0, 11.0), Faction.MONSTER_HORDE)
    gap = ATTACKED_RECENTLY_WINDOW_TICKS + 1  # an attack interval of 11 (default speed, not weakened)
    assert is_engaged(_struck(me, 2, now - gap), foe, now) is True


# ---- closing_recent_ticks: how long after its last move a closing step still counts as an act (TCK-20261130-A-STILL-OR-SLEEPING-HOSTILE-ACTS-ON-A-SUBJECT-FOREVER-AFTER-ONE-CLOSING-STEP) ----

def test_the_shipped_catalog_says_ten_closing_ticks_beside_the_hold():
    repo, report = _load(REAL)
    assert FILE not in report.schema_errors
    assert closing_recent_ticks(repo) == 10 == ATTACKED_RECENTLY_WINDOW_TICKS


@pytest.mark.parametrize("bad", ["10", 10.0, None, True, [10], 0, -1])
def test_a_closing_window_that_is_not_an_integer_of_at_least_one_is_refused_by_the_schema(bad):
    with pytest.raises(ValueError):
        EngagementSettingsDefinition(id="engagement_settings", engagement_hold_ticks=21, closing_recent_ticks=bad)


def test_a_record_without_the_closing_window_is_a_schema_error_not_a_default(tmp_path):
    root = _content_with(tmp_path)
    path = root / "strategy" / "engagement_settings.yaml"
    records = yaml.safe_load(path.read_text())
    del records[0]["closing_recent_ticks"]
    path.write_text(yaml.safe_dump(records))
    _, report = _load(root)
    assert FILE in report.schema_errors


def test_changing_the_closing_window_changes_the_catalog_fingerprint(tmp_path):
    a, _ = _load(_content_with(tmp_path, "a"))
    b, _ = _load(_content_with(tmp_path, "b", closing_recent_ticks=12))
    assert a.fingerprint != b.fingerprint
    assert closing_recent_ticks(b) == 12
