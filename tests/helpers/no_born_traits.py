"""A world in which nobody is born with a trait, for tests about another rule (TCK-20261228-BIRTH-TRAITS-THE-FIRST-FOUR).

It patches the one reader of the trait rows in the birth rule (``progression_settings`` as ``birth_talent`` reads it), so every catalog and every maker of a body sees no rows.
Ranks and every other setting stay as they are. A test that recomputes a body's stats does not use this: it hands in the body's own shares, as the game does.
"""
from __future__ import annotations

import dataclasses
from contextlib import contextmanager
from typing import Iterator

import pytest

from src.content_semantics import birth_talent


@contextmanager
def no_born_traits() -> Iterator[None]:
    """For one build, also in a module-scoped fixture: leave the block before the yield, or every later test of the module has no traits. A test uses the fixture below."""
    real = birth_talent.progression_settings
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(birth_talent, "progression_settings", lambda: dataclasses.replace(real(), birth_traits=()))
        yield


@pytest.fixture
def nobody_born_with_a_trait() -> Iterator[None]:
    """No body made in the test is born with a trait."""
    with no_born_traits():
        yield
