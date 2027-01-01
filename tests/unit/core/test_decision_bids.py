"""The scored brain's arithmetic (design v3, sections 4 and 10): each row of the first table of section 10, the chase rows, and the rules of the one comparison.

The rows are the design's verification of the shipped numbers, so they are read from the shipped data. ``band_gap`` is the deciding body's band minus the other's.
"""
import ast
from pathlib import Path

import pytest

from src.content.decision_settings import decision_settings
from src.content.repository import CatalogRepository
from src.core.decision_bids import (
    BodyInputs, Chase, Proposal, StrikeInputs, ThreatInput, ThreatStanding, answer_bids, blows_on_the_way, broken_checks, carry_on_bid, choose, danger,
    expected_blow_share, motive_for_engaging, score_scale_max,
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


def _bids(rules, standing, gap, *, hurt=0.0, bravery=0.5, safety=0.9, stamina=1.0, motive=0.0, loss=0.0, way_out=True, reach=True,
          grudge=0.0, taken_share=0.0):
    level = danger((ThreatInput(WOLF, standing, gap),), hurt, rules)
    body = BodyInputs(bravery=bravery, stamina_share=stamina, safety=safety, flight_loss=loss, way_out=way_out)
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


# --- what a flight costs (the guard and the wolf) ---------------------------------------------------------------------------------------------------

# loss = 2 blows x (0.2 x 0.9) x 120 / hp = 43.2 / hp; flight weight 1.1 / (1 + loss), strike weight 1.04 x 0.3 = 0.312; at 17 the held flight stays by the head start.
@pytest.mark.parametrize("hp,flee_total,strike_total,wins", [
    (49, 215, 106.7, HeldAction.FLEE), (31, 215, 135.8, HeldAction.FLEE), (17, 214.1, 200, HeldAction.FLEE), (12, 168.3, 200, HeldAction.STRIKE),
])
def test_the_less_health_left_the_lower_the_chance_to_get_away_until_the_guard_turns(rules, hp, flee_total, strike_total, wins):
    _, bids = _bids(rules, ENGAGED, -1, hurt=1 - hp / 120, bravery=0.55, safety=0.75, loss=43.2 / hp)
    subject = IntentSubject(SubjectKind.BODY, (WOLF,))
    choice = choose((Proposal(HeldAction.FLEE, subject, bids.flee), Proposal(HeldAction.STRIKE, subject, bids.strike)),
                    HeldIntent(HeldAction.FLEE, subject, 1), rules)
    assert [s.total for s in choice.scored] == [pytest.approx(flee_total, abs=0.51), pytest.approx(strike_total, abs=0.51)]
    assert choice.winner.proposal.action is wins


# flight weight 1.1 / (1 + loss) against a strike weight of 1.04 x 0.15 = 0.156
@pytest.mark.parametrize("loss,flee,strike", [(6, 200, 198.5), (8, 156.7, 200)])
def test_against_a_foe_two_bands_stronger_it_turns_only_when_the_way_costs_many_times_the_health_left(rules, loss, flee, strike):
    _, bids = _bids(rules, ENGAGED, -2, hurt=0.7, bravery=0.55, safety=0.75, loss=loss)
    assert (bids.flee, bids.strike) == (pytest.approx(flee, abs=0.51), pytest.approx(strike, abs=0.51))


# own pace, the foe's pace, tiles short of its reach, tiles inside it, blows. A way is 20 tiles and a blow comes every 11 ticks.
BLOWS = [
    ("faster foe", 1.25, 1.0, 0, 0, 2),             # 25 ticks of way
    ("as fast", 1.25, 1.25, 0, 0, 2),
    ("slower", 1.25, 1.5, 0, 0, 0),                 # out of reach after 1 x 1.25 x 1.5 / 0.25 = 7.5 ticks
    ("hurt, person", 1.75, 1.25, 0, 0, 3),          # 35 ticks
    ("hurt, orc", 1.75, 1.5, 0, 0, 3),
    ("troll behind", 1.25, 1.75, 0, 0, 0),
    ("as fast, gap 1", 1.25, 1.25, 1, 0, 0),
    ("as fast, gap 4", 1.25, 1.25, 4, 0, 0),
    ("faster, gap 1", 1.25, 1.0, 1, 0, 1),          # 25 - 5 = 20 ticks
    ("faster, gap 4", 1.25, 1.0, 4, 0, 0),          # 25 - 20 = 5 ticks
    ("just faster", 1.25, 1.2499, 0, 0, 2),
    ("just slower", 1.25, 1.2501, 0, 0, 2),
    ("just faster, gap 1", 1.25, 1.2499, 1, 0, 0),
    ("just slower, gap 1", 1.25, 1.2501, 1, 0, 0),
    ("slower archer", 1.25, 1.5, 0, 5, 2),          # 6 x 7.5 = 45 ticks inside its reach, the way is 25
    ("slower archer short of reach", 1.25, 1.5, 1, 0, 0),
]


@pytest.mark.parametrize("name,own,foe,gap,inside,blows", BLOWS, ids=[r[0] for r in BLOWS])
def test_blows_count_only_once_the_pursuer_has_caught_up(rules, name, own, foe, gap, inside, blows):
    assert blows_on_the_way(Chase(own, foe, gap, inside), 11, rules) == blows


@pytest.mark.parametrize("gap,share", [(1, 0.03), (0, 0.15), (-1, 0.18), (-2, 0.2), (-3, 0.2)])
def test_one_blow_is_guessed_from_the_band(rules, gap, share):
    assert expected_blow_share(gap, rules) == pytest.approx(share)


# A person of 200 health against a foe as fast, or slower: its pace, health left, the foe's pace, the chance against an equal and against two bands stronger.
CHANCES = [
    ("unhurt", 1.25, 200, 1.25, 0.77, 0.71),        # 2 x 30 / 200, 2 x 40 / 200
    ("just under 70%", 1.75, 139, 1.25, 0.61, 0.53),  # 3 x 30 / 139, 3 x 40 / 139
    ("55%", 1.75, 110, 1.25, 0.55, 0.48),
    ("55%, pace effect off", 1.25, 110, 1.25, 0.65, 0.58),
    ("30%", 1.75, 60, 1.25, 0.40, 0.33),
    ("slower foe", 1.25, 200, 1.75, 1.0, 1.0),
    ("one health", 1.75, 1, 1.25, 0.011, 0.008),    # 90, 120
]


@pytest.mark.parametrize("name,own,hp,foe,equal,stronger", CHANCES, ids=[r[0] for r in CHANCES])
def test_the_chance_to_get_away_is_the_health_left_against_the_blows_on_the_way(rules, name, own, hp, foe, equal, stronger):
    for gap, chance in ((0, equal), (-2, stronger)):
        loss = blows_on_the_way(Chase(own, foe), 11, rules) * expected_blow_share(gap, rules) * 200 / hp
        _, bids = _bids(rules, ENGAGED, gap, loss=loss)
        assert bids.chance_to_get_away == pytest.approx(chance, abs=0.01 if chance >= 0.1 else 0.001)
        assert bids.chance_to_get_away > 0


def test_no_way_out_leaves_no_chance_whatever_the_loss(rules):
    for loss in (0.0, 5.0):
        assert _bids(rules, ENGAGED, 0, loss=loss, way_out=False)[1].chance_to_get_away == 0.0


# Healthy equals (loss 0.3) at caution 0.8: flight weighs 0.615, the strike (0.6 + 0.8 x bravery) x 0.55.
@pytest.mark.parametrize("bravery,stands", [(0.5, False), (0.65, True), (0.8, True)])
def test_between_healthy_equals_an_average_body_leaves_and_a_brave_careless_one_stands(rules, bravery, stands):
    _, bids = _bids(rules, ENGAGED, 0, bravery=bravery, safety=0.0, loss=0.3)
    assert (bids.strike > bids.flee) is stands


def test_a_brave_body_with_a_grudge_still_flees_a_foe_two_bands_stronger_at_half_a_chance(rules):
    # chance 1 / (1 + 13/12) = 0.48, caution 1.0; strike = 200 x 0.21 / 0.48 + 40
    _, bids = _bids(rules, ENGAGED, -2, bravery=1.0, safety=0.5, grudge=3.0, loss=13 / 12)
    assert (bids.flee, bids.strike) == (pytest.approx(200), pytest.approx(127.5, abs=0.51))


def test_a_body_one_blow_from_death_has_the_chance_to_win_of_a_foe_two_bands_stronger(rules):
    body = BodyInputs(bravery=0.5, stamina_share=1.0, safety=0.75, way_out=True)
    level = danger((ThreatInput(WOLF, ENGAGED, 1),), 0.0, rules)

    def bids(gap, dying):
        return answer_bids(level, body, StrikeInputs(WOLF, ENGAGED, gap, one_blow_from_death=dying), rules)

    assert bids(1, True).strike == pytest.approx(bids(-2, False).strike)
    assert bids(1, True).strike < bids(1, False).strike


def test_with_nobody_to_strike_flight_bids_the_whole_danger_at_any_chance(rules):
    level, bids = _bids(rules, ENGAGED, -1, loss=5.0, reach=False)
    assert bids.flee == pytest.approx(level)


# --- the chase rows ---------------------------------------------------------------------------------------------------------------------------------

# atk, def, max hp (data/content/entities/stat_profiles.yaml at the time of the design), bravery, safety
BODIES = {"worker": (10, 0, 100, 0.5, 0.9), "guard": (12, 4, 120, 0.55, 0.75), "wolf": (12, 3, 45, 0.85, 0.6),
          "goblin": (10, 2, 40, 0.75, 0.75), "orc": (18, 5, 150, 0.65, 0.75), "plant-eater": (3, 1, 20, 0.5, 0.9)}


def _band(name):
    atk, deff, max_hp = BODIES[name][:3]
    return sum(atk + deff * 0.5 + max_hp * 0.1 >= cut for cut in (16, 32, 64))


def _chase(rules, victim, attacker):
    """One hit per step on a victim whose pursuer is as fast and on it: f for a flight, S for a strike."""
    atk = BODIES[attacker][0]
    _, deff, max_hp, bravery, safety = BODIES[victim]
    damage = max(1, int(atk ** 2 / (atk + 2 * deff + 1)))
    subject = IntentSubject(SubjectKind.BODY, (WOLF,))
    hp, held, log = max_hp, None, ""
    while hp > damage:
        hp -= damage
        gap = max(0, _band(victim) - (hp < max_hp / 2)) - _band(attacker)
        loss = blows_on_the_way(Chase(1.25, 1.25), 11, rules) * expected_blow_share(gap, rules) * max_hp / hp
        _, bids = _bids(rules, ENGAGED, gap, hurt=1 - hp / max_hp, bravery=bravery, safety=safety, loss=loss)
        choice = choose((Proposal(HeldAction.FLEE, subject, bids.flee), Proposal(HeldAction.STRIKE, subject, bids.strike)), held, rules)
        action = choice.winner.proposal.action
        fled = held is not None or action is HeldAction.FLEE
        held = HeldIntent(action, subject, 1) if fled else None
        log += "S" if action is HeldAction.STRIKE else "f"
    return log


@pytest.mark.parametrize("victim,attacker,row", [
    ("worker", "wolf", "ffffffffS"), ("worker", "orc", "fffff"), ("guard", "orc", "fffffffff"), ("wolf", "guard", "fffffS"),
    # plant-eater: the arithmetic turns it at 2 health; the engine also sees one blow from death there, which this walk leaves out.
    ("goblin", "wolf", "ffff"), ("plant-eater", "wolf", "fS"), ("guard", "goblin", "SSSSSSSSSSSSfffffSSSSSS"),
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
    assert motive_for_engaging(0.5, 1.0, rules) == pytest.approx(80)
    assert motive_for_engaging(0.0, 0.0, rules) == pytest.approx(40)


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
                         "src/engine/decision/decide.py", "src/engine/decision/flight_end.py", "src/engine/decision/flight_loss.py","src/engine/tactical.py", "src/engine/work_wake.py"}
