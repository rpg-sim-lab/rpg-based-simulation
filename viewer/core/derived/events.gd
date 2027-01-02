class_name Events
extends RefCounted
## What happened in one record, worked out from its marks and its tally, never guessed. A fight whose pair ends in
## a death by that fight is, from that death on, the death's event; many blows are one fight (`Fights`). Made
## again only when rows have arrived, and kept as far as the record is read; asking for a tick cuts the list.

const WEIGHT_BIG: String = "big"
const WEIGHT_NORMAL: String = "normal"
const WEIGHT_SMALL: String = "small"
## The most events named as having led to one.
const LED_TO: int = 3
## How many asked ticks are kept.
const CUTS_KEPT: int = 4

var _record: RunRecord = null
## Every event of the record in order; fights with all their blows.
var _all: Array[WorldEvent] = []
var _revision: int = -1
## Vector2i(tick, revision) -> the list asked for, the last few: the HUD and the map ask about different ticks.
var _cuts: Dictionary = {}
## The same keys -> {id -> event} of that list, made when an id is looked for.
var _ids: Dictionary = {}


func _init(record: RunRecord) -> void:
	_record = record


## The events that began at or before `until`, as known then, in order. Not to be changed by the caller.
func at(until: int) -> Array[WorldEvent]:
	var asked: Vector2i = Vector2i(until, _record.revision)
	if _cuts.has(asked):
		return _cuts[asked]
	_take()
	var out: Array[WorldEvent] = []
	for event: WorldEvent in _all:
		if event.tick > until:
			break
		if event.kind != WorldEvent.FIGHT:
			out.append(event)
		elif event.ended < 0 or until < event.ended:
			out.append(event if event.known_to <= until else event.as_of(until))
	if _cuts.size() >= CUTS_KEPT:
		var oldest: Vector2i = _cuts.keys()[0]
		_cuts.erase(oldest)
		_ids.erase(oldest)
	_cuts[asked] = out
	return out


## The event of this id as known at `until`, else null. The id of a fight that ended in a death finds the death.
func find(id: String, until: int) -> WorldEvent:
	var list: Array[WorldEvent] = at(until)
	var asked: Vector2i = Vector2i(until, _record.revision)
	if not _ids.has(asked):
		var made: Dictionary = {}
		for event: WorldEvent in list:
			made.get_or_add(event.id, event)
			if not event.fight_id.is_empty():
				made.get_or_add(event.fight_id, event)
		_ids[asked] = made
	return (_ids[asked] as Dictionary).get(id)


## At most three events of the day before that led to `event`: first those of the same two, then of the one it
## happened to, then of the one who did it, the latest first; given in order of time.
func led_to(event: WorldEvent, until: int, ticks_per_day: int) -> Array[WorldEvent]:
	var two: bool = event.who is int and event.whom is int
	var happened_to: Array[int] = event.bodies
	if two:
		happened_to = [event.whom]
	var ranked: Array[Array] = []
	var known: Array[WorldEvent] = at(until)
	for index: int in known.size():
		var other: WorldEvent = known[index]
		if other.tick > event.tick:
			break
		if other.tick < event.tick - ticks_per_day or other.id == event.id:
			continue
		# Of the same tick only the deaths a people ended with came before.
		if other.tick == event.tick and not (event.kind == WorldEvent.PEOPLE_GONE
				and other.kind == WorldEvent.DEATH and other.whom in event.bodies):
			continue
		var rank: int = -1
		if two and event.who in other.bodies and event.whom in other.bodies:
			rank = 0
		elif happened_to.any(func(body: int) -> bool: return body in other.bodies):
			rank = 1
		elif two and event.who in other.bodies:
			rank = 2
		if rank >= 0:
			ranked.append([rank, -index])
	ranked.sort()
	var taken: Array = ranked.slice(0, LED_TO).map(func(entry: Array) -> int: return -entry[1])
	taken.sort()
	var out: Array[WorldEvent] = []
	for index: int in taken:
		out.append(known[index])
	return out


## The event `by` places after the one of `id`, of those that are about `body` when that one is; with `body`
## null of all. Null at the ends and for an id that is not known.
func beside(id: String, by: int, body: Variant, until: int) -> WorldEvent:
	var from: WorldEvent = find(id, until)
	if from == null:
		return null
	var list: Array[WorldEvent] = at(until)
	if body != null and body in from.bodies:
		list = of_body(body, until)
	var index: int = list.find_custom(func(event: WorldEvent) -> bool: return event.id == from.id) + by
	return list[index] if index >= 0 and index < list.size() else null


func of_body(body: int, until: int) -> Array[WorldEvent]:
	return at(until).filter(func(event: WorldEvent) -> bool: return body in event.bodies)


## How large an event is shown: its kind's default weight, raised from small to normal when one of its bodies is
## of a kind that counts as normal there. `rules` is event kind -> {weight, normal_kinds}; without them normal.
static func weight(record: RunRecord, event: WorldEvent, rules: Dictionary) -> String:
	if not rules.has(event.kind):
		return WEIGHT_NORMAL
	var rule: Dictionary = rules[event.kind]
	var usual: String = rule.get("weight", WEIGHT_NORMAL)
	if usual != WEIGHT_SMALL:
		return usual
	var normal: Array = rule.get("normal_kinds", [])
	for body: int in event.bodies:
		var kind: Variant = record.body_facts(body).get("kind")
		if kind is String and kind in normal:
			return WEIGHT_NORMAL
	return WEIGHT_SMALL


func _take() -> void:
	if _revision == _record.revision:
		return
	_revision = _record.revision
	_cuts = {}
	_ids = {}
	_all = []
	var until: int = _record.last_tick()
	## Vector2i pair -> its fights, in order
	var fights: Dictionary = {}
	## Fight -> its event
	var of_fight: Dictionary = {}
	for fight: Fight in Fights.of(_record, until):
		var event: WorldEvent = WorldEvent.make(WorldEvent.FIGHT, fight.first, fight.pair.duplicate())
		var opening: Array = fight.blows[0]
		event.who = opening[1]
		event.whom = opening[2]
		event.take_blows(fight.blows, until)
		_all.append(event)
		fights.get_or_add(Vector2i(fight.pair[0], fight.pair[1]), []).append(fight)
		of_fight[fight] = event
	for tick: int in _record.mark_ticks():
		if tick > until:
			break
		for mark: Dictionary in _record.marks_at(tick):
			match str(mark.get("kind")):
				"death":
					_all.append(_death(tick, mark, fights, of_fight))
				"arrival":
					_all.append(_arrival(tick, mark))
	for change: Dictionary in _record.tally.level_changes:
		if change["to"] > change["from"]:
			var event: WorldEvent = _of_one(WorldEvent.LEVEL_UP, change["tick"], change["id"])
			event.level = change["to"]
			_all.append(event)
	for gone: Dictionary in _record.tally.peoples_gone:
		var about: Array[int] = []
		about.assign(gone["bodies"])
		var event: WorldEvent = WorldEvent.make(WorldEvent.PEOPLE_GONE, gone["tick"], about)
		event.who = gone["people"]
		event.placed_by = about[0]
		_all.append(event)
	_all.sort_custom(_earlier)


static func _of_one(kind: String, tick: int, body: int) -> WorldEvent:
	var out: WorldEvent = WorldEvent.make(kind, tick, [body])
	out.who = body
	out.placed_by = body
	return out


## A birth, a rising from the dead, or any other way of coming, as the mark's `how.kind` says.
static func _arrival(tick: int, mark: Dictionary) -> WorldEvent:
	var body: int = mark.get("body")
	var how: Variant = mark.get("how")
	var way: String = str(how.get("kind")) if how is Dictionary else ""
	if way == "BIRTH":
		return _of_one(WorldEvent.BIRTH, tick, body)
	if way != "RISEN":
		return _of_one(WorldEvent.ARRIVED, tick, body)
	var original: Variant = how.get("original_body")
	var about: Array[int] = [body]
	if (original is int or original is float) and int(original) != body:
		about.append(int(original))
	var out: WorldEvent = WorldEvent.make(WorldEvent.RISEN, tick, about, [body])
	out.who = body
	out.whom = about[1] if about.size() > 1 else null
	out.placed_by = body
	return out


func _death(tick: int, mark: Dictionary, fights: Dictionary, of_fight: Dictionary) -> WorldEvent:
	var dead: int = mark.get("body")
	var killer: Variant = mark.get("killer")
	var about: Array[int] = [dead]
	if killer is int and killer != dead:
		about.append(killer)
	var out: WorldEvent = WorldEvent.make(WorldEvent.DEATH, tick, about, [dead])
	out.who = killer
	out.who_recorded = mark.has("killer")
	out.whom = dead
	out.placed_by = dead
	var hazard: Variant = mark.get("hazard_kind")
	var named: String = "hazard_kind" if hazard is String and not (hazard as String).is_empty() else "cause"
	out.cause = FactValue.known(mark[named]) if mark.has(named) else FactValue.not_recorded()
	if about.size() < 2:
		return out
	var fight: Fight = null
	for found: Fight in fights.get(Vector2i(mini(dead, killer), maxi(dead, killer)), []):
		if found.first <= tick:
			fight = found
	if fight == null or tick - fight.last > Fights.QUIET_TICKS_THAT_END_A_FIGHT or _gap_between(fight.last, tick):
		return out
	var ended: WorldEvent = of_fight[fight]
	# Both of the pair may die of it: the fight ends with the first death.
	ended.ended = tick if ended.ended < 0 else mini(ended.ended, tick)
	out.fight_id = ended.id
	out.take_blows(fight.blows, tick)
	out.known_to = tick
	return out


func _gap_between(after: int, upto: int) -> bool:
	return _record.gaps().any(func(gap: Vector2i) -> bool: return after < gap.x and gap.x <= upto)


static func _earlier(one: WorldEvent, two: WorldEvent) -> bool:
	if one.tick != two.tick:
		return one.tick < two.tick
	if one.kind != two.kind:
		return WorldEvent.KINDS.find(one.kind) < WorldEvent.KINDS.find(two.kind)
	return one.bodies < two.bodies
