class_name Fights
extends RefCounted
## Fights worked out from the fight marks (the rule of frontend/src/lib/reviewRecord/timeline.ts, with a longer
## quiet stretch).

## So that a fight is told as one: in a nightly record the blows of one pair come up to 13 ticks apart, then there
## is a clear break. Not the web page's value.
const QUIET_TICKS_THAT_END_A_FIGHT: int = 15


## The fights as known at `until`, in the order they began. `quiet` is the most ticks between two blows of one
## fight; only the timeline shared with the web page asks for another.
static func of(record: RunRecord, until: int, quiet: int = QUIET_TICKS_THAT_END_A_FIGHT) -> Array[Fight]:
	var out: Array[Fight] = []
	var open: Dictionary = {}
	var holes: Array[Vector2i] = record.gaps()
	for tick: int in record.mark_ticks():
		if tick > until:
			break
		for mark: Dictionary in record.marks_at(tick):
			if str(mark.get("kind")) != "fight":
				continue
			var attacker: int = mark.get("attacker")
			var victim: int = mark.get("victim")
			var key: Vector2i = Vector2i(mini(attacker, victim), maxi(attacker, victim))
			var fight: Fight = open.get(key)
			if fight == null or tick - fight.last > quiet or _gap_in(holes, fight.last, tick):
				fight = Fight.new()
				fight.pair = [key.x, key.y]
				fight.first = tick
				open[key] = fight
				out.append(fight)
			fight.last = tick
			fight.hits += 1
			fight.damage[attacker] = fight.dealt_by(attacker) + mark.get("damage", 0)
			fight.blows.append([tick, attacker, victim, mark.get("damage", 0)])
	for fight: Fight in out:
		fight.cut_by_gap = _gap_in(holes, fight.last, mini(until, fight.last + quiet))
	return out


## A gap begins after `after` and at or before `upto`.
static func _gap_in(holes: Array[Vector2i], after: int, upto: int) -> bool:
	for gap: Vector2i in holes:
		if after < gap.x and gap.x <= upto:
			return true
	return false
