"""Temporary trace: which phase of the kill tick loses the killer's cleared walk."""
from unittest import mock

import pytest

from src.engine import pipeline
from tests.mechanic_scenarios.test_a_hunter_goes_to_the_prey_its_blow_killed import _hunt, _until_the_kill


def _nav(upd, hunter_id):
    ent = upd.entity_updates.get(hunter_id)
    nav = ent.navigation if ent else None
    if nav is None:
        return "-"
    return f"set={nav.target_set} clear={nav.target_clear} mode={nav.movement_mode_set} path={nav.path_set}"


@pytest.mark.parametrize("kind", ["spider"])
def test_trace(kind):
    state, hunter_id, prey_id = _hunt(kind, 4)
    rows = []
    real = pipeline.dispatch_phase

    def traced(ff, name, st, upd, fn):
        got = real(ff, name, st, upd, fn)
        body = st.entities[hunter_id]
        rows.append((st.tick, f"{st.tick} {name}: {_nav(got, hunter_id)} | stored={body.navigation.target} {body.navigation.movement_mode} swing={body.action}"[:300]))
        return got

    with mock.patch.object(pipeline, "dispatch_phase", traced):
        killed = _until_the_kill(state, hunter_id, prey_id)
    body = killed.entities[hunter_id]
    out, last = [], None
    for tick, row in rows:
        if tick < killed.tick - 1:
            continue
        changed = row.split(": ", 1)[1]
        if changed != last or "action_routing" in row or "strategic" in row:
            out.append(row)
        last = changed
    out.append(f"after {killed.tick}: stored={body.navigation.target} {body.navigation.movement_mode} pos={body.navigation.position}")
    raise AssertionError("\n".join(out))
