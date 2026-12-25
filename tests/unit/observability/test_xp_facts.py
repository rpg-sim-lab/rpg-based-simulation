"""The XP accounting of the cause record: credits from the resolver set against what the state changed by (TCK-20261225-THE-RECORDS-SHOW-EACH-BODYS-LEVEL-AND-WHERE-ITS-XP-CAME-FROM)."""
from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path

import pytest

from src.core.builder import V2EntityBuilder
from src.core.dirty import DirtySet
from src.core.enums import Faction
from src.core.state import AuthoritativeState
from src.core.updates import EntityUpdate, ResourceTransferIntent, RewardUpdate, StateUpdate, XpCredit, XpGrant
from src.engine.apply import ApplyPath
from src.engine.economy import ResourceTransactionSystem
from src.engine.evolution import EvolutionSystem
from src.engine.pipeline_phases.trust import TrustBoundaryPhase
from src.observability.xp_facts import LEVEL_CAP, xp_row

pytestmark = [pytest.mark.domain("observability"), pytest.mark.level("unit")]

TICK = 5


def _body(rested: bool = False, level: int = 1):
    body = (V2EntityBuilder(1).kind("hero").location(10.0, 10.0).identity(faction=Faction.HERO_GUILD, evolution_level=level, evolution_points=0)
            .combat(hp=100, max_hp=100, readiness=100.0).lifecycle(active=True).build())
    return replace(body, biological=replace(body.biological, well_rested_until=100 if rested else -1))


def _fight(amount: int) -> ResourceTransferIntent:
    grant = XpGrant(kind="FIGHT", terms=(), amount=amount)
    return ResourceTransferIntent(source_id="fight:1", source_kind="COMBAT", transfer_kind="FIGHT_XP", xp_reward=amount, is_group_required=False, xp_grant=grant)


def _quest(amount: int) -> ResourceTransferIntent:
    return ResourceTransferIntent(source_id="q1", source_kind="QUEST", reward_upd=RewardUpdate(xp_gain=amount), transfer_kind="QUEST_REWARD",
                                  group_id="quest:q1", is_group_required=True)


def _through_the_tick(body, *transfers):
    state = AuthoritativeState(tick=TICK, seed=1, entities={body.id: body})
    update = StateUpdate(entity_updates={body.id: EntityUpdate(entity_id=body.id, resource_transfers=list(transfers))})
    update = EvolutionSystem.evaluate(state, ResourceTransactionSystem.resolve_all(state, update))
    upd = update.entity_updates[body.id]
    return ApplyPath._apply_entity_update(body, upd), upd.xp_credits


@pytest.mark.parametrize("rested", [False, True])
def test_a_fight_and_a_quest_in_one_tick_explain_the_whole_change(rested):
    body = _body(rested)
    after, credits = _through_the_tick(body, _fight(4), _quest(3))
    assert [(c.source_kind, c.amount) for c in credits] == [("COMBAT", 4), ("QUEST", 3)]
    row = xp_row(TICK, body, after, credits)
    assert (row["raw"], row["applied"], row["unexplained"]) == (7, 10 if rested else 7, 0)  # 7 x 1.5 rounded once, not per credit
    assert [c["source"] for c in row["credits"]] == ["fight", "other"]


def test_a_level_passed_is_counted_in_what_was_applied():
    body = _body()
    after, credits = _through_the_tick(body, _fight(10_000))
    row = xp_row(TICK, body, after, credits)
    assert after.identity.evolution_level > 1 and (row["applied"], row["unexplained"]) == (10_000, 0)


def test_at_the_level_cap_the_xp_is_dropped_not_gained():
    body = _body(level=LEVEL_CAP)
    after, credits = _through_the_tick(body, _fight(8))
    row = xp_row(TICK, body, after, credits)
    assert (row["applied"], row["dropped_at_cap"], row["unexplained"]) == (0, 8, 0)


def test_a_change_no_credit_explains_is_shown():
    body = _body()
    after = replace(body, identity=replace(body.identity, evolution_points=6))
    row = xp_row(TICK, body, after, ())
    assert (row["raw"], row["applied"], row["unexplained"], row["credits"]) == (0, 6, 6, [])


def test_a_refused_transfer_gives_no_credit():
    body = _body()
    spent = ResourceTransferIntent(source_id="x", source_kind="NODE", xp_reward=5, is_group_required=False)  # no such node
    after, credits = _through_the_tick(body, spent)
    assert credits == () and after.identity.evolution_points == 0


def test_credits_alone_mark_nothing_dirty_and_a_raw_worker_cannot_send_them():
    body = _body()
    state = AuthoritativeState(tick=TICK, seed=1, entities={body.id: body})
    update = StateUpdate(entity_updates={body.id: EntityUpdate(entity_id=body.id, xp_credits=(XpCredit(amount=1, source_kind="QUEST"),))})
    dirty = DirtySet.from_update(state, update)
    assert all(body.id not in getattr(dirty, name) for name in DirtySet.__dataclass_fields__ if isinstance(getattr(dirty, name), (set, frozenset)))
    assert TrustBoundaryPhase.strip(update).entity_updates[body.id].xp_credits == ()


def test_no_rule_reads_the_credits():
    allowed = {"src/core/updates.py", "src/core/update_models/resources.py", "src/engine/economy.py", "src/engine/pipeline_phases/trust.py",
               "src/engine/access_audit/declarations.py"}
    root = Path(__file__).resolve().parents[3]
    readers = {p.relative_to(root).as_posix() for p in (root / "src").rglob("*.py") if re.search(r"xp_credits", p.read_text(encoding="utf-8"))}
    assert {r for r in readers if not r.startswith("src/observability/")} <= allowed
