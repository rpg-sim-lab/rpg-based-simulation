"""The power score numbers of one run, against counts worked out by hand on a made-up record."""
import json
from types import SimpleNamespace

import pytest
import yaml

from tools.rpg_measure import cause_record_reader
from tools.test_architecture import nightly_batch_metrics as metrics, nightly_batch_power as power
from tools.test_architecture.nightly_batch_activity import Power, load_settings

LIMITS = Power(gap_ticks=100, equal_up_to=1.2, double=2, watch_fewest=10)
#: score = health x attack, so a body of health 10 and attack 10 has 100
PLAIN = power.Weights("2027-01-01", "abcdef0123", 100.0, {"health": 1.0, "attack": 1.0, "defence": 0.0, "quickness": 0.0, "graze": 0.0})


def _blow(tick, attacker, victim, species="wolf"):
    return {"type": "attack", "tick": tick, "attacker": {"eid": attacker, "species": species}, "victim": {"eid": victim, "species": "human"},
            "outcome": "hit", "damage": 1}


def _death(tick, eid, killer):
    return {"type": "death", "tick": tick, "eid": eid, "cause": "COMBAT", "killer": None if killer is None else {"eid": killer}}


def _snapshot(hp, atk, max_hp=999):
    return {"hp": hp, "max_hp": max_hp, "atk": atk, "def_stat": 0.0, "quickness": 1.0, "graze": 0.0}


def _start(tick, struck, striker, struck_snapshot, striker_snapshot):
    return {"event_type": "combat_engagement_started", "tick": tick, "entity_id": struck, "target_id": striker,
            "payload": {"defender_snapshot": struck_snapshot, "attacker_snapshot": striker_snapshot}}


def _block(events, attacks, deaths=(), living=()):
    return power.power_of(events, attacks, list(deaths), list(living), PLAIN, LIMITS)


def test_the_sheets_of_the_arena_fights_give_the_scores_written_with_the_weights():
    """The stats each body had in those fights, not today's: the level-up rules change, the fights behind the weights do not."""
    written = yaml.safe_load(power.WEIGHTS.read_text(encoding="utf-8"))["scores"]
    weights = power.load_weights()
    fought = {"human-1": (100, 10, 0, 10, 0.05), "wolf-1": (45, 12, 3, 10, 0.05), "orc-5+quickness": (172, 33.5, 7.7, 15, 0.05),
              "orc-5+graze": (172, 33.5, 7.7, 10, 0.2), "troll-10": (329, 58, 17, 10, 0.05)}
    for name, stats in fought.items():
        assert power.score(dict(zip(power.STATS, stats)), weights) == pytest.approx(written[name], rel=0.005), name


def test_no_attack_is_zero_and_a_missing_stat_or_full_graze_is_no_score():
    stats = {"health": 10, "attack": 10, "defence": 0, "quickness": 1, "graze": 0}
    assert power.score(stats, PLAIN) == 100
    for name in ("attack", "health", "quickness"):
        assert power.score({**stats, name: 0}, PLAIN) == 0
    assert power.score({**stats, "graze": 1}, PLAIN) is None
    for name in power.STATS:
        assert power.score({**stats, name: None}, PLAIN) is None


def test_a_struck_body_that_hits_back_and_writes_a_second_start_is_one_fight_of_the_first_striker():
    events = [_start(5, 2, 1, _snapshot(10, 10), _snapshot(30, 10)), _start(6, 1, 2, _snapshot(30, 10), _snapshot(9, 10))]
    block = _block(events, [_blow(5, 1, 2), _blow(6, 2, 1, "human")], [_death(8, 2, 1)])
    assert (block["fights"], block["judged"]) == (1, 1)
    assert block["began"] == {"wolf": [1, 0, 0, 0]}  # 300 begins against 100
    assert block["winners"] == [[0, 0], [0, 0], [1, 0]] and block["no_winner"] == 0


def test_a_pause_of_the_limit_keeps_a_fight_one_tick_more_parts_it_and_a_death_ends_it():
    assert len(power.fights_of([_blow(1, 1, 2), _blow(101, 2, 1)], [], 100)) == 1
    assert len(power.fights_of([_blow(1, 1, 2), _blow(102, 2, 1)], [], 100)) == 2
    parted = power.fights_of([_blow(1, 1, 2), _blow(5, 1, 2)], [_death(1, 2, 1)], 100)
    assert [(fight.first, fight.winner) for fight in parted] == [(1, 1), (5, None)]


def test_a_third_body_makes_the_fight_helped_and_keeps_it_out_of_the_tables_of_two():
    events = [_start(1, 2, 1, _snapshot(10, 10), _snapshot(5, 10))]
    block = _block(events, [_blow(1, 1, 2), _blow(2, 3, 2), _blow(3, 1, 2)], [_death(3, 2, 1)])
    assert block["fights"] == 2 and block["judged"] == 1  # the third body's own fight has no start event
    assert block["began"] == {} and block["winners"] == [[0, 0], [0, 0], [0, 0]]
    assert block["began_helped"] == [0, 0, 1, 0]  # 50 against 100: exactly half is "the weaker"


def test_a_death_by_a_hazard_or_by_a_third_body_gives_no_winner():
    for killer in (None, 3):
        (fight,) = power.fights_of([_blow(1, 1, 2)], [_death(2, 2, killer)], 100)
        assert fight.winner is None
    assert power.fights_of([_blow(1, 1, 2)], [_death(3, 2, 1)], 100)[0].winner == 1
    assert power.fights_of([_blow(1, 1, 2)], [_death(4, 2, 1)], 100)[0].winner is None


def test_a_start_after_a_wound_is_not_judged_but_the_fight_is_counted():
    block = _block([_start(3, 1, 2, _snapshot(10, 10), _snapshot(10, 10))], [_blow(1, 1, 2), _blow(3, 2, 1)])
    assert (block["fights"], block["judged"], block["began"]) == (1, 0, {})


def test_the_limits_of_the_buckets_from_both_sides():
    began = {(121, 100): 0, (120, 100): 1, (100, 100): 1, (100, 120): 1, (100, 121): 2, (50, 100): 2, (49, 100): 3,
             (0, 0): 1, (0, 5): 3, (5, 0): 0}
    assert {pair: power.began_bucket(*pair, LIMITS) for pair in began} == began
    gaps = {(100, 120): 0, (121, 100): 1, (100, 200): 1, (201, 100): 2, (0, 5): 2}
    assert {pair: power.gap_bucket(*pair, LIMITS) for pair in gaps} == gaps


def test_equal_scores_have_no_weaker_one():
    block = _block([_start(1, 2, 1, _snapshot(10, 10), _snapshot(10, 10))], [_blow(1, 1, 2)], [_death(1, 2, 1)])
    assert block["winners"] == [[0, 0], [0, 0], [0, 0]] and block["no_winner"] == 0


def test_current_health_counts_at_the_start_and_full_health_at_the_end():
    events = [_start(1, 2, 1, _snapshot(20, 10), _snapshot(10, 10, max_hp=100))]
    living = [("wolf", 3, {"health": 100, "attack": 10, "defence": 0, "quickness": 1, "graze": 0})]
    block = _block(events, [_blow(1, 1, 2)], living=living)
    assert block["began"] == {"wolf": [0, 0, 1, 0]} and block["scores"] == {"wolf": [[3, 1000]]}


def _entity(eid, kind, level, max_hp, alive=True):
    combat = SimpleNamespace(alive=alive, max_hp=max_hp, atk=10.0, def_stat=0.0, readiness_speed=10.0, evasion=0.0)
    return SimpleNamespace(id=eid, kind=kind, identity=SimpleNamespace(evolution_level=level), combat=combat,
                           lifecycle=SimpleNamespace(active=True))


def test_one_made_up_run_is_filled_and_a_broken_event_file_is_not_read(tmp_path, monkeypatch):
    monkeypatch.setattr(power, "load_weights", lambda: PLAIN)
    events = [_start(1, 2, 1, _snapshot(10, 10), _snapshot(30, 10)), {"event_type": "combat_damage", "tick": 1}]
    path = tmp_path / "simulation_events.jsonl"
    path.write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")
    state = SimpleNamespace(entities={1: _entity(1, "wolf", 2, 30), 2: _entity(2, "human", 1, 10, alive=False)})
    run = SimpleNamespace(events_path=path, state=state, event_stats={"by_type": {"combat_engagement_started": 1}})
    record = cause_record_reader.Record({}, [_blow(1, 1, 2), _blow(2, 1, 2), _death(2, 2, 1)], None)
    assert metrics.power(run, record) == {
        "weights": {"date": "2027-01-01", "commit": "abcdef0123"},
        "settings": {"gap_ticks": 100, "equal_up_to": 1.2, "double": 2, "watch_fewest": 10},
        "began": {"wolf": [1, 0, 0, 0]}, "began_helped": [0, 0, 0, 0], "winners": [[0, 0], [0, 0], [1, 0]], "no_winner": 0,
        "fights": 1, "judged": 1, "scores": {"wolf": [[2, 300]]}}
    assert load_settings().power == LIMITS
    run.event_stats = {"by_type": {"combat_engagement_started": 2}}
    assert "1 combat_engagement_started row(s) of 2" in metrics.power(run, record)["not_read"]
    path.write_text("{not json\n", encoding="utf-8")
    assert set(metrics.power(run, record)) == {"not_read"}
