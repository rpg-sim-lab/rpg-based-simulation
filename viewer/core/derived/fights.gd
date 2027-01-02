class_name Fights
extends RefCounted
## Fights worked out from the fight marks (the rule of frontend/src/lib/reviewRecord/timeline.ts).

const QUIET_TICKS_THAT_END_A_FIGHT: int = 3


## The fights as known at `until`, in the order they began.
static func of(record: RunRecord, until: int) -> Array[Fight]:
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
			if fight == null or tick - fight.last > QUIET_TICKS_THAT_END_A_FIGHT or _gap_in(holes, fight.last, tick):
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
		fight.cut_by_gap = _gap_in(holes, fight.last, mini(until, fight.last + QUIET_TICKS_THAT_END_A_FIGHT))
	return out


## A gap begins after `after` and at or before `upto`.
static func _gap_in(holes: Array[Vector2i], after: int, upto: int) -> bool:
	for gap: Vector2i in holes:
		if after < gap.x and gap.x <= upto:
			return true
	return false
