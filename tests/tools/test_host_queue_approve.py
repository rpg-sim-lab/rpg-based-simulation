"""Approval paths, identity, standing approval and prune (AC2-AC4)."""

from __future__ import annotations

import dataclasses
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest

from tests.tools.host_queue_support import (
    CFG,
    GOOD_KIT,
    REPO,
    add_row,
    bash,
    ext_of,
    make_root,
    row_of,
    write_kit,
)
from tools.sessions import roster as roster_mod
from tools.sessions.host_queue import approve, classify, ext, identity, ledger, prune, standing
from tools.sessions.host_queue.identity import Approver, Refusal

ROSTER = roster_mod.load_roster(REPO)
ASKER = "agent-working-implementer-u24"
PLANNER = Approver("agent-working-planner-u24", "agent-working-planner-u24", "planner", "agent-working")
RPG = Approver("rpg-planner", "rpg-planner", "planner", "rpg")
TESTING = Approver("testing-planner", "testing-planner", "planner", "testing")
PROBE_KIT = GOOD_KIT.replace("-m pytest tests/tools -q", "tools/cell_probe.py")
NOW = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)


def _approve(root: Path, job: str, who: Approver = PLANNER, **kw: Any) -> approve.Approval:
    if who.role == "rpg-planner":  # v6: rpg-planner always names the cap
        kw.setdefault("cap_minutes", 360)
        kw.setdefault("cap_mem_mb", 6144)
    kw.setdefault("now", NOW)  # the fixture rows were asked 2026-12-20T00:00Z; the real clock would expire them (stale_ask_hours)
    return approve.approve(root, job, who, ROSTER, CFG, REPO, wait=1, **kw)


def _setup(tmp: Path, text: str = GOOD_KIT, seat: str = ASKER) -> tuple[Path, Path]:
    root = make_root(tmp)
    kit = write_kit(tmp, "kit.sh", text)
    add_row(root, "q1", seat, kit)
    return root, kit


def test_asking_seats_planner_approves_a_plain_job(tmp_path: Path) -> None:
    """Asking seats planner approves a plain job."""
    root, _ = _setup(tmp_path)
    res = _approve(root, "q1", ticket="TCK-X")
    assert (res.path, res.job_class) == ("planner", "heavy")
    row = row_of(root, "q1")
    assert row[6] == "approved" and row[11] != "-" and len(row) == 14
    side = ext_of(root, "q1")
    assert side["approver_instance"] == PLANNER.instance and side["ticket"] == "TCK-X"


def test_a_job_asked_with_a_measurement_script_is_rpg_planners(tmp_path: Path) -> None:
    """The kit's text is plain; the job's own value makes it run a measurement."""
    root = make_root(tmp_path)
    kit = write_kit(tmp_path, "kit.sh")
    add_row(root, "q1", ASKER, kit, extra={6: "TESTS_WANT=tests/tools MEASURE_WANT=tools/count.py"})
    add_row(root, "q2", ASKER, kit, extra={6: "TESTS_WANT=tests/tools"})
    with pytest.raises(Refusal, match="MEASURE_WANT=tools/count.py") as err:
        _approve(root, "q1")
    assert err.value.rule == "class"
    with pytest.raises(Refusal) as err:  # a plain job waits for it, as for any measure job
        _approve(root, "q2")
    assert err.value.rule == "measure-active"
    assert _approve(root, "q1", RPG).job_class == "measure"


def test_a_job_asked_with_more_memory_is_rpg_planners(tmp_path: Path) -> None:
    """The kit's text shows its default limit; the job's own value raises it."""
    root = make_root(tmp_path)
    kit = write_kit(tmp_path, "kit.sh", (REPO / classify.CHECK_KIT).read_text(encoding="utf-8"))
    add_row(root, "q1", ASKER, kit, extra={6: "TESTS_WANT=tests/tools"})
    add_row(root, "q2", ASKER, kit, extra={6: "TESTS_WANT=tests/tools MEM_WANT=3G"})
    with pytest.raises(Refusal, match="MEM_WANT=3G") as err:
        _approve(root, "q2")
    assert err.value.rule == "class"
    assert _approve(root, "q2", RPG).job_class == "measure"
    with pytest.raises(Refusal) as err:
        _approve(root, "q1")
    assert err.value.rule == "measure-active"


@pytest.mark.parametrize("text, rule", [
    (GOOD_KIT.replace("MemoryMax=2G", "MemoryMax=${MEM_WANT:-2G}"), "planner-path"),
    (GOOD_KIT.replace("MemoryMax=2G", "MemoryMax=${OTHER:-2G}"), "planner-path"),
    (GOOD_KIT.replace("MemoryMax=2G", "MemoryMax=9G"), "planner-path"),
    (GOOD_KIT.replace("-p MemoryMax=2G ", ""), "planner-path"),
    (GOOD_KIT.replace("timeout 1800 ", ""), "planner-path"),
    (GOOD_KIT.replace("timeout 1800", "timeout 7200"), "planner-path"),
    (PROBE_KIT.replace("-- python3 -B -m ", "-- python3 "), "class"),
])
def test_planner_path_refusals_name_their_rule(tmp_path: Path, text: str, rule: str) -> None:
    """Planner path refusals name their rule."""
    root, _ = _setup(tmp_path, text)
    with pytest.raises(Refusal) as err:
        _approve(root, "q1")
    assert err.value.rule == rule
    assert row_of(root, "q1")[6] == "asked" and ext.ext_table(root).get("q1") is None


def test_pending_measure_ask_blocks_a_plain_job_and_rpg_planner_is_not_blocked(tmp_path: Path) -> None:
    """Pending measure ask blocks a plain job and rpg planner is not blocked."""
    root, kit = _setup(tmp_path)
    add_row(root, "q2", "rpg-implementer", kit, "asked")
    with pytest.raises(Refusal) as err:
        _approve(root, "q1")
    assert err.value.rule == "measure-active"
    assert _approve(root, "q1", RPG).path == "rpg"


def test_an_approved_job_without_an_ext_row_counts_as_measure(tmp_path: Path) -> None:
    """An approved job without an ext row counts as measure."""
    root, kit = _setup(tmp_path)
    add_row(root, "q2", ASKER, kit, "approved")
    with pytest.raises(Refusal, match="measure-active"):
        _approve(root, "q1")


def test_rpg_lane_kit_needs_rpg_planner(tmp_path: Path) -> None:
    """Rpg lane kit needs rpg planner."""
    root, _ = _setup(tmp_path, seat="rpg-implementer")
    with pytest.raises(Refusal, match="rpg-lane"):
        _approve(root, "q1")
    assert _approve(root, "q1", RPG).job_class == "measure"


def test_only_the_asking_domains_planner_approves(tmp_path: Path) -> None:
    """Only the asking domains planner approves."""
    root, _ = _setup(tmp_path)
    with pytest.raises(Refusal, match="not the planner of"):
        _approve(root, "q1", TESTING)
    with pytest.raises(Refusal, match="not a planner"):
        _approve(root, "q1", Approver(ASKER, ASKER, "implementer", "agent-working"))


def test_unknown_asker_has_no_planner(tmp_path: Path) -> None:
    """Unknown asker has no planner."""
    root, _ = _setup(tmp_path, seat="stranger")
    with pytest.raises(Refusal, match="not in the roster"):
        _approve(root, "q1")


def test_changed_kit_is_refused(tmp_path: Path) -> None:
    """Changed kit is refused."""
    root, kit = _setup(tmp_path)
    kit.write_text(GOOD_KIT + "# edit\n", encoding="utf-8")
    with pytest.raises(Refusal, match="changed"):
        _approve(root, "q1")


def test_ext_row_is_written_before_the_ledger_status(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Ext row is written before the ledger status."""
    root, _ = _setup(tmp_path)

    def boom(*a: object, **k: object) -> None:
        """Boom."""
        raise RuntimeError("crash between the two writes")

    monkeypatch.setattr(ledger, "set_columns_unlocked", boom)
    with pytest.raises(RuntimeError):
        _approve(root, "q1")
    assert row_of(root, "q1")[6] == "asked" and ext.ext_table(root).get("q1") is not None


# ---- identity ----------------------------------------------------------------------------------------------

def test_identity_refusals_each_have_their_message(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Identity refusals each have their message."""
    with pytest.raises(Refusal, match="CLAUDE_CODE_SESSION_ID is not set"):
        identity.resolve_approver({"SEAT": "rpg-planner"}, ROSTER, tmp_path)
    with pytest.raises(Refusal, match="no binding"):
        identity.resolve_approver({"CLAUDE_CODE_SESSION_ID": "s1"}, ROSTER, tmp_path)
    monkeypatch.setattr(identity.guard, "find_session_instance", lambda *_: "ghost-role")
    with pytest.raises(Refusal, match="not in the roster"):
        identity.resolve_approver({"CLAUDE_CODE_SESSION_ID": "s1"}, ROSTER, tmp_path)

    def broken(*_: object) -> None:
        """Broken."""
        raise OSError("unreadable")

    monkeypatch.setattr(identity.guard, "find_session_instance", broken)
    with pytest.raises(Refusal, match="unreadable"):
        identity.resolve_approver({"CLAUDE_CODE_SESSION_ID": "s1"}, ROSTER, tmp_path)


def test_a_seat_is_never_resolved_from_seat_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A seat is never resolved from seat env."""
    monkeypatch.setattr(identity.guard, "find_session_instance", lambda *_: None)
    with pytest.raises(Refusal):
        identity.resolve_approver({"CLAUDE_CODE_SESSION_ID": "s1", "SEAT": "rpg-planner"}, ROSTER, tmp_path)


def test_per_ticket_role_cannot_approve(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Per ticket role cannot approve."""
    role = ROSTER.role("agent-working-planner-u24")
    assert role is not None

    class PerTicket:
        """PerTicket."""
        def __getattr__(self, name: str) -> object:
            return "per_ticket" if name == "lifetime" else getattr(role, name)

    monkeypatch.setattr(identity.guard, "find_session_instance", lambda *_: role.role)
    monkeypatch.setattr(identity, "role_for_instance", lambda *_: PerTicket())
    with pytest.raises(Refusal, match="per_ticket"):
        identity.resolve_approver({"CLAUDE_CODE_SESSION_ID": "s1"}, ROSTER, tmp_path)


def test_identity_reads_the_roster_lifetime_field_when_it_exists() -> None:
    """Identity reads the roster lifetime field when it exists."""
    assert identity.lifetime_of(ROSTER.roles[0]) in {"long_lived", "per_ticket"}


# ---- sidecars ----------------------------------------------------------------------------------------------

def test_sidecar_fails_closed_on_another_schema_and_is_not_overwritten(tmp_path: Path) -> None:
    """Sidecar fails closed on another schema and is not overwritten."""
    root = make_root(tmp_path)
    table = ext.ext_table(root)
    (root / ext.EXT_FILE).write_text("#schema=2\n#" + "\t".join(ext.EXT_COLUMNS) + "\nq1\tx\n", encoding="utf-8")
    before = (root / ext.EXT_FILE).read_bytes()
    assert table.rows() == [] and table.get("q1") is None
    with pytest.raises(ext.SidecarUnusable):
        table.upsert({"id": "q2"})
    assert (root / ext.EXT_FILE).read_bytes() == before


def test_v5_scripts_leave_the_sidecars_untouched(tmp_path: Path) -> None:
    """V5 scripts leave the sidecars untouched."""

    root, _ = _setup(tmp_path)
    _approve(root, "q1")
    before = (root / ext.EXT_FILE).read_bytes()
    assert bash(root, 'hq_set q1 7 running 13 now').returncode == 0
    assert (root / ext.EXT_FILE).read_bytes() == before


# ---- standing approval -------------------------------------------------------------------------------------

def _wrapper(tmp: Path, path: str = "tests/tools") -> Path:
    return write_kit(tmp, "wrapper.sh", GOOD_KIT.replace("tests/tools", path))


def test_standing_approval_claims_a_matching_job_and_refuses_outside_roots(tmp_path: Path) -> None:
    """Standing approval claims a matching job and refuses outside roots."""
    root, kit = _setup(tmp_path, seat=ASKER)
    sid = standing.grant(root, PLANNER, kit, ["tests/tools"], "run1", "build", 6, CFG, REPO, now=NOW, wait=1)
    res = standing.claim(root, "q1", ROSTER, CFG, REPO, now=NOW + timedelta(hours=1), wait=1)
    assert res.path == "standing" and ext_of(root, "q1")["standing_id"] == sid
    other = write_kit(tmp_path, "other.sh", GOOD_KIT.replace("tests/tools", "tests/unit"))
    add_row(root, "q2", ASKER, other)
    with pytest.raises(Refusal):
        standing.grant(root, PLANNER, other, ["tests/tools"], "run1", "build", 6, CFG, REPO, now=NOW, wait=1)
    with pytest.raises(Refusal, match="no live standing"):
        standing.claim(root, "q2", ROSTER, CFG, REPO, now=NOW, wait=1)


def test_standing_expiry_is_capped_and_revoke_ends_it(tmp_path: Path) -> None:
    """Standing expiry is capped and revoke ends it."""
    root, kit = _setup(tmp_path)
    sid = standing.grant(root, PLANNER, kit, ["tests"], "run1", "build", 100, CFG, REPO, now=NOW, wait=1)
    row = ext.standing_table(root).get(sid)
    assert row is not None and row["expires_at"] == "2026-12-21T12:00:00Z"
    with pytest.raises(Refusal, match="no live standing"):
        standing.claim(root, "q1", ROSTER, CFG, REPO, now=NOW + timedelta(hours=25), wait=1)
    assert standing.revoke(root, sid, now=NOW, wait=1)
    with pytest.raises(Refusal, match="no live standing"):
        standing.claim(root, "q1", ROSTER, CFG, REPO, now=NOW + timedelta(hours=1), wait=1)


def test_standing_yields_to_a_pending_measure_ask(tmp_path: Path) -> None:
    """Standing yields to a pending measure ask."""
    root, kit = _setup(tmp_path)
    standing.grant(root, PLANNER, kit, ["tests"], "r", "p", 6, CFG, REPO, now=NOW, wait=1)
    add_row(root, "q2", "rpg-implementer", kit, "asked")
    with pytest.raises(Refusal, match="measure-active"):
        standing.claim(root, "q1", ROSTER, CFG, REPO, now=NOW, wait=1)


def test_a_probe_wrapper_and_an_unreadable_path_get_no_standing_approval(tmp_path: Path) -> None:
    """A probe wrapper and an unreadable path get no standing approval."""
    root, _ = _setup(tmp_path)
    probe = write_kit(tmp_path, "probe.sh", PROBE_KIT)
    with pytest.raises(Refusal, match="rpg-planner"):
        standing.grant(root, PLANNER, probe, ["tests"], "r", "p", 6, CFG, REPO, now=NOW, wait=1)
    var = write_kit(tmp_path, "var.sh", GOOD_KIT.replace("tests/tools", "tests/$D"))
    with pytest.raises(Refusal):
        standing.grant(root, PLANNER, var, ["tests"], "r", "p", 6, CFG, REPO, now=NOW, wait=1)


# ---- prune -------------------------------------------------------------------------------------------------

def _job(root: Path, kit: Path, job: str, ended: str = "2026-11-01T00:00:00Z", status: str = "ended", cls: str = "heavy", ticket: str = "TCK-A") -> None:  # noqa: PLR0913 - a ledger-row fixture; each argument is one column a prune test sets
    add_row(root, job, ASKER, kit, status, {14: ended})
    folder = root / "host_runs" / job
    folder.mkdir(parents=True)
    (folder / "console.log").write_text("x" * 100, encoding="utf-8")
    ledger.set_columns(root, job, {7: status})
    with ledger.locked(root):
        ext.ext_table(root).upsert({"id": job, "class": cls, "approver_role": "p", "approver_instance": "p", "approval_path": "planner",
                                    "standing_id": "-", "approved_sha": "-", "ticket": ticket})


def test_prune_skips_keep_preport_open_ticket_cited_and_young(tmp_path: Path) -> None:
    """Prune skips keep preport open ticket cited and young."""
    root = make_root(tmp_path)
    kit = write_kit(tmp_path, "kit.sh")
    _job(root, kit, "q1")
    _job(root, kit, "q2")
    (root / "host_runs/q2/keep").write_text("keep: PR 1", encoding="utf-8")
    add_row(root, "q3", ASKER, kit, "ended", {14: "2026-11-01T00:00:00Z"})
    (root / "host_runs/q3").mkdir(parents=True)  # pre-port: no ext row
    _job(root, kit, "q4", ticket="TCK-OPEN")
    _job(root, kit, "q5")
    _job(root, kit, "q6", ended="2026-12-19T00:00:00Z")
    _job(root, kit, "q7", cls="measure")
    picked, skipped = prune.plan(root, CFG, lambda t: t != "TCK-OPEN", lambda j: j == "q5", now=NOW)
    assert {c.job_id for c in picked} == {"q1"} and picked[0].bytes == 100
    assert {s.job_id for s in skipped} == {"q2", "q3", "q4", "q5", "q6", "q7"}


def test_prune_apply_refuses_without_owner_approval_and_dry_run_deletes_nothing(tmp_path: Path) -> None:
    """Prune apply refuses without owner approval and dry run deletes nothing."""
    root = make_root(tmp_path)
    kit = write_kit(tmp_path, "kit.sh")
    _job(root, kit, "q1")
    picked, _ = prune.plan(root, CFG, lambda t: True, lambda j: False, now=NOW)
    assert (root / "host_runs/q1").is_dir()
    with pytest.raises(PermissionError, match="owner approval"):
        prune.apply(root, dataclasses.replace(CFG, prune_owner_ref=""), picked)
    assert (root / "host_runs/q1").is_dir()


def test_prune_apply_with_a_recorded_approval_deletes_logs_and_marks(tmp_path: Path) -> None:
    """Prune apply with a recorded approval deletes logs and marks."""

    root = make_root(tmp_path)
    kit = write_kit(tmp_path, "kit.sh")
    _job(root, kit, "q1")
    picked, _ = prune.plan(root, CFG, lambda t: True, lambda j: False, now=NOW)
    done = prune.apply(root, dataclasses.replace(CFG, prune_owner_ref="1093#test"), picked, now=NOW)
    assert [c.job_id for c in done] == ["q1"] and not (root / "host_runs/q1").exists()
    assert "q1\t100" in (root / prune.LOG).read_text(encoding="utf-8")
    assert ext_of(root, "q1")["pruned_bytes"] == "100"
    assert ledger.get(root, "q1") is not None
