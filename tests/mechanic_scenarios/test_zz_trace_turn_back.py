"""Temporary trace of two scenes, reverted in the next commit."""
import logging

from src.engine import tactical
from tests.mechanic_scenarios import (
    test_a_defender_that_keeps_hitting_keeps_its_report as defence,
)
from tests.mechanic_scenarios import (
    test_combat_engage_objective_kind_through_kernel as engage,
)
from tests.helpers.swing import one_tick_swings

REAL = tactical.decide
KEYS = {}


def _spy(rows, who, first, last):
    def spy(entity, state, reading, *args, **kwargs):
        decision = REAL(entity, state, reading, *args, **kwargs)
        if entity.id == who and first <= state.tick <= last:
            threats = [(t.body.id, t.standing.name[:4], int(t.distance), int(t.struck_me), t.band_gap) for t in decision.reading.threats]
            scored = " ".join(f"{'ON' if s.proposal.action is None else s.proposal.action.name}={round(s.proposal.bid, 1)}+{s.head_start}"
                              f"{[(k[:10], round(v, 2)) for k, v in s.proposal.terms]}" for s in decision.choice.scored)
            winner = decision.choice.winner
            won = None if winner is None or winner.proposal.action is None else winner.proposal.action.name
            rows.append(f"t{state.tick} hp={entity.combat.hp} D={round(decision.reading.total, 1)} thr={threats} won={won} {scored}")
        return decision

    return spy


def test_trace(monkeypatch) -> None:
    logging.disable(logging.CRITICAL)
    rows = ["ENGAGE"]
    monkeypatch.setattr(tactical, "decide", _spy(rows, 2, 14, 21))
    kernel = engage._kernel(engage.TIMID, open_ground=True)
    try:
        for _ in range(22):
            kernel.tick_once()
    finally:
        kernel.shutdown()

    decided, looked = [], []
    real_look = defence._look

    def look(state):
        tick = real_look(state)
        holder, wolf = state.entities[defence.HOLDER], state.entities[defence.ATTACKER]
        if state.tick >= defence.LOW_AT:
            record = holder.action
            line = (f"swing={None if record is None else (record.since_tick, record.until_tick)} "
                    f"held={None if holder.task.held_intent is None else holder.task.held_intent.action.name} "
                    f"task={holder.task.payload.get('action') or holder.task.payload.get('reason')} wolf_hp={wolf.combat.hp}")
            if not looked or looked[-1][1] != line:
                looked.append((state.tick, line))
        return tick

    monkeypatch.setattr(tactical, "decide", _spy(decided, defence.HOLDER, defence.LOW_AT, defence.LOW_AT + 20))
    monkeypatch.setattr(defence, "_look", look)
    passed = "control passed"
    try:
        with one_tick_swings():
            defence.test_a_defender_under_half_health_flees_though_its_hits_kept_the_report(0.4, True)
    except AssertionError:
        passed = "control failed"
    logging.disable(logging.NOTSET)
    rows = [passed]
    raise AssertionError("\n".join([*rows, "DEFENDER", *decided[:6], *[f"t{t} {line}" for t, line in looked[:14]]]))
