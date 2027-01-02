class_name Tally
extends RefCounted
## What events and numbers over time need, noted while each row is taken, so that the record is never read whole
## again: who is alive, the number alive in all and per people by tick, the people of each body by tick, level
## changes, and the peoples whose last living member died. Only changes are kept. Who is there and who counts are the
## rules of `PictureBuilder`.
## Across a gap nothing is a change.

## The record's names of what is read here.
const ALIVE: String = "alive"
const PEOPLE: String = "faction_id"
const LEVEL: String = "level"
const GONE: String = "gone"

## One body: dead, carries the field of a people, the people, level (-1 when not recorded).
const _DEAD: int = 0
const _NAMED: int = 1
const _OF: int = 2
const _LEVEL: int = 3


## A number by tick, kept where it changes.
class Series:
	extends RefCounted
	var ticks: PackedInt32Array = []
	var values: PackedInt32Array = []

	func put(tick: int, value: int) -> void:
		if not ticks.is_empty() and ticks[-1] == tick:
			values[-1] = value
		elif ticks.is_empty() or values[-1] != value:
			ticks.append(tick)
			values.append(value)

	## 0 before the first entry.
	func at(tick: int) -> int:
		var index: int = ticks.bsearch(tick, false) - 1
		return 0 if index < 0 else values[index]

	func cut(from: int) -> void:
		var keep: int = ticks.bsearch(from)
		ticks.resize(keep)
		values.resize(keep)


## The people of one body by tick, kept where it changes; empty for none.
class Membership:
	extends RefCounted
	var ticks: PackedInt32Array = []
	var peoples: PackedStringArray = []

	func put(tick: int, people: String) -> void:
		if not ticks.is_empty() and ticks[-1] == tick:
			peoples[-1] = people
		elif ticks.is_empty() or peoples[-1] != people:
			ticks.append(tick)
			peoples.append(people)

	func at(tick: int) -> String:
		var index: int = ticks.bsearch(tick, false) - 1
		return "" if index < 0 else peoples[index]

	func cut(from: int) -> void:
		var keep: int = ticks.bsearch(from)
		ticks.resize(keep)
		peoples.resize(keep)


## {tick, id, from, to}, in order of the ticks.
var level_changes: Array[Dictionary] = []
## {tick, people, bodies: those of it that died then}, in order of the ticks.
var peoples_gone: Array[Dictionary] = []

var _last: int = 0
var _has_tick: bool = false
## body id -> its entry, as at `_last`.
var _bodies: Dictionary = {}
var _dead: Array[int] = []
var _alive: int = 0
## people -> living members, as at `_last`.
var _members: Dictionary = {}
## Bodies that carry the field of a people.
var _named: int = 0
var _world: Series = Series.new()
var _any_named: Series = Series.new()
## people -> Series
var _peoples: Dictionary = {}
## body id -> Membership
var _of: Dictionary = {}


## Takes the stored key or change row of a tick. `row["bodies"]` is as written: id as text -> fields.
func add(record: RunRecord, row: Dictionary, is_key: bool) -> void:
	var tick: int = row["t"]
	if _has_tick and tick <= _last:
		_rewind(record, tick)
	var goes_on: bool = _has_tick and tick == _last + 1
	var before: Dictionary = _bodies if goes_on else {}
	if is_key or not goes_on:
		_clear_state()
	else:
		# A body is not followed after its death tick.
		for id: int in _dead:
			_take_out(id)
		_dead = []
	var died: Array[int] = []
	var written: Dictionary = row["bodies"]
	for text: String in written:
		if not written[text] is Dictionary:
			continue
		var id: int = text.to_int()
		# Most changes are of fields not read here, and a row is taken for each tick.
		if not is_key and _bodies.has(id) and not _reads(written[text]):
			continue
		var was: Variant = before.get(id) if is_key else _bodies.get(id)
		var now: Array = [false, false, "", -1] if is_key or was == null else (was as Array).duplicate()
		_read(written[text], now)
		if goes_on and was != null:
			if was[_LEVEL] >= 0 and now[_LEVEL] >= 0 and was[_LEVEL] != now[_LEVEL]:
				level_changes.append({"tick": tick, "id": id, "from": was[_LEVEL], "to": now[_LEVEL]})
			if now[_DEAD] and not was[_DEAD]:
				died.append(id)
		_put_in(id, now)
		if not _of.has(id):
			_of[id] = Membership.new()
		(_of[id] as Membership).put(tick, now[_OF])
	_note_gone(tick, died)
	for mark: Dictionary in record.marks_at(tick):
		if str(mark.get("kind")) == GONE:
			_take_out(mark.get("body"))
	_has_tick = true
	_last = tick
	_close(tick)


## A `gone` mark that arrives after its tick's row; one that arrives before is taken with the row.
func gone(tick: int, id: int) -> void:
	if _has_tick and tick == _last:
		_take_out(id)
		_close(tick)


## Alive at a tick, of one people or of all when `people` is empty; as `Changes.alive` counts a picture.
func alive(record: RunRecord, tick: int, people: String = "") -> FactValue:
	if not record.is_recorded(tick):
		return FactValue.not_recorded()
	if people.is_empty():
		return FactValue.known(_world.at(tick))
	if _any_named.at(tick) == 0:
		return FactValue.not_recorded()
	var series: Series = _peoples.get(people)
	return FactValue.known(0 if series == null else series.at(tick))


## The number alive at `tick` less the one a day of `day` ticks before. A record shorter than a day counts from its
## first tick, and `since` says so.
func alive_change(record: RunRecord, tick: int, day: int, people: String = "") -> FactValue:
	if tick < record.first_tick():
		return FactValue.not_recorded()
	var after: int = maxi(tick - day, record.first_tick())
	var out: FactValue = Changes.difference(alive(record, tick, people), alive(record, after, people))
	if out.is_known() and tick - day < record.first_tick():
		out.since = after
	return out


## The people of a body at a tick, also of one that is dead or gone by then; empty for none.
func people_of(id: int, tick: int) -> String:
	var held: Membership = _of.get(id)
	return "" if held == null else held.at(tick)


## Whether any body up to `tick` carried the field of a people.
func names_peoples(tick: int) -> bool:
	var first: int = _any_named.values.find(1)
	return first >= 0 and _any_named.ticks[first] <= tick


## The peoples that had a living member at some tick up to `tick`.
func peoples_until(tick: int) -> Array[String]:
	var out: Array[String] = []
	for people: String in _peoples:
		var series: Series = _peoples[people]
		for index: int in series.ticks.size():
			if series.ticks[index] > tick:
				break
			if series.values[index] > 0:
				out.append(people)
				break
	return out


## The course of the number alive, of one people or of all when `people` is empty; not to be changed.
func course(people: String = "") -> Series:
	if people.is_empty():
		return _world
	return _peoples[people] if _peoples.has(people) else Series.new()


static func _reads(fields: Dictionary) -> bool:
	return fields.has(LEVEL) or fields.has(ALIVE) or fields.has(PEOPLE)


static func _read(fields: Dictionary, into: Array) -> void:
	if fields.has(ALIVE):
		into[_DEAD] = PictureBuilder.is_dead(fields)
	if fields.has(PEOPLE):
		into[_NAMED] = true
		into[_OF] = str(fields[PEOPLE]) if fields[PEOPLE] is String else ""
	var level: Variant = fields.get(LEVEL)
	if level is int or level is float:
		into[_LEVEL] = int(level)


func _put_in(id: int, entry: Array) -> void:
	_take_out(id)
	_bodies[id] = entry
	_count(entry, 1)
	if entry[_DEAD]:
		_dead.append(id)


func _take_out(id: int) -> void:
	var entry: Variant = _bodies.get(id)
	if entry != null:
		_count(entry, -1)
		_bodies.erase(id)


func _count(entry: Array, by: int) -> void:
	if entry[_NAMED]:
		_named += by
	if entry[_DEAD]:
		return
	_alive += by
	if not (entry[_OF] as String).is_empty():
		_members[entry[_OF]] = _members.get(entry[_OF], 0) + by


func _note_gone(tick: int, died: Array[int]) -> void:
	var of: Dictionary = {}
	for id: int in died:
		var people: String = _bodies[id][_OF]
		if not people.is_empty() and _members.get(people, 0) == 0:
			of.get_or_add(people, []).append(id)
	for people: String in of:
		var bodies: Array = of[people]
		bodies.sort()
		peoples_gone.append({"tick": tick, "people": people, "bodies": bodies})


func _close(tick: int) -> void:
	_world.put(tick, _alive)
	_any_named.put(tick, 1 if _named > 0 else 0)
	for people: String in _members:
		if not _peoples.has(people):
			_peoples[people] = Series.new()
		(_peoples[people] as Series).put(tick, _members[people])


func _clear_state() -> void:
	_bodies = {}
	_dead = []
	_alive = 0
	_named = 0
	# The peoples stay, at none, so that their series come down.
	for people: String in _members:
		_members[people] = 0


## A tick written again, or an earlier one: what was noted from it on is dropped and the state of the tick
## before is taken from its picture.
func _rewind(record: RunRecord, tick: int) -> void:
	for series: Series in [_world, _any_named] + _peoples.values():
		series.cut(tick)
	for held: Membership in _of.values():
		held.cut(tick)
	var earlier: Callable = func(entry: Dictionary) -> bool: return entry["tick"] < tick
	level_changes.assign(level_changes.filter(earlier))
	peoples_gone.assign(peoples_gone.filter(earlier))
	_clear_state()
	_has_tick = record.is_recorded(tick - 1)
	if not _has_tick:
		return
	_last = tick - 1
	var picture: WorldPicture = PictureBuilder.new(record).picture(tick - 1)
	for id: int in picture.ids():
		var entry: Array = [false, false, "", -1]
		_read(picture.fields(id), entry)
		_put_in(id, entry)
