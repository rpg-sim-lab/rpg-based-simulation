"""Temporary (removed in the next commit): at which tick a shift is stopped short or its worker's plan changes, and which event stood on that tick."""
import pytest

from src.ai.goals.present_threat import sights_a_fight
from src.core.danger_report_objective import has_new_report
from src.engine import service_admission
from src.engine.action_wake import action_woken
from src.engine.interruption import woken_ids
from tests.helpers.scenario import DEFAULT_FLAGS, run_scenario
from tests.integration.scenarios import test_a_broke_hungry_worker_that_earned_goes_to_the_meal_not_a_second_shift as second
from tests.mechanic_scenarios import test_an_exhausted_hungry_body_eats_between_its_shifts as tired

CASES = {
    "second": (second._staged, second.WHO, {**DEFAULT_FLAGS, "no_replay": True, "audit_mode": True}),
    "human": (lambda: tired._world("human", inn=True), 1, None),
    "goblin": (lambda: tired._world("goblin", inn=True), 1, None),
    "no_inn": (lambda: tired._world("human", inn=False), 1, None),
}


@pytest.mark.parametrize("case", list(CASES))
def test_trace(monkeypatch, case):
    build, who, flags = CASES[case]
    if case == "second":
        monkeypatch.setattr(service_admission, "SERVICE_PAYMENT_LAW", service_admission.PaymentLaw.ATOMIC)
    run = run_scenario(build(), ticks=450, observe=lambda s: s, trace=lambda s: s, flags=flags)
    states = (run.initial_state, *run.trace)
    lines = []
    for prior, nxt in zip(states, states[1:]):
        before, after = prior.entities[who], nxt.entities[who]
        if before.action is None:
            continue
        old, new = before.strategic.current_project_id, after.strategic.current_project_id
        short = after.action is None and prior.tick < before.action.until_tick
        stop_asked = after.task.payload != before.task.payload
        if old == new and not short and not stop_asked:
            continue
        lines.append(
            f"tick={prior.tick} since={before.action.since_tick} until={before.action.until_tick} {old} -> {new} short={short} task={dict(after.task.payload)} "
            f"turn={(prior.tick + who) % 10 == 0} action_woken={action_woken(before, prior, threat_every=2)} woken={who in woken_ids(prior)} "
            f"report={has_new_report(before, prior.tick)} fight={bool(sights_a_fight(before, prior, None))} gold={after.inventory.gold}")
    pytest.fail("\n".join(lines[:8]) or "no short stop and no plan change during a shift")
