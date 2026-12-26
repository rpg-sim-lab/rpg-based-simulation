"""The scored brain's arithmetic (design v3, sections 4 and 10): each row of the first table of section 10, the chase rows, and the rules of the one comparison.

The rows are the design's verification of the shipped numbers, so they are read from the shipped data. ``band_gap`` is the deciding body's band minus the other's.
"""
import ast
from pathlib import Path

import pytest

from src.content.decision_settings import decision_settings
from src.content.repository import CatalogRepository
from src.core.decision_bids import (
    BodyInputs, Proposal, StrikeInputs, ThreatInput, ThreatStanding, answer_bids, broken_checks, carry_on_bid, choose, danger,
    motive_for_engaging, score_scale_max,
)
from src.core.held_intent import HeldAction, HeldIntent, IntentSubject, SubjectKind
from src.core.strategic import GoalKind, ProjectKind

WOLF = 7
ENGAGED, CLOSING, NEAR, IN_VIEW = ThreatStanding.ENGAGED, ThreatStanding.CLOSING, ThreatStanding.NEAR, ThreatStanding.IN_VIEW


@pytest.fixture(scope="module")
def rules():
    repo = CatalogRepository("data/content")
    repo.load_all()
    return decision_settings(repo)


def _bids(rules, standing, gap, *, hurt=0.0, bravery=0.5, safety=0.9, stamina=1.0, motive=0.0, hits=0, way_out=True, reach=True,
          grudge=0.0, taken_share=0.0):
    level = danger((ThreatInput(WOLF, standing, gap),), hurt, rules)
    body = BodyInputs(bravery=bravery, stamina_share=stamina, safety=safety, counted_hits=hits, way_out=way_out)
    strike = StrikeInputs(WOLF, standing, gap, motive, grudge, taken_share) if reach else None
    return level, answer_bids(level, body, strike, rules)


# --- design v3 section 10, the first table ----------------------------------------------------------------------------------------------------------

# name, standing, gap, inputs, danger, flee, strike, other bid
ROWS = [
    ("wounded starving worker, idle hostile far off", NEAR, -1, {"hurt": 0.98}, 50, 50, 13, 160),
    ("hunger 95, stronger foe closing", CLOSING, -1, {}, 180, 180, 47, 155),
    ("hunger 95, equal foe closing", CLOSING, 0, {}, 150, 150, 71, 155),
    ("hunger 95, equal foe closing, 10% hurt", CLOSING, 0, {"hurt": 0.1}, 160, 160, 76, 155),
    ("hunger 80, equal foe closing", CLOSING, 0, {}, 150, 150, 71, 140),
    ("hunger 95, equal foe biting", ENGAGED, 0, {"hurt": 0.11}, 180, 180, 85, 155),
    ("orc beside the shopkeeper it chose to fight", NEAR, 1, {"bravery": 0.65, "safety": 0.75, "motive": 85}, 8, 3, 92, 0),
    ("worker who chose a fight, equal idle foe beside", NEAR, 0, {"motive": 80}, 38, 38, 62, 0),
    ("guard bitten by a weaker goblin", ENGAGED, 1, {"hurt": 0.05, "bravery": 0.55, "safety": 0.75}, 180, 87, 180, 100),
    ("timid goblin cornered by a wolf", ENGAGED, -1, {"hurt": 0.3, "bravery": 0.0, "safety": 0.75, "stamina": 0.0, "way_out": False}, 200, 0, 200, 155),
]


@pytest.mark.parametrize("name,standing,gap,inputs,level,flee,strike,other", ROWS, ids=[r[0] for r in ROWS])
def test_first_table_row(rules, name, standing, gap, inputs, level, flee, strike, other):
    got_level, bids = _bids(rules, standing, gap, **inputs)
    assert got_level == pytest.approx(level, abs=0.51)
    assert bids.flee == pytest.approx(flee, abs=0.51)
    assert bids.strike == pytest.approx(strike, abs=0.51)
    winner = max((bids.flee, "flee"), (bids.strike, "strike"), (other, "other"))[1]
    assert winner == max((flee, "flee"), (strike, "strike"), (other, "other"))[1]


@pytest.mark.parametrize("bravery,motive,strike_total,wins", [
    (0.5, 80, 149, HeldAction.FLEE), (0.5, 100, 160, HeldAction.FLEE), (0.9, 96, 187, HeldAction.STRIKE),
])
def test_a_bandit_struck_by_an_equal_guard(rules, bravery, motive, strike_total, wins):
    level, bids = _bids(rules, ENGAGED, 0, hurt=0.1, bravery=bravery, safety=0.75, motive=motive)
    subject = IntentSubject(SubjectKind.BODY, (WOLF,))
    held = HeldIntent(HeldAction.STRIKE, subject, 1)
    choice = choose((Proposal(HeldAction.FLEE, subject, bids.flee), Proposal(HeldAction.STRIKE, subject, bids.strike)), held, rules)
    assert (level, bids.flee) == (pytest.approx(180), pytest.approx(180))
    assert choice.scored[1].total == pytest.approx(strike_total, abs=0.51)
    assert choice.winner.proposal.action is wins


def test_a_cornered_attacker_out_of_reach_has_no_answer_and_no_danger_bid(rules):
    level, bids = _bids(rules, CLOSING, 0, hurt=0.3, safety=0.75, stamina=0.0, way_out=False, reach=False)
    assert level == pytest.approx(180)
    assert (bids.flee, bids.strike) == (0, None)
    choice = choose((Proposal(HeldAction.FLEE, None, bids.flee), Proposal(None, None, 155)), None, rules)
    assert choice.winner.proposal.action is None


# --- hits since fleeing (plan input v2, the guard and the wolf) -------------------------------------------------------------------------------------

@pytest.mark.parametrize("hits,hp,flee_total,strike_total", [(1, 49, 215, 71), (2, 43, 215, 95), (3, 37, 215, 142), (4, 31, 156, 200)])
def test_each_counted_hit_lowers_the_chance_to_get_away_and_at_four_the_guard_turns(rules, hits, hp, flee_total, strike_total):
    _, bids = _bids(rules, ENGAGED, -1, hurt=1 - hp / 120, bravery=0.55, safety=0.75, hits=hits)
    subject = IntentSubject(SubjectKind.BODY, (WOLF,))
    choice = choose((Proposal(HeldAction.FLEE, subject, bids.flee), Proposal(HeldAction.STRIKE, subject, bids.strike)),
                    HeldIntent(HeldAction.FLEE, subject, 1), rules)
    assert [s.total for s in choice.scored] == [pytest.approx(flee_total, abs=0.51), pytest.approx(strike_total, abs=0.51)]
    assert choice.winner.proposal.action is (HeldAction.STRIKE if hits == 4 else HeldAction.FLEE)


@pytest.mark.parametrize("hits,flee,strike", [(4, 200, 142), (5, 0, 200)])
def test_against_a_foe_two_bands_stronger_it_turns_only_at_five_counted_hits(rules, hits, flee, strike):
    _, bids = _bids(rules, ENGAGED, -2, hurt=0.7, bravery=0.55, safety=0.75, hits=hits)
    assert (bids.flee, bids.strike) == (pytest.approx(flee, abs=0.51), pytest.approx(strike, abs=0.51))


def test_a_body_one_blow_from_death_has_the_chance_to_win_of_a_foe_two_bands_stronger(rules):
    body = BodyInputs(bravery=0.5, stamina_share=1.0, safety=0.75, counted_hits=0, way_out=True)
    level = danger((ThreatInput(WOLF, ENGAGED, 1),), 0.0, rules)

    def bids(gap, dying):
        return answer_bids(level, body, StrikeInputs(WOLF, ENGAGED, gap, one_blow_from_death=dying), rules)

    assert bids(1, True).strike == pytest.approx(bids(-2, False).strike)
    assert bids(1, True).strike < bids(1, False).strike


def test_counted_hits_are_ignored_when_there_is_nobody_to_strike(rules):
    level, bids = _bids(rules, ENGAGED, -1, hits=5, reach=False)
    assert bids.flee == pytest.approx(level)


# --- the chase rows ---------------------------------------------------------------------------------------------------------------------------------

# atk, def, max hp (data/content/entities/stat_profiles.yaml at the time of the design), bravery, safety
BODIES = {"worker": (10, 0, 100, 0.5, 0.9), "guard": (12, 4, 120, 0.55, 0.75), "wolf": (12, 3, 45, 0.85, 0.6),
          "goblin": (10, 2, 40, 0.75, 0.75), "orc": (18, 5, 150, 0.65, 0.75), "plant-eater": (3, 1, 20, 0.5, 0.9)}


def _band(name):
    atk, deff, max_hp = BODIES[name][:3]
    return sum(atk + deff * 0.5 + max_hp * 0.1 >= cut for cut in (16, 32, 64))


def _chase(rules, victim, attacker):
    """One hit per step on a victim that never wins a step back: f for a flight, S for a strike."""
    atk = BODIES[attacker][0]
    _, deff, max_hp, bravery, safety = BODIES[victim]
    damage = max(1, int(atk ** 2 / (atk + 2 * deff + 1)))
    subject = IntentSubject(SubjectKind.BODY, (WOLF,))
    hp, hits, held, log = max_hp, 0, None, ""
    while hp > damage:
        hp -= damage
        gap = max(0, _band(victim) - (hp < max_hp / 2)) - _band(attacker)
        _, bids = _bids(rules, ENGAGED, gap, hurt=1 - hp / max_hp, bravery=bravery, safety=safety, hits=hits)
        choice = choose((Proposal(HeldAction.FLEE, subject, bids.flee), Proposal(HeldAction.STRIKE, subject, bids.strike)), held, rules)
        action = choice.winner.proposal.action
        fled = held is not None or action is HeldAction.FLEE
        held = HeldIntent(action, subject, 1) if fled else None
        hits += int(fled)
        log += "S" if action is HeldAction.STRIKE else "f"
    return log


@pytest.mark.parametrize("victim,attacker,row", [
    # wolf<-guard: exact bids at the 4th step are 200.0 flee against 199.6 held strike; the design sheet showed them rounded to a tie. No rounding in choose() (rpg-planner, 2026-12-24).
    ("worker", "wolf", "fffSSSSSS"), ("worker", "orc", "fffff"), ("guard", "orc", "ffffSSSSS"), ("wolf", "guard", "ffSfSS"),
    ("goblin", "wolf", "ffff"), ("plant-eater", "wolf", "ff"), ("guard", "goblin", "SSSSSSSSSSSSfffSSSSSSSS"),
])
def test_chase_row(rules, victim, attacker, row):
    assert _chase(rules, victim, attacker) == row


# --- motive, grudge, carry on -----------------------------------------------------------------------------------------------------------------------

def test_a_victims_own_bites_add_no_grudge_and_an_old_grudge_adds_in_full(rules):
    # subtract what this fight added, then cap: a stored 3.0 with 40% of max hp taken has strength 1
    assert _bids(rules, ENGAGED, -1, grudge=0.4, taken_share=0.4)[1].grudge_term == 0
    assert _bids(rules, ENGAGED, -1, grudge=3.0, taken_share=0.4)[1].grudge_term == pytest.approx(40)


def test_a_grudge_against_a_near_threat_adds_nothing(rules):
    assert _bids(rules, NEAR, 0, grudge=3.0)[1].grudge_term == 0


def test_the_motive_to_engage_reads_bravery_and_stamina(rules):
    assert motive_for_engaging(0.5, 1.0, 1.0, rules) == pytest.approx(80)
    assert motive_for_engaging(0.0, 0.0, 1.0, rules) == pytest.approx(40)
    assert motive_for_engaging(0.5, 1.0, 0.2, rules) == pytest.approx(16)


def test_carry_on_is_on_the_goal_scale_and_capped(rules):
    assert carry_on_bid(GoalKind.HARVESTING, 240, rules) == 160
    assert carry_on_bid(GoalKind.HARVESTING, 55, rules) == pytest.approx(55)
    assert carry_on_bid(ProjectKind.COMBAT, 1.45, rules) == pytest.approx(50)
    assert (score_scale_max(GoalKind.HARVESTING, rules), score_scale_max(ProjectKind.COMBAT, rules)) == (100, 2.9)


# --- danger -----------------------------------------------------------------------------------------------------------------------------------------

def test_engaged_and_closing_add_up_to_the_cap_and_only_the_worst_near_threat_counts(rules):
    closing = ThreatInput(1, CLOSING, 1)
    assert danger((closing, ThreatInput(2, CLOSING, 1)), 0.0, rules) == pytest.approx(60)
    assert danger((ThreatInput(1, ENGAGED, 0), ThreatInput(2, CLOSING, 0)), 0.0, rules) == 200
    assert danger((ThreatInput(1, NEAR, -2), ThreatInput(2, NEAR, -2)), 0.0, rules) == pytest.approx(50)
    assert danger((closing, ThreatInput(2, NEAR, -2)), 0.0, rules) == pytest.approx(50)
    assert danger((ThreatInput(1, IN_VIEW, -2),), 0.5, rules) == 0


# --- the comparison ---------------------------------------------------------------------------------------------------------------------------------

def _pair(flee, strike):
    subject = IntentSubject(SubjectKind.BODY, (WOLF,))
    return Proposal(HeldAction.FLEE, subject, flee), Proposal(HeldAction.STRIKE, subject, strike)


@pytest.mark.parametrize("held_action", [HeldAction.FLEE, HeldAction.STRIKE])
def test_two_near_equal_bids_do_not_flip(rules, held_action):
    held = HeldIntent(held_action, IntentSubject(SubjectKind.BODY, (WOLF,)), 1)
    for flee, strike in ((100, 101), (101, 100)):
        assert choose(_pair(flee, strike), held, rules).winner.proposal.action is held_action


def test_the_head_start_needs_a_subject_in_common_and_a_bid_at_the_floor(rules):
    held = HeldIntent(HeldAction.FLEE, IntentSubject(SubjectKind.BODY, (WOLF, 9)), 1)
    shared = Proposal(HeldAction.FLEE, IntentSubject(SubjectKind.BODY, (9,)), 30)
    other = Proposal(HeldAction.FLEE, IntentSubject(SubjectKind.BODY, (8,)), 30)
    low = Proposal(HeldAction.FLEE, IntentSubject(SubjectKind.BODY, (WOLF,)), rules.floor - 1)
    assert [s.head_start for s in choose((shared, other, low), held, rules).scored] == [rules.head_start, 0, 0]
    bare = HeldIntent(HeldAction.EAT_HERE, None, 1)
    assert choose((Proposal(HeldAction.EAT_HERE, None, 30),), bare, rules).winner.head_start == rules.head_start


def test_a_bid_under_the_floor_loses_to_carry_on_and_alone_wins_nothing(rules):
    low = Proposal(HeldAction.FLEE, None, rules.floor - 1)
    assert choose((low, Proposal(None, None, 1)), None, rules).winner.proposal.action is None
    assert choose((low,), None, rules).winner is None


def test_a_tie_goes_by_rank_then_carry_on_last_then_by_id(rules):
    near = Proposal(HeldAction.STRIKE, IntentSubject(SubjectKind.BODY, (2,)), 50)
    far = Proposal(HeldAction.STRIKE, IntentSubject(SubjectKind.BODY, (3,)), 50)
    assert choose((far, near), None, rules).winner.proposal is near
    assert choose((Proposal(None, None, 50), near), None, rules).winner.proposal is near
    assert choose((near, Proposal(HeldAction.FLEE, None, 50)), None, rules).winner.proposal.action is HeldAction.FLEE


def test_only_the_strike_permits_an_attack():
    assert [a for a in HeldAction if a.permits_attack] == [HeldAction.STRIKE]
    assert len({a.rank for a in HeldAction}) == len(HeldAction)


def test_the_shipped_rules_break_no_check(rules):
    assert broken_checks(rules) == ()


# --- callers ----------------------------------------------------------------------------------------------------------------------------------------

def test_only_the_settings_loader_and_the_decision_code_import_the_arithmetic():
    importers = set()
    for path in Path("src").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom):
                names = [node.module or ""] + [f"{node.module}.{a.name}" for a in node.names]
            elif isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            else:
                continue
            if "src.core.decision_bids" in names:
                importers.add(path.as_posix())
    assert importers == {"src/content/decision_settings.py", "src/engine/decision/danger_reading.py",
                         "src/engine/decision/motive.py",
                         "src/engine/decision/decide.py", "src/engine/tactical.py", "src/engine/work_wake.py"}
