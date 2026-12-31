"""Temporary (removed in the next commit): at which tick a worker's plan changes during a shift, and which event stood on that tick."""
import pytest

from src.ai.goals.present_threat import sights_a_fight
from src.core.danger_report_objective import has_new_report
from src.engine import service_admission
from src.engine.action_wake import action_woken
from src.engine.interruption import woken_ids
from tests.integration.scenarios import test_a_broke_hungry_worker_earns_and_then_eats as scene


@pytest.mark.parametrize("hunger", [50.0, 70.0])
def test_trace(monkeypatch, hunger):
    kernel = scene._kernel(monkeypatch, hunger)
    assert service_admission.SERVICE_PAYMENT_LAW is service_admission.PaymentLaw.ATOMIC
    lines = []
    try:
        for _ in range(450):
            prior = kernel._state
            before = prior.entities[scene.WHO]
            kernel.tick_once()
            after = kernel._state.entities[scene.WHO]
            old, new = before.strategic.current_project_id, after.strategic.current_project_id
            stopped = before.action is not None and after.action is None
            if before.action is None or (old == new and not stopped):
                continue
            lines.append(
                f"tick={prior.tick} since={before.action.since_tick} project {old} -> {new} stopped={stopped} turn={(prior.tick + scene.WHO) % 10 == 0} "
                f"action_woken={action_woken(before, prior, threat_every=2)} woken={scene.WHO in woken_ids(prior)} report={has_new_report(before, prior.tick)} "
                f"fight={bool(sights_a_fight(before, prior, None))} hunger={before.biological.hunger:.1f} gold={after.inventory.gold}")
    finally:
        kernel.shutdown()
    pytest.fail("\n".join(lines[:30]) or "no plan change during a shift")
