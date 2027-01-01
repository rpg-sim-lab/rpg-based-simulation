"""Two bodies side by side between walls, fought out on the real kernel with default flags.

The tool holds no damage, readiness or graze rule: it stages the two bodies, ticks the kernel and reads the state after every tick.

The staging, which is all that differs from a fight in a world: walls on every other side of the two tiles, so neither body has a way out;
both bodies are of the person kind with two hostile factions, so each has a reason to strike whatever its sheet came from (a wild kind
would have none against its own); bravery 1.0; full health, readiness and stamina; daylight at the start; no hazard, no food, no one else.
Everything else the game does stays on (``STAYS_ON``), and a fight in which a body moves, stops striking or levels up says so in its row.
"""
from __future__ import annotations

import json
import time
from collections.abc import Iterable, Iterator
from dataclasses import replace
from itertools import combinations

from src.core.calendar import NIGHT_END_TICK
from src.core.state import (
    AuthoritativeState,
    EntityState,
    PersonalityComponent,
    RegionState,
)
from tests.helpers.scenario import run_scenario
from tools.rpg_measure.power_score.bodies import bodies, sheet

SEEDS = (1_000, 21_000, 41_000, 61_000, 81_000)
TICK_LIMIT = 2_000
FLAGS = {"no_frame_pacing": True, "no_replay": True}
LEFT, RIGHT = 1, 2
FACTIONS = {LEFT: "town_council", RIGHT: "goblin_warband"}
TILES = {LEFT: (10.0, 10.0), RIGHT: (11.0, 10.0)}
WALLS = {tile: "WALL" for tile in ((9, 10), (10, 9), (10, 11), (12, 10), (11, 9), (11, 11))}
#: A body that dealt nothing for this many ticks at the end of a fight is marked: twenty blows of an ordinary body.
SILENT_TICKS = 200
#: A pair needs no more fights after this many, when one body won them all with more than this share of its health left.
EARLY_FIGHTS = 4
EARLY_HEALTH = 0.5
STAYS_ON = (
    "wounds from hard blows (they lower attack, defence and largest health)",
    "stamina and running out of breath (no graze while out of breath)",
    "hunger and sleep debt, which rise over the fight and weaken blows past their lines",
    "the calendar: the fight starts at dawn and night falls after 1200 ticks",
    "natural healing and every other passive step of a tick",
    "the body's own decisions (it may hold back a blow; walls leave it nowhere to go)",
    "experience and level-ups",
)


def _staged_body(body: EntityState, eid: int) -> EntityState:
    combat = replace(body.combat, hp=body.combat.max_hp, readiness=100.0)
    identity = replace(body.identity, personality=PersonalityComponent(bravery=1.0),
                       properties={**body.identity.properties, "faction_id": FACTIONS[eid]})
    return replace(body, id=eid, kind="human", combat=combat, identity=identity,
                   stamina=replace(body.stamina, current=body.stamina.max_stamina),
                   navigation=replace(body.navigation, position=TILES[eid]))


def stage(left: EntityState, right: EntityState, seed: int) -> AuthoritativeState:
    """The state a fight starts from."""
    entities = {LEFT: _staged_body(left, LEFT), RIGHT: _staged_body(right, RIGHT)}
    return AuthoritativeState(tick=1, seed=seed, world_time=NIGHT_END_TICK, entities=entities, terrain=WALLS,
                              regions={"field": RegionState(id="field", name="Field", bounds=(0, 0, 60, 60), hazard_level=0.0)})


class _Watch:
    """What the fight did, read from the state after each tick."""

    def __init__(self, state: AuthoritativeState) -> None:
        self.start = {eid: state.entities[eid] for eid in (LEFT, RIGHT)}
        self.health = {eid: body.combat.hp for eid, body in self.start.items()}
        self.share = dict.fromkeys(self.start, 1.0)
        self.dealt = dict.fromkeys(self.start, 0)
        self.last_blow = dict.fromkeys(self.start, 0)
        self.alive = dict.fromkeys(self.start, True)
        self.moved: set[int] = set()
        self.levelled: set[int] = set()
        self.ticks = 0

    def __call__(self, state: AuthoritativeState) -> None:
        self.ticks += 1
        for eid, other in ((LEFT, RIGHT), (RIGHT, LEFT)):
            body = state.entities.get(eid)
            alive = body is not None and body.combat.alive
            health = body.combat.hp if body is not None and alive else 0
            lost = self.health[eid] - health
            if lost > 0:
                self.dealt[other] += lost
                self.last_blow[other] = self.ticks
            self.health[eid], self.alive[eid] = health, alive
            if body is None:
                self.share[eid] = 0.0
                continue
            self.share[eid] = health / max(1, body.combat.max_hp)
            if body.navigation.position != self.start[eid].navigation.position:
                self.moved.add(eid)
            if body.identity.evolution_level != self.start[eid].identity.evolution_level:
                self.levelled.add(eid)

    def over(self, _state: AuthoritativeState) -> bool:
        return not all(self.alive.values())

    def winner(self) -> int | str:
        standing = [eid for eid, alive in self.alive.items() if alive]
        if len(standing) == 1:
            return standing[0]
        return "limit" if standing else "both"

    def marks(self, names: dict[int, str]) -> list[str]:
        silent = {eid for eid, alive in self.alive.items() if alive and self.ticks - self.last_blow[eid] > SILENT_TICKS}
        found = (("moved", self.moved), ("stopped", silent), ("levelled", self.levelled))
        return [f"{what}:{names[eid]}" for what, eids in found for eid in sorted(eids)]


def fight(first: tuple[str, EntityState], second: tuple[str, EntityState], side: int, seed: int, limit: int = TICK_LIMIT) -> dict:
    """One row of the table. ``side`` 0 puts the first body left (the lower id), 1 puts it right."""
    (a_name, a_body), (b_name, b_body) = first, second
    a, b = (LEFT, RIGHT) if side == 0 else (RIGHT, LEFT)
    placed = {a: a_body, b: b_body}
    names = {a: a_name, b: b_name}
    state = stage(placed[LEFT], placed[RIGHT], seed)
    watch = _Watch(state)
    run_scenario(state, ticks=limit, seed=seed, flags=FLAGS, trace=watch, until=watch.over, observe=lambda final: None)
    winner = watch.winner()
    return {"a": a_name, "b": b_name, "a_side": "left" if side == 0 else "right", "seed": seed,
            "winner": names[winner] if isinstance(winner, int) else winner, "ticks": watch.ticks,
            "a_health": round(watch.share[a], 4), "b_health": round(watch.share[b], 4),
            "a_damage": watch.dealt[a], "b_damage": watch.dealt[b], "marks": watch.marks(names)}


def decided_early(rows: list[dict]) -> bool:
    """True when the first fights of a pair leave no doubt."""
    if len(rows) < EARLY_FIGHTS:
        return False
    first = rows[:EARLY_FIGHTS]
    winner = first[0]["winner"]
    if winner not in (first[0]["a"], first[0]["b"]):
        return False
    side = "a_health" if winner == first[0]["a"] else "b_health"
    return all(row["winner"] == winner and row[side] > EARLY_HEALTH for row in first)


def pair_fights(table: dict[str, EntityState], a: str, b: str, seeds: Iterable[int] = SEEDS) -> Iterator[dict]:
    """The fights of one pair: each seed from both sides, stopped early when the first fights leave no doubt."""
    rows: list[dict] = []
    for seed in seeds:
        for side in (0, 1):
            rows.append(fight((a, table[a]), (b, table[b]), side, seed))
            yield rows[-1]
            if decided_early(rows):
                return


def print_part(part: int, parts: int = 2) -> None:
    """Every ``parts``-th pair from the ``part``-th on: a ``FIGHT`` line for each fight, then a ``SHEET`` line for each body."""
    table = bodies()
    for a, b in list(combinations(table, 2))[part - 1::parts]:
        for row in pair_fights(table, a, b):
            print(f"FIGHT {json.dumps(row)}", flush=True)
    for name, body in table.items():
        print(f"SHEET {json.dumps(sheet(name, body))}")


#: Ten pairs far apart, for the trial: near equal, far apart, raised stats, long and short fights.
TRIAL_PAIRS = (("human-1", "troll-10"), ("troll-10", "troll-5+health"), ("human-1", "goblin-1"), ("wolf-1", "goblin-1"),
               ("orc-10", "troll-5"), ("human-10", "orc-5"), ("goblin-1", "goblin-1+quickness"), ("orc-5", "orc-5+graze"),
               ("wolf-10", "goblin-10"), ("human-5", "wolf-5"))


def print_trial() -> None:
    """Twenty fights, one from each side of ten pairs, with the seconds a fight takes and the time all of them would take."""
    table = bodies()
    started = time.perf_counter()
    count = 0
    for a, b in TRIAL_PAIRS:
        for side in (0, 1):
            print(f"FIGHT {json.dumps(fight((a, table[a]), (b, table[b]), side, SEEDS[0]))}", flush=True)
            count += 1
    each = (time.perf_counter() - started) / count
    pairs = len(table) * (len(table) - 1) // 2
    for seeds in (5, 3, 2):
        total = pairs * 2 * seeds
        print(f"ESTIMATE seconds_per_fight={each:.3f} seeds={seeds} fights={total} minutes={each * total / 60:.1f}")
