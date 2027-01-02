"""The viewer domain (TCK-20270102-THE-VIEWER-DOMAIN-GETS-A-PLANNER-SEAT): the Godot viewer has two designers and a planner and takes nobody else's files."""

from __future__ import annotations

from pathlib import Path

import pytest

from tools.sessions.card import CARD_BUDGET_TOKENS, compose_card, estimate_tokens
from tools.sessions.roster import load_authority, load_roster
from tools.sessions.route import route

REPO = Path(__file__).resolve().parents[2]
ROSTER = load_roster(REPO)


@pytest.mark.parametrize("path", ["docs/viewer/viewer_wiring_plan.md", "docs/plans/render-and-art/README.md",
                                  "docs/plans/render_and_art_program_roadmap.md", "viewer/core/clock.gd"])
def test_the_viewer_and_the_older_render_plans_go_to_the_viewer_seat(path):
    result = route(path, ROSTER)
    assert result.domains == ("viewer",)
    assert result.seats == ("viewer-planner",)


@pytest.mark.parametrize(("path", "domain"), [("frontend/src/review/ReviewApp.tsx", "rpg"), ("src/observability/review_record.py", "rpg"),
                                              ("visual_assets/store/runtime_export.py", "asset")])
def test_what_the_viewer_reads_keeps_its_owner(path, domain):
    assert route(path, ROSTER).domains == (domain,)


def test_the_viewer_planner_starts_workers_of_its_own_domain_only():
    """The owner opened the building (rpg-private#2 8303924550)."""
    assert {r.role for r in ROSTER.roles if r.domain == "viewer"} == {
        "viewer-designer", "hud-designer", "viewer-planner", "viewer-implementer"}
    card = compose_card("viewer-planner", ROSTER, load_authority(REPO), REPO)
    assert "start_headless_worker" in card
    assert estimate_tokens(card) <= CARD_BUDGET_TOKENS
    assert "viewer-planner" in ROSTER.role("viewer-implementer").accepts_dispatch_from
    for designer in ("viewer-designer", "hud-designer"):
        assert "start_headless_worker" not in compose_card(designer, ROSTER, load_authority(REPO), REPO)
