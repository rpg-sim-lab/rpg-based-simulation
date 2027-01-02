class_name PeoplesValues
extends RefCounted
## How the world and its peoples do at a tick, from the tally and the events only; the record is not read for it.
## Nothing after the asked tick is told. The people of a body in an event is the one it had on the event's tick.
## A day ends at the asked tick. What is asked twice of the same tick and revision is the same again.

## Asked of a people, and of the world.
const OF_PEOPLE: Array[String] = [
	"born", "joined", "died", "lately", "death_causes", "members", "alive_line", "long_gone",
]
const OF_WORLD: Array[String] = ["peoples", "death_causes", "killers", "alive_line"]


## What happened to one people within the day.
class Day:
	extends RefCounted
	var born: int = 0
	var joined: int = 0
	## The deaths as things, the newest first.
	var lately: Array[Thing] = []
	## cause or null -> deaths
	var causes: Dictionary = {}


var _record: RunRecord = null
var _events: Events = null
## Vector2i(tick, revision) of what is kept.
var _kept_of: Vector2i = Vector2i(-1, -1)
## [name, people] -> FactValue
var _kept: Dictionary = {}
## people -> Day; made when first asked for.
var _days: Dictionary = {}
var _days_made: bool = false


func _init(record: RunRecord, events: Events) -> void:
	_record = record
	_events = events


func of_world(name: String, tick: int, ticks_per_day: int) -> FactValue:
	return _value(name, "", tick, ticks_per_day)


func of_people(people: String, name: String, tick: int, ticks_per_day: int) -> FactValue:
	return _value(name, people, tick, ticks_per_day)


func members(people: String, picture: WorldPicture) -> FactValue:
	_keep_for(picture.tick)
	var asked: Array = ["members", people]
	if not _kept.has(asked):
		_kept[asked] = _members(people, picture)
	return _kept[asked]


## The living members of a people at the picture's tick, the highest level first, then the most full health.
func _members(people: String, picture: WorldPicture) -> FactValue:
	if picture.is_gap or not _record.tally.names_peoples(picture.tick):
		return FactValue.not_recorded()
	var found: Array[Array] = []
	for id: int in picture.bodies():
		var fields: Dictionary = picture.fields(id)
		if str(fields.get("faction_id")) != people or PictureBuilder.is_dead(fields):
			continue
		var level: float = _number(fields, id, "level")
		var hp: float = _number(fields, id, "hp")
		var most: float = _number(fields, id, "max_hp")
		# Without a number a body stands behind those with one.
		var health: float = hp / most if hp >= 0.0 and most > 0.0 else -1.0
		found.append([-level, -health, id])
	found.sort()
	var out: Array[Thing] = []
	for entry: Array in found:
		out.append(Thing.new(Thing.CREATURE, entry[2]))
	return FactValue.known(out)


## -1 where neither the tick's row nor the body's own row holds the number.
func _number(fields: Dictionary, id: int, name: String) -> float:
	var held: Variant = fields[name] if fields.has(name) else _record.body_facts(id).get(name)
	return float(held) if held is int or held is float else -1.0


func _keep_for(tick: int) -> void:
	var of: Vector2i = Vector2i(tick, _record.revision)
	if of == _kept_of:
		return
	_kept_of = of
	_kept = {}
	_days = {}
	_days_made = false


func _value(name: String, people: String, tick: int, ticks_per_day: int) -> FactValue:
	_keep_for(tick)
	var asked: Array = [name, people]
	if not _kept.has(asked):
		if name == "alive_line":
			_kept[asked] = _line(people, tick)
		elif name == "long_gone":
			_kept[asked] = FactValue.known(_long_gone(people, tick, ticks_per_day))
		elif people.is_empty():
			_kept[asked] = _of_the_world(name, tick, ticks_per_day)
		else:
			_kept[asked] = _of_the_day(people, name, tick, ticks_per_day)
	return _kept[asked]


func _of_the_world(name: String, tick: int, ticks_per_day: int) -> FactValue:
	match name:
		"peoples":
			return _peoples(tick, ticks_per_day)
		"death_causes":
			var causes: Dictionary = {}
			for event: WorldEvent in _deaths(tick):
				_count_cause(causes, event)
			return _found(_cause_list(causes), causes.is_empty(), _record.first_tick(), tick)
		"killers":
			return _killers(tick)
	return FactValue.not_recorded()


## Every people that had a member, in the order of the change that is shown beside it (`Tally.alive_change`), the
## largest loss first, then the larger, then by id; those without a member for longer than a day last. A change that
## is not recorded counts as none.
func _peoples(tick: int, ticks_per_day: int) -> FactValue:
	if not _record.tally.names_peoples(tick):
		return FactValue.not_recorded()
	var ranked: Array[Array] = []
	for people: String in _record.tally.peoples_until(tick):
		var alive: int = _record.tally.course(people).at(tick)
		var change: FactValue = _record.tally.alive_change(_record, tick, ticks_per_day, people)
		var moved: int = change.data if change.is_known() else 0
		ranked.append([_long_gone(people, tick, ticks_per_day), moved, -alive, people])
	ranked.sort()
	var out: Array[Thing] = []
	for entry: Array in ranked:
		out.append(Thing.new(Thing.PEOPLE, entry[3]))
	var told: FactValue = FactValue.known(out)
	if tick - ticks_per_day < _record.first_tick():
		told.since = _record.first_tick()
	return told


## Without a living member for longer than a day.
func _long_gone(people: String, tick: int, ticks_per_day: int) -> bool:
	var series: Tally.Series = _record.tally.course(people)
	var last: int = series.ticks.bsearch(tick, false) - 1
	return last >= 0 and series.values[last] == 0 and tick - series.ticks[last] > ticks_per_day


func _of_the_day(people: String, name: String, tick: int, ticks_per_day: int) -> FactValue:
	if not _record.is_recorded(tick) or not _record.tally.names_peoples(tick):
		return FactValue.not_recorded()
	_make_days(tick, ticks_per_day)
	var day: Day = _days[people] if _days.has(people) else Day.new()
	var after: int = maxi(tick - ticks_per_day, _record.first_tick())
	var out: FactValue = null
	match name:
		"born":
			out = _found(day.born, day.born == 0, after, tick)
		"joined":
			out = _found(day.joined, day.joined == 0, after, tick)
		"died":
			out = _found(day.lately.size(), day.lately.is_empty(), after, tick)
		"lately":
			out = _found(day.lately, day.lately.is_empty(), after, tick)
		"death_causes":
			out = _found(_cause_list(day.causes), day.causes.is_empty(), after, tick)
		_:
			return FactValue.not_recorded()
	if out.is_known() and tick - ticks_per_day < _record.first_tick():
		out.since = after
	return out


## What was recorded is known. "None" is not, when a gap after `after` may have held one.
func _found(value: Variant, none: bool, after: int, tick: int) -> FactValue:
	if none and _record.gaps().any(func(gap: Vector2i) -> bool: return gap.y > after and gap.x <= tick):
		return FactValue.not_recorded()
	return FactValue.known(value)


## Bodies that are there at the first tick are not born, so what is marked on it does not count.
func _make_days(tick: int, ticks_per_day: int) -> void:
	if _days_made:
		return
	_days_made = true
	var after: int = maxi(tick - ticks_per_day, _record.first_tick())
	var list: Array[WorldEvent] = _events.at(tick)
	for index: int in range(list.size() - 1, -1, -1):
		var event: WorldEvent = list[index]
		# A fight that is still going keeps the place of its first blow.
		if event.tick <= after:
			break
		if not event.kind in [WorldEvent.BIRTH, WorldEvent.RISEN, WorldEvent.ARRIVED, WorldEvent.DEATH]:
			continue
		var body: int = event.whom if event.kind == WorldEvent.DEATH else event.who
		var people: String = _record.tally.people_of(body, event.tick)
		if people.is_empty():
			continue
		if not _days.has(people):
			_days[people] = Day.new()
		var day: Day = _days[people]
		match event.kind:
			WorldEvent.BIRTH:
				day.born += 1
			WorldEvent.DEATH:
				day.lately.append(Thing.new(Thing.EVENT, event.id))
				_count_cause(day.causes, event)
			_:
				day.joined += 1


func _deaths(tick: int) -> Array[WorldEvent]:
	return _events.at(tick).filter(func(event: WorldEvent) -> bool: return event.kind == WorldEvent.DEATH)


static func _count_cause(into: Dictionary, death: WorldEvent) -> void:
	var cause: Variant = death.cause.data
	into[cause] = into.get(cause, 0) + 1


## [{cause, count}], the most first, then by the cause's name; `cause` is null where the record names none.
static func _cause_list(causes: Dictionary) -> Array[Dictionary]:
	var ranked: Array[Array] = []
	for cause: Variant in causes:
		ranked.append([-causes[cause], "" if cause == null else str(cause), cause])
	ranked.sort_custom(func(one: Array, two: Array) -> bool: return one.slice(0, 2) < two.slice(0, 2))
	var out: Array[Dictionary] = []
	for entry: Array in ranked:
		out.append({"cause": entry[2], "count": -entry[0]})
	return out


## [{killer, victim, count}], the most first. A side is a people as a `Thing`, or, for a body without a people,
## its kind as text (null when that is not recorded either). A death without a killer is not here.
func _killers(tick: int) -> FactValue:
	## [killer is kind, killer, victim is kind, victim] -> count
	var counts: Dictionary = {}
	for event: WorldEvent in _deaths(tick):
		if not event.who is int:
			continue
		var pair: Array = _side(event.who, event.tick) + _side(event.whom, event.tick)
		counts[pair] = counts.get(pair, 0) + 1
	var ranked: Array[Array] = []
	for pair: Array in counts:
		ranked.append([-counts[pair]] + pair)
	ranked.sort()
	var out: Array[Dictionary] = []
	for entry: Array in ranked:
		out.append({"killer": _told(entry[1], entry[2]), "victim": _told(entry[3], entry[4]), "count": -entry[0]})
	return _found(out, out.is_empty(), _record.first_tick(), tick)


## [whether it is a kind, the people's id or the kind]
func _side(body: int, tick: int) -> Array:
	var people: String = _record.tally.people_of(body, tick)
	if not people.is_empty():
		return [false, people]
	return [true, str(_record.body_facts(body).get("kind", ""))]


static func _told(is_kind: bool, name: String) -> Variant:
	if not is_kind:
		return Thing.new(Thing.PEOPLE, name)
	return null if name.is_empty() else name


func _line(people: String, tick: int) -> FactValue:
	if _record.tally.course().ticks.is_empty() or tick < _record.first_tick():
		return FactValue.not_recorded()
	if not people.is_empty() and not _record.tally.names_peoples(tick):
		return FactValue.not_recorded()
	var out: NumberLine = NumberLine.new()
	out.from = _record.first_tick()
	out.to = tick
	for gap: Vector2i in _record.gaps():
		if gap.x <= tick:
			out.gaps.append(Vector2i(gap.x, mini(gap.y, tick)))
	var series: Tally.Series = _record.tally.course(people)
	var count: int = series.ticks.bsearch(tick, false)
	if count == 0 or series.ticks[0] > out.from:
		out.ticks.append(out.from)
		out.values.append(0)
	out.ticks.append_array(series.ticks.slice(0, count))
	out.values.append_array(series.values.slice(0, count))
	return FactValue.known(out)
