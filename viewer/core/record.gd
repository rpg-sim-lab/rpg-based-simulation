class_name RunRecord
extends RefCounted
## One run as recorded: header, bodies first seen, marks, and the key and change rows of every tick that can be
## trusted. The loss rule is the record document's: after a missing `seq` or tick, changes are dropped until
## the next key, and those ticks are a gap.

## More of a growing file has been taken.
signal grew

const LOSS_COUNTS: PackedStringArray = ["dropped", "errors", "write_failures", "flush_failures"]

## Counts the rows taken, so that what was worked out from the record is known to be old.
var revision: int = 0
## The header's length of a day in ticks; 0 when it has none.
var ticks_per_day: int = 0
var run_id: String = ""
## The seed as a whole number, or null when the header has none.
var run_seed: Variant = null
## faction id -> name; empty in a record written before the header held it
var peoples: Dictionary = {}
var static_world: StaticWorld = null
var bad_lines: int = 0

var _body_facts: Dictionary = {}
var _marks: Dictionary = {}
var _keys: Dictionary = {}
var _changes: Dictionary = {}
var _key_ticks: PackedInt32Array = []
var _footer: Dictionary = {}
var _stamps: Dictionary = {}
var _gaps: Array[Vector2i] = []
var _gaps_revision: int = -1
var _mark_ticks: Array = []
var _seq: int = 0
var _stale: bool = true
var _has_ticks: bool = false
var _first_row_tick: int = 0
var _last_row_tick: int = 0


func _init(header: Dictionary) -> void:
	run_id = str(header.get("run_id"))
	run_seed = header.get("seed")
	var named: Variant = header.get("peoples")
	peoples = named if named is Dictionary else {}
	var world: Variant = header.get("world")
	static_world = StaticWorld.new(world if world is Dictionary else {})
	var seq: Variant = header.get("seq")
	_seq = seq if seq is int else 0
	var day: Variant = header.get("ticks_per_day")
	ticks_per_day = day if day is int and day > 0 else 0


## Takes one usable row, in file order. Unknown row types count only for `seq`.
func add_row(row: Dictionary) -> void:
	revision += 1
	var seq: Variant = row.get("seq")
	if not (seq is int and seq == _seq + 1):
		_stale = true
	_seq = seq if seq is int else _seq + 1
	match row.get("type"):
		"footer":
			_footer = row
		"body":
			_body_facts[row["id"]] = row
		"mark":
			if not _marks.has(row["t"]):
				_mark_ticks.insert(_mark_ticks.bsearch(row["t"]), row["t"])
			_marks.get_or_add(row["t"], []).append(row)
			_touch(row["t"])
		"key":
			_add_tick(row, true)
		"tick":
			_add_tick(row, false)


## Changes whenever a row of this tick arrives, so that a picture of a growing record is not kept too long.
func stamp(tick: int) -> int:
	return _stamps.get(tick, 0)


## The stamps of the ticks `from` to `to` added up: larger after any row of one of them.
func stamps(from: int, to: int) -> int:
	var out: int = 0
	for tick: int in range(from, to + 1):
		out += stamp(tick)
	return out


## The footer is in: the run will record no more.
func is_closed() -> bool:
	return not _footer.is_empty()


func first_tick() -> int:
	return _first_row_tick


## The footer's tick counts too: rows lost before the footer leave a gap at the end.
func last_tick() -> int:
	var end: Variant = _footer.get("t")
	return maxi(_last_row_tick, end) if _has_ticks and end is int else _last_row_tick


func is_recorded(tick: int) -> bool:
	return _keys.has(tick) or _changes.has(tick)


func is_key(tick: int) -> bool:
	return _keys.has(tick)


## The key a picture of this recorded tick is built from.
func key_tick_for(tick: int) -> int:
	return _key_ticks[_key_ticks.bsearch(tick, false) - 1]


## body id -> the fields written on this tick: all of them on a key, else only the changed ones.
func rows_at(tick: int) -> Dictionary:
	return _keys[tick] if _keys.has(tick) else _changes.get(tick, {})


func marks_at(tick: int) -> Array:
	return _marks.get(tick, [])


## What the body's `body` row told: kind, occupation, parents and the rest; empty for a body with none.
func body_facts(id: int) -> Dictionary:
	return _body_facts.get(id, {})


## The ticks that hold a mark, in order.
func mark_ticks() -> Array:
	return _mark_ticks


## The stretches of ticks that cannot be trusted, in order. Not to be changed by the caller.
func gaps() -> Array[Vector2i]:
	if _gaps_revision != revision:
		_gaps = _find_gaps()
		_gaps_revision = revision
	return _gaps


func _find_gaps() -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	if _keys.is_empty():
		return out
	for tick: int in range(first_tick(), last_tick() + 1):
		if is_recorded(tick):
			continue
		if not out.is_empty() and out[-1].y == tick - 1:
			out[-1] = Vector2i(out[-1].x, tick)
		else:
			out.append(Vector2i(tick, tick))
	return out


static func gap_line(gap: Vector2i) -> String:
	return "ticks %d to %d missing" % [gap.x, gap.y]


## What is wrong with the record, in the web page's words.
func problems() -> PackedStringArray:
	var out: PackedStringArray = []
	if bad_lines > 0:
		out.append("%d unreadable line(s)" % bad_lines)
	if _footer.is_empty():
		out.append("the record is not closed: the run is still going or stopped badly")
	else:
		var reason: Variant = _footer.get("reason")
		if reason is String and reason == "size_cap":
			out.append("the record stopped at its size cap at tick %s" % str(_footer.get("t")))
		for count: String in LOSS_COUNTS:
			var lost: Variant = _footer.get(count)
			if lost is int and lost != 0:
				out.append("the footer counts %s = %d" % [count, lost])
	for gap: Vector2i in gaps():
		out.append(gap_line(gap))
	return out


func _add_tick(row: Dictionary, is_key_row: bool) -> void:
	var tick: int = row["t"]
	if _has_ticks and tick != _last_row_tick + 1:
		_stale = true
	if not _has_ticks:
		_first_row_tick = tick
		_has_ticks = true
	_last_row_tick = tick
	if is_key_row:
		_stale = false
	if _stale:
		return
	_forget(tick)
	var bodies: Dictionary = {}
	var written: Dictionary = row["bodies"]
	for id: String in written:
		if written[id] is Dictionary:
			bodies[id.to_int()] = written[id]
	if is_key_row:
		_keys[tick] = bodies
		_key_ticks.insert(_key_ticks.bsearch(tick), tick)
	else:
		_changes[tick] = bodies
	_touch(tick)


func _touch(tick: int) -> void:
	_stamps[tick] = stamp(tick) + 1


## A tick written twice keeps only the later row.
func _forget(tick: int) -> void:
	_changes.erase(tick)
	if _keys.erase(tick):
		_key_ticks.remove_at(_key_ticks.bsearch(tick))
