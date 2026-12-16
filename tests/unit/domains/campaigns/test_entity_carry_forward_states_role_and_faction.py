"""``EntityCarryForward.from_dict`` refuses a record that lacks `role` or `faction` (item 8 stage 8a0, ruling B).

``to_dict`` writes both keys, so only a hand-made legacy dict can hit the refusal."""
import pytest

from src.domains.campaigns.state import CarryForwardRecordError, EntityCarryForward


def _record(**drop):
    base = dict(EntityCarryForward(entity_id=7, level=1, xp=0, equipment={}, reputation=0.0, alive=True, role=2, faction=1).to_dict())
    for key in drop:
        base.pop(key)
    return base


def test_a_carry_forward_round_trips_its_stated_role_and_faction():
    rec = EntityCarryForward.from_dict(_record())
    assert (rec.role, rec.faction) == (2, 1)


@pytest.mark.parametrize("key", ["role", "faction"])
def test_carry_forward_without_a_stated_key_is_refused_naming_the_record_and_the_key(key):
    with pytest.raises(CarryForwardRecordError) as err:
        EntityCarryForward.from_dict(_record(**{key: None}))
    assert type(err.value) is CarryForwardRecordError
    assert str(err.value) == f"entity carry-forward record 7 has no {key!r} key"


def test_the_refusal_is_a_value_error_so_existing_handlers_still_catch_it():
    with pytest.raises(ValueError):
        EntityCarryForward.from_dict(_record(role=None))
