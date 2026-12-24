"""The kit's hunger and predation spies and their tables: fake states and a fixture cut from a real table (no ``src`` import, no host)."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from tools.rpg_measure.behaviour_probes import cell_probe
from tools.rpg_measure.behaviour_probes import spies as spy_lib
from tools.test_architecture.behaviour_kit.cells_stage import CellsStage
from tools.test_architecture.behaviour_kit.model import StageResult

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "behaviour_kit" / "hunger_q92_crowded_frontier.json"
HUNGER = spy_lib._module("hunger", spy_lib.HERE / "hunger.py", "_test_spy_")
PREDATION = spy_lib._module("predation", spy_lib.HERE / "predation.py", "_test_spy_")
PREDATION_FIXTURE = FIXTURE.parent / "predation_q271_crowded_frontier.json"
BARS = HUNGER.load_bars()
hunger_table = spy_lib.load_summary("hunger", spy_lib.HERE)
predation_table = spy_lib.load_summary("predation", spy_lib.HERE)


def body(eid, hunger=0.0, alive=True, kind="human", gold=0, record=None, reason=None):
    return NS(id=eid, kind=kind, combat=NS(alive=alive), biological=NS(hunger=hunger), inventory=NS(gold=gold, items=[]),
              lifecycle=NS(death_record=record, death_reason=reason, passive_death_cause=None))


def state(tick, *bodies):
    return NS(tick=tick, entities={b.id: b for b in bodies}, corpses={})


def update(results=None, added=()):
    return NS(entity_updates={1: NS(intent_results=results)} if results is not None else {}, entities_add=[NS(id=i) for i in added])


def observer():
    return HUNGER.Observer(BARS, lambda e: e.kind, lambda e: 0.0 if e.kind == "golem" else 0.05)


def run(obs, *states, updates=None):
    for i in range(1, len(states)):
        obs.observe(states[i - 1], states[i], (updates or {}).get(i) or update())
    obs.snapshot(states[-1])
    return obs.report()


# ---------------------------------------------------------------------------------------------------------------------------- the hunger observer


def test_the_spies_load_through_the_library_and_the_data_file_is_pinned():
    hunger, predation = spy_lib.load("hunger"), spy_lib.load("predation")
    assert (hunger.kind, predation.kind) == ("patch", "patch") and not hunger.needs_cause_record
    assert sorted(spy_lib.pinned_extras(hunger)) == ["hunger_bars.json", "hunger_summary.py"]


def test_a_backed_meal_resolves_a_crossing_and_a_free_one_does_not():
    ate = NS(accepted=True, source_kind="BUILDING", source_id=1)
    fed = run(observer(), state(0, body(1, 94.0, gold=5)), state(1, body(1, 96.0, gold=5)), state(2, body(1, 10.0, gold=3)), updates={2: update([ate])})
    free = run(observer(), state(0, body(1, 94.0, gold=5)), state(1, body(1, 96.0, gold=5)), state(2, body(1, 10.0, gold=5)), updates={2: update([ate])})
    assert [(e["resolved"], e["outcome"], e["free_meals"]) for e in fed["episodes"]] == [(True, "resolved_by_meal", 0)]
    assert [(e["resolved"], e["outcome"], e["free_meals"]) for e in free["episodes"]] == [(False, "alive_at_end", 1)]
    assert fed["days"][0]["crossings"] == 1 and fed["observed"] == 2


def test_rows_count_deaths_births_weakened_ticks_and_the_accounting_closes():
    out = run(observer(),
              state(0, body(1, 90.0), body(2, 0.0)),
              state(1, body(1, 90.0, alive=False, reason="STARVATION"), body(2, 0.0), body(3, 0.0)),
              state(2, body(1, 90.0, alive=False), body(2, 86.0), body(3, 0.0)),
              updates={1: update(added=[3])})
    row = out["days"][0]
    assert (row["start_living"], row["starvation_deaths"], row["births"]) == (2, 1, 1) and row["weakened_body_days"] == 1 / BARS["ticks_per_day"]
    group = out["groups"][0]
    assert group["accounting_closes"] and group["end_living"] == 2 and group["hunger_bearing"] and not group["extinction"]


def test_a_removed_living_body_is_a_death_and_a_second_apply_adds_no_tick():
    out = run(observer(), state(0, body(1, kind="golem")), state(1, body(1, kind="golem")), state(1))
    assert out["observed"] == 1 and out["groups"][0]["deaths_by_cause"] == {"REMOVED": 1} and out["groups"][0]["extinction"] and not out["groups"][0]["hunger_bearing"]


def test_the_report_can_be_read_twice():
    obs = observer()
    first = run(obs, state(0, body(1, 96.0)), state(1, body(1, 97.0)))
    assert obs.report() == first and first["episodes"][0]["outcome"] == "alive_at_end"


# ---------------------------------------------------------------------------------------------------------------------------- the hunger table


def test_the_table_reproduces_the_q92_lines_for_crowded_frontier():
    doc = json.loads(FIXTURE.read_text(encoding="utf-8"))
    out = hunger_table(doc["cells"])
    cut = next(i for i, line in enumerate(out["notes"]) if line.startswith("===== FINDINGS"))
    assert out["notes"][:cut] == doc["table_lines"] and len(doc["table_lines"]) > 40
    assert out["findings"] == [] and out["stops"] == []


def _cell(**over):
    cell = {"ticks": 4800, "observed": 4800, "ticks_per_day": 2400, "flag_day_fraction": 0.1, "days": [], "episodes": [],
            "groups": [{"species": "orc", "hunger_bearing": True, "deaths_by_cause": {}, "starvation_deaths": 0, "extinction": False, "accounting_closes": True}]}
    cell.update(over)
    return cell


def test_a_head_only_unresolved_crossing_is_a_finding_and_a_censored_one_is_not():
    episode = {"eid": 7, "species": "orc", "how": "crossed", "resolved": False, "free_meals": 0, "end_tick": 4800, "outcome": "alive_at_end"}
    old = hunger_table({"cells_base_w_s1": _cell(), "cells_head_w_s1": _cell(episodes=[{**episode, "tick": 100}])})
    late = hunger_table({"cells_base_w_s1": _cell(), "cells_head_w_s1": _cell(episodes=[{**episode, "tick": 4000}])})
    both = hunger_table({"cells_base_w_s1": _cell(episodes=[{**episode, "tick": 100}]), "cells_head_w_s1": _cell(episodes=[{**episode, "tick": 100}])})
    assert len(old["findings"]) == 1 and "still unresolved" in old["findings"][0]
    assert late["findings"] == [] and both["findings"] == []


def test_a_new_extinction_is_a_finding_and_a_short_run_or_open_accounting_is_a_stop():
    gone = [{**_cell()["groups"][0], "extinction": True}]
    broken = [{**_cell()["groups"][0], "accounting_closes": False}]
    out = hunger_table({"cells_base_w_s1": _cell(), "cells_head_w_s1": _cell(groups=gone)})
    assert out["stops"] == [] and len(out["findings"]) == 1 and "extinct on head" in out["findings"][0]
    assert any(n.endswith("not censored): 0") for n in out["notes"]) and not any("extinct" in n for n in out["notes"])
    assert hunger_table({"cells_base_w_s1": _cell(groups=gone), "cells_head_w_s1": _cell(groups=gone)})["findings"] == []
    assert "saw 1 of 4800" in hunger_table({"cells_base_w_s1": _cell(), "cells_head_w_s1": _cell(observed=1)})["stops"][0]
    assert "does not close" in hunger_table({"cells_base_w_s1": _cell(), "cells_head_w_s1": _cell(groups=broken)})["stops"][0]


# ---------------------------------------------------------------------------------------------------------------------------- predation


def kills():
    return PREDATION.Kills(lambda prior, killer, victim: ("PREDATION", True) if killer.kind == "wolf" else ("FACTION_HOSTILE", False), lambda e: e.kind)


def dead(cause, attacker, eid=2, kind="goblin"):
    return body(eid, alive=False, kind=kind, record=NS(cause=cause, last_attacker_id=attacker))


def test_each_kill_cause_is_counted_once_by_species_and_relation():
    for cause in PREDATION.KILL_CAUSES:
        found = kills()
        prior = state(0, body(1, kind="wolf"), body(2, kind="goblin"))
        after = state(1, body(1, kind="wolf"), dead(cause, 1))
        found.observe(prior, after)
        found.observe(after, state(2, body(1, kind="wolf"), dead(cause, 1)))
        assert found.report() == [{"attacker": "wolf", "victim": "goblin", "relation": "PREDATION", "feeding": True, "kills": 1, "first_tick": 1}]


def test_a_record_written_a_tick_after_the_body_fell_is_still_a_kill_and_a_revived_body_can_die_again():
    found = kills()
    wolf = body(1, kind="wolf")
    fell = state(1, wolf, body(2, alive=False, kind="goblin"))
    found.observe(state(0, wolf, body(2, kind="goblin")), fell)
    recorded = state(2, wolf, dead("COMBAT", 1))
    found.observe(fell, recorded)
    revived = state(3, wolf, body(2, kind="goblin"))
    found.observe(recorded, revived)
    found.observe(revived, state(4, wolf, dead("COMBAT", 1)))
    assert [r["kills"] for r in found.report()] == [2]


def test_other_causes_are_not_kills_and_a_killer_not_on_record_is_counted_apart():
    found = kills()
    prior = state(0, body(1, kind="wolf"), body(2, kind="goblin"), body(3, kind="goblin"))
    found.observe(prior, state(1, body(1, kind="wolf"), dead("STARVATION", None), dead("COMBAT", 99, eid=3)))
    assert found.report() == [] and found.no_attacker == 1


@pytest.mark.parametrize("form", ["state", "night_tick"])
def test_the_relation_call_form_is_read_from_the_signature(form):
    seen = {}

    def by_state(entity, other, source=None, *, state):
        seen.update(state=state)
        return NS(name="PREDATION")

    def by_night_tick(entity, other, source=None, *, night=False, tick=None):
        seen.update(night=night, tick=tick)
        return NS(name="PREDATION")

    relation = by_state if form == "state" else by_night_tick
    at = NS(tick=7, world_time=3)
    classify = PREDATION.make_classify(relation, lambda s, attacker, victim: True, lambda world_time: world_time == 3)
    assert classify(at, NS(id=1), NS(id=2)) == ("PREDATION", True)
    assert seen == ({"state": at} if form == "state" else {"night": True, "tick": 7})


def test_an_unknown_relation_signature_is_refused():
    with pytest.raises(ValueError, match="unsupported relation"):
        PREDATION.relation_form(lambda entity, other: None)


def _kill(attacker, victim, n=1, feeding=True):
    return {"attacker": attacker, "victim": victim, "relation": "PREDATION" if feeding else "FACTION_HOSTILE", "feeding": feeding, "kills": n, "first_tick": 1}


def _pred(rows, people=("human", "orc")):
    return {"kills": rows, "people": list(people), "no_attacker": 0, "ticks": 10, "observed": 10}


def test_a_new_same_species_or_person_on_person_predation_pair_on_head_is_a_stop():
    base = _pred([_kill("wolf", "goblin", 3), _kill("orc", "human", 1, feeding=False)])
    stops = lambda rows: predation_table({"cells_base_w_s1": base, "cells_head_w_s1": _pred(rows)})["stops"]  # noqa: E731
    assert stops([_kill("wolf", "goblin", 9), _kill("human", "small_plant_eater")]) == []
    assert "same-species" in stops([_kill("wolf", "wolf")])[0]
    assert "person-on-person" in stops([_kill("orc", "human")])[0]
    assert stops([_kill("orc", "human", feeding=False)]) == []


def test_the_pair_table_prints_base_to_head_counts():
    out = predation_table({"cells_base_w_s1": _pred([_kill("wolf", "goblin", 3)]), "cells_head_w_s1": _pred([_kill("wolf", "goblin", 5)]),
                           "cells_head_w_s2": _pred([_kill("wolf", "goblin", 1)])})
    assert "   wolf kills goblin relation=PREDATION feeding=True: 3 -> 6" in out["notes"]


def test_a_predation_spy_that_missed_ticks_is_a_stop():
    short = {**_pred([]), "observed": 4}
    assert "saw 4 of 10 ticks" in predation_table({"cells_base_w_s1": _pred([]), "cells_head_w_s1": short})["stops"][0]


def test_real_predation_records_give_equal_counts_and_no_stop():
    real = json.loads(PREDATION_FIXTURE.read_text(encoding="utf-8"))
    cells = {f"cells_{arm}_w_s42": {**real[arm], "ticks": 3000, "observed": 3000} for arm in ("base", "head")}  # q271 predates the tick count
    out = predation_table(cells)
    rows = [line for line in out["notes"] if " kills " in line and "relation=" in line]
    assert out["stops"] == [] and rows and sum(k["kills"] for k in real["head"]["kills"]) == 25
    assert all(line.rsplit(": ", 1)[1].split(" -> ")[0] == line.rsplit(" -> ", 1)[1] for line in rows)


# ---------------------------------------------------------------------------------------------------------------------------- the library changes


def test_a_patched_staticmethod_is_restored_as_a_staticmethod():
    class Thing:
        @staticmethod
        def act():
            return 1

    decl = NS(patch_targets=("m.Thing.act",))
    st = cell_probe._SpyState(decl, NS(on_call=lambda *a: None))
    undo = cell_probe._patch([st], NS(), resolve=lambda dotted: (Thing, "act"))
    assert Thing().act() == 1 and st.calls["m.Thing.act"] == 1
    for fn in undo:
        fn()
    assert isinstance(vars(Thing)["act"], staticmethod) and Thing().act() == 1


def test_a_head_cells_records_carry_its_first_differing_tick():
    def doc(hashes, records):
        return {"spies": {"state_hash": {"records": {"hashes": hashes}}, "x": {"records": records}}}

    seen = {}
    docs = {"cells_base_w_s1": doc([[1, "a"], [2, "b"]], {"n": 1}), "cells_head_w_s1": doc([[1, "a"], [2, "c"]], {"n": 2})}
    CellsStage._summarise(StageResult("cells"), docs, "x", lambda cells: seen.update(cells) or [])
    assert seen["cells_head_w_s1"] == {"n": 2, "first_diff": 2} and seen["cells_base_w_s1"] == {"n": 1}
