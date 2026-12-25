"""The shorter SessionStart text of a headless worker
(TCK-20261223-HEADLESS-WORKER-LOG-PRUNING-ROSTER-FIELDS-AND-START-TRIMS)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

_REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from tools.sessions import headless_runs as hr  # noqa: E402
from tools.sessions import session_start_hook as hook  # noqa: E402
from tools.sessions import state as st  # noqa: E402
from tools.sessions.roster import load_roster  # noqa: E402

ROLE = "agent-working-implementer-u24"
SLOT = f"{ROLE}-3"
NOTE = "## NOW\nNOTE-BODY-OF-THE-SEAT\n"


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A state root with one known run, a handover note to leave out, and no `gh`, graph or transit side effects."""
    state = tmp_path / "state"
    hr._write(state, hr.RunRecord(
        run_id="r-known", ticket_id="TCK-1", seat=SLOT, role=ROLE, phase="build", step="x", planner="p",
        host_lead="l", session_id="s", worktree=str(tmp_path), branch="b", base_sha="0" * 40, supervisor=None,
        started_at="2026-12-25T00:00:00Z", deadline_at="2026-12-25T01:00:00Z", max_budget_usd=1.0))
    note = tmp_path / "home" / load_roster(_REPO_ROOT).role(ROLE).handover
    note = note.with_name(f"{note.stem}-3{note.suffix}")
    note.parent.mkdir(parents=True)
    note.write_text(NOTE, encoding="utf-8")
    monkeypatch.setattr(hook, "handover_base", lambda _root: tmp_path / "home")
    monkeypatch.setattr(hook, "link_shared_graph", lambda _tree: "linked")
    monkeypatch.setattr(hook, "_disk_line", lambda _root: "DISK-LINE")
    monkeypatch.setattr(hook, "_graphify_line", lambda _root: "GRAPHIFY-LINE")
    monkeypatch.setattr(hook, "_sync_line", lambda: "SYNC-LINE")
    monkeypatch.setenv(hook.ISSUES_OFF_ENV, "off")
    return tmp_path, state


def _text(world, run_id: str | None, slot: str = SLOT) -> str:
    cwd, state = world
    environ = {"SESSION_ROLE": slot, **({hr.MARKER: run_id} if run_id else {})}
    return hook.build_context({"source": "startup", "session_id": "s1", "cwd": str(cwd)}, environ, _REPO_ROOT, state)


LEFT_OUT = ("NOTE-BODY-OF-THE-SEAT", "DISK-LINE", "GRAPHIFY-LINE", "SYNC-LINE", "linked graphify-out", "handover note")


def test_a_worker_gets_the_card_and_the_binding_result_only(world):
    interactive, worker = _text(world, None), _text(world, "r-known")
    assert all(line in interactive for line in LEFT_OUT)
    assert f"You are `{ROLE}`" in worker and f"you are instance `{SLOT}`" in worker
    assert not any(line in worker for line in LEFT_OUT) and len(worker) < len(interactive)
    assert st.read_instance(world[1], SLOT) is not None


def test_a_writer_lease_that_is_not_taken_still_shows_to_a_worker(world):
    # only slot 1 asks for the lease; another role holds it here
    cwd, state = world
    st.take_lease(state, str(cwd.resolve()), "someone-else", "sid", None)
    assert "WRITER LEASE NOT TAKEN" in _text(world, "r-known", slot=ROLE)


def test_an_unknown_run_id_gives_the_full_text(world):
    assert _text(world, "r-unknown") == _text(world, None)
