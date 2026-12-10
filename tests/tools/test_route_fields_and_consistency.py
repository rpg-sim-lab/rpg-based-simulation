"""Tests for the route fields, route_consistent and staging by route (TCK-20261208-DELIVERY-ROUTE-FIELDS-AND-CONSISTENCY, PR A).

Fixture tickets are small files under tmp_path. The done checker reads `agent-working/tickets/` relative to the working
directory, so the route-reading tests chdir into tmp_path. The router is replaced by a function that returns a route.
"""
import inspect
import sys
from pathlib import Path

import pytest

_TOOLS_DIR = Path(__file__).parent.parent.parent / "tools"
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))

from gate_checks import done_checker_static as dc  # noqa: E402
import ticket_field_values as tfv  # noqa: E402


def _body(tier="standard", route=None, estimate=None, escape=None):
    text = f"## Title\nT\n\n## Tier\n{tier}\n\n## Priority\nP2\n"
    for name, value in (("Route", route), ("Estimate", estimate), ("Escape Of", escape)):
        if value is not None:
            text += f"\n## {name}\n{value}\n"
    return text


def _ticket(root: Path, ticket_id="TCK-ROUTE", subdir="inprogress", date="2026-12-20", **fields) -> Path:
    directory = root / "agent-working" / "tickets" / subdir
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{ticket_id}.md"
    path.write_text(f"---\nstatus: active\nticket_id: {ticket_id}\ndate: {date}\n---\n\n# {ticket_id}\n\n" + _body(**fields),
                    encoding="utf-8")
    return path


# --------------------------------------------------------------------------- the three fields


@pytest.mark.parametrize("route", ["R0", "R1", "R2", "R3"])
def test_each_route_value_is_accepted(route):
    assert tfv.check_route_field_values(_body(route=route))[0] == "PASS"


@pytest.mark.parametrize("route", ["R4", "r1", "R", "light"])
def test_a_route_outside_r0_r3_fails(route):
    status, evidence = tfv.check_route_field_values(_body(route=route))
    assert status == "FAIL" and "## Route" in evidence


@pytest.mark.parametrize("estimate, valid", [
    ("files 3; src 1-150; layers 1", True), ("files 0; src 0; layers 0", True), ("files 9; src 400+; layers 2", True),
    ("Files 3; Src 151-400; Layers 2", True), ("files 3; layers 1", False), ("3 files", False), ("files x; src 1-150; layers 1", False),
])
def test_the_estimate_shape(estimate, valid):
    assert (tfv.check_route_field_values(_body(estimate=estimate))[0] == "PASS") is valid


@pytest.mark.parametrize("escape, valid", [
    ("none", True), ("TCK-20261208-DELIVERY-ROUTE-SELECT-REPORT-ONLY / #1088", True), ("TCK-20261208-A / #5", True),
    ("see the PR", False), ("#1088", False), ("TCK-20261208-A", False),
])
def test_escape_of_is_none_or_a_ticket_and_a_pr(escape, valid):
    assert (tfv.check_route_field_values(_body(escape=escape))[0] == "PASS") is valid


def test_no_route_fields_is_not_applicable():
    assert tfv.check_route_field_values(_body())[0] == "NA"


@pytest.mark.parametrize("tier, route, noted", [("hotfix", "R2", True), ("standard", "R1", True), ("hotfix", "R1", False),
                                                ("standard", "R3", False), ("epic", "R1", False)])
def test_a_tier_that_differs_from_the_route_is_reported_not_failed(tier, route, noted):
    status, evidence = tfv.check_route_field_values(_body(tier=tier, route=route))
    assert status == "PASS" and ("advisory: ## Tier" in evidence) is noted


def test_a_bad_route_value_fails_the_ticket_field_check(tmp_path):
    path = _ticket(tmp_path, route="R9")
    result = tfv.check_ticket_field_values(path)[0]
    assert result["status"] == "FAIL" and "## Route" in result["evidence"]
    assert tfv.check_ticket_field_values(_ticket(tmp_path, "TCK-OK", route="R1", estimate="files 1; src 0; layers 0"))[0]["status"] == "PASS"


# --------------------------------------------------------------------------- presence, from the cut-off date


def test_route_fields_are_not_required_before_the_cut_off(tmp_path):
    path = _ticket(tmp_path, date="2026-12-13")
    assert tfv.check_route_fields_present(path)[0] == "NA"


def test_route_fields_are_required_from_the_cut_off(tmp_path):
    assert tfv.ROUTE_FIELDS_REQUIRED_FROM == "2026-12-14"
    status, evidence = tfv.check_route_fields_present(_ticket(tmp_path, date="2026-12-14"))
    assert status == "FAIL" and "## Route" in evidence and "## Estimate" in evidence
    status, evidence = tfv.check_route_fields_present(_ticket(tmp_path, "TCK-HALF", route="R1"))
    assert status == "FAIL" and "## Estimate" in evidence and "## Route" not in evidence


def test_complete_route_fields_pass_and_escape_of_is_optional(tmp_path):
    path = _ticket(tmp_path, route="R2", estimate="files 2; src 1-150; layers 1")
    assert tfv.check_route_fields_present(path)[0] == "PASS"


def test_an_epic_carries_no_route_fields(tmp_path):
    assert tfv.check_route_fields_present(_ticket(tmp_path, tier="epic"))[0] == "NA"


def test_a_missing_route_field_is_only_an_advisory_in_the_done_checker(tmp_path):
    path = _ticket(tmp_path)
    assert dc.check_ticket_route_fields("TCK-ROUTE", path)[0] == "WARN"
    assert dc.check_ticket_route_fields("TCK-ROUTE", _ticket(tmp_path, "TCK-OLD", date="2026-12-01"))[0] == "NA"
    done = _ticket(tmp_path, "TCK-DONE", route="R1", estimate="files 1; src 0; layers 0")
    assert dc.check_ticket_route_fields("TCK-DONE", done)[0] == "OK"
    assert dc.check_ticket_route_fields("TCK-MISSING", tmp_path / "nope.md")[0] == "NA"


# --------------------------------------------------------------------------- route_consistent


def _computed(route, lower_bound=False):
    return lambda: (route, lower_bound)


def _never():
    raise AssertionError("the router must not run for a ticket without a declared route")


@pytest.mark.parametrize("declared, computed, status", [
    ("R1", "R1", "PASS"), ("R2", "R1", "PASS"), ("R3", "R0", "PASS"), ("R0", "R0", "PASS"),
    ("R1", "R2", "FAIL"), ("R0", "R1", "FAIL"), ("R2", "R3", "FAIL"),
])
def test_a_declared_route_must_be_at_least_the_computed_one(tmp_path, declared, computed, status):
    assert dc.check_route_consistent(_ticket(tmp_path, route=declared), _computed(computed))[0] == status


def test_a_floor_proves_a_lighter_declaration_but_not_a_sufficient_one(tmp_path):
    path = _ticket(tmp_path, route="R1")
    assert dc.check_route_consistent(path, _computed("R2", True))[0] == "FAIL"
    assert dc.check_route_consistent(path, _computed("R1", True))[0] == "UNKNOWN"


def test_a_ticket_without_a_route_is_not_applicable_and_the_router_is_not_run(tmp_path):
    assert dc.check_route_consistent(_ticket(tmp_path), _never)[0] == "NA"


def test_a_declared_route_that_is_not_a_route_fails(tmp_path):
    assert dc.check_route_consistent(_ticket(tmp_path, route="R7"), _never)[0] == "FAIL"


def test_the_advisory_adapter_reports_a_lighter_route_and_never_fails(tmp_path):
    path = _ticket(tmp_path, route="R1")
    status, evidence = dc.check_ticket_route_consistent("TCK-ROUTE", path, _computed("R2"))
    assert status == "WARN" and "lighter" in evidence
    assert dc.check_ticket_route_consistent("TCK-ROUTE", path, _computed("R1"))[0] == "OK"
    assert dc.check_ticket_route_consistent("TCK-ROUTE", path, _computed("R1", True))[0] == "WARN"
    assert dc.check_ticket_route_consistent("TCK-ROUTE", _ticket(tmp_path, "TCK-NONE"), _never)[0] == "NA"
    assert dc.check_ticket_route_consistent("TCK-MISSING", tmp_path / "nope.md", _never)[0] == "NA"


def test_a_router_that_raises_is_reported_as_errored_not_raised(tmp_path):
    def boom():
        raise RuntimeError("diff unreadable")

    status, evidence = dc.check_ticket_route_consistent("TCK-ROUTE", _ticket(tmp_path, route="R1"), boom)
    assert status == "WARN" and evidence.startswith("errored: RuntimeError")


def test_the_two_route_advisories_are_wired_into_the_advisory_list():
    source = inspect.getsource(dc.run_advisory_checks)
    assert '"ticket_route_fields"' in source and '"route_consistent"' in source


# --------------------------------------------------------------------------- staging artifacts follow the route


@pytest.mark.parametrize("tier, route, expected", [
    ("standard", "R0", ()), ("standard", "R1", ()), ("hotfix", "R2", ("plan.md", "test_plan.md")),
    ("standard", "R2", ("plan.md", "test_plan.md")), ("hotfix", "R3", dc.REQUIRED_ARTIFACT_FILES),
    ("standard", None, dc.REQUIRED_ARTIFACT_FILES), ("hotfix", None, ()),
])
def test_the_staging_files_a_ticket_needs_follow_its_route_then_its_tier(tmp_path, tier, route, expected):
    if route:
        _ticket(tmp_path, route=route)
    assert dc.staging_files_required("TCK-ROUTE", tier, tmp_path / "agent-working" / "tickets") == expected


def test_a_done_ticket_is_read_for_its_route(tmp_path):
    _ticket(tmp_path, subdir="done", route="R1")
    assert dc.declared_route("TCK-ROUTE", tmp_path / "agent-working" / "tickets") == "R1"
    assert dc.declared_route("TCK-OTHER", tmp_path / "agent-working" / "tickets") == ""


def test_a_route_that_is_not_a_route_is_ignored(tmp_path):
    _ticket(tmp_path, route="R9")
    assert dc.declared_route("TCK-ROUTE", tmp_path / "agent-working" / "tickets") == ""


def _staging(tmp_path, names):
    directory = tmp_path / "staging" / "TCK-ROUTE"
    directory.mkdir(parents=True)
    for name in names:
        (directory / name).write_text("content", encoding="utf-8")
    return tmp_path / "staging"


def test_r1_needs_no_staging_artifacts(tmp_path, monkeypatch):
    _ticket(tmp_path, route="R1")
    monkeypatch.chdir(tmp_path)
    status, evidence = dc.check_staging_artifacts_complete("TCK-ROUTE", "standard", base_dir=tmp_path / "none")
    assert status == "NA" and "route R1" in evidence


def test_r2_needs_the_plan_and_the_test_plan_but_not_the_investigation(tmp_path, monkeypatch):
    _ticket(tmp_path, route="R2")
    monkeypatch.chdir(tmp_path)
    base = _staging(tmp_path, ["plan.md", "test_plan.md"])
    assert dc.check_staging_artifacts_complete("TCK-ROUTE", "standard", base_dir=base)[0] == "PASS"
    (base / "TCK-ROUTE" / "test_plan.md").unlink()
    status, evidence = dc.check_staging_artifacts_complete("TCK-ROUTE", "standard", base_dir=base)
    assert status == "FAIL" and "test_plan.md" in evidence


def test_r3_needs_all_three(tmp_path, monkeypatch):
    _ticket(tmp_path, route="R3")
    monkeypatch.chdir(tmp_path)
    base = _staging(tmp_path, ["plan.md", "test_plan.md"])
    status, evidence = dc.check_staging_artifacts_complete("TCK-ROUTE", "hotfix", base_dir=base)
    assert status == "FAIL" and "investigation.md" in evidence


def test_a_ticket_without_a_route_keeps_the_tier_rule(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert dc.check_staging_artifacts_complete("TCK-NOROUTE", "hotfix", base_dir=tmp_path / "none") == (
        "NA", "hotfix tier — staging artifacts not required")
    assert dc.check_staging_artifacts_complete("TCK-NOROUTE", "standard", base_dir=tmp_path / "none")[0] == "FAIL"


def test_the_migration_check_follows_the_route(tmp_path, monkeypatch):
    _ticket(tmp_path, route="R2", subdir="done")
    monkeypatch.chdir(tmp_path)
    stored = tmp_path / "stored"
    stored.mkdir()
    for name in ("plan.md", "test_plan.md"):
        (stored / name).write_text("content", encoding="utf-8")
    status, _ = dc.check_migration_complete("TCK-ROUTE", "standard", staging_dir=tmp_path / "gone", stored_dir=stored)
    assert status == "PASS"
    (stored / "plan.md").unlink()
    assert dc.check_migration_complete("TCK-ROUTE", "standard", staging_dir=tmp_path / "gone", stored_dir=stored)[0] == "FAIL"
    _ticket(tmp_path, "TCK-R1", route="R1", subdir="done")
    status, evidence = dc.check_migration_complete("TCK-R1", "standard", staging_dir=tmp_path / "gone", stored_dir=tmp_path / "none")
    assert status == "NA" and "route R1" in evidence
