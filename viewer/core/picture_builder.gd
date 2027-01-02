class_name PictureBuilder
extends RefCounted
## Builds the picture of a tick: forward from the last picture when that is not before the tick's key, else from
## the key.

## How many ticks the last picture that was built took; for tests.
var steps: int = 0

var _record: RunRecord = null
var _last: WorldPicture = null
## The key the last picture was built from, the record's stamps from there to its tick, and the record's
## revision when they were added up.
var _last_key: int = 0
var _last_stamps: int = 0
var _last_revision: int = 0


func _init(record: RunRecord) -> void:
	_record = record


func picture(tick: int) -> WorldPicture:
	# A gap is not kept: a file that grows may still record the tick.
	if not _record.is_recorded(tick):
		return WorldPicture.new(tick, {}, _record.marks_at(tick), _record.static_world, true)
	var fresh: bool = _is_fresh()
	if fresh and _last.tick == tick:
		return _last
	var key: int = _record.key_tick_for(tick)
	var from: int = key
	var bodies: Dictionary = {}
	# Only with no key row between the two: a gap always ends at a key, so none is stepped over.
	if fresh and _last.tick < tick and key <= _last.tick:
		from = _last.tick + 1
		bodies = _last.bodies()
	for at: int in range(from, tick + 1):
		bodies = _step(bodies, at)
	steps = tick + 1 - from
	_last = WorldPicture.new(tick, bodies, _record.marks_at(tick), _record.static_world)
	_last_key = key
	_last_stamps = _record.stamps(key, tick)
	_last_revision = _record.revision
	return _last


## No row has arrived for any tick the last picture was made from.
func _is_fresh() -> bool:
	if _last == null:
		return false
	if _record.revision != _last_revision:
		if _record.stamps(_last_key, _last.tick) != _last_stamps:
			return false
		_last_revision = _record.revision
	return true


## The bodies of tick `at`, from those of the tick before. A key replaces them all.
func _step(before: Dictionary, at: int) -> Dictionary:
	var rows: Dictionary = _record.rows_at(at)
	var out: Dictionary = {}
	if _record.is_key(at):
		out = rows.duplicate()
	else:
		for id: int in before:
			# A body is not followed after its death tick.
			if not is_dead(before[id]):
				out[id] = before[id]
		for id: int in rows:
			var fields: Dictionary = (out.get(id, {}) as Dictionary).duplicate()
			fields.merge(rows[id], true)
			fields.make_read_only()
			out[id] = fields
	for mark: Dictionary in _record.marks_at(at):
		var kind: Variant = mark.get("kind")
		if kind is String and kind == "gone":
			out.erase(mark.get("body"))
	out.make_read_only()
	return out


## The record says the body is not alive. A body without the field is not dead.
static func is_dead(fields: Dictionary) -> bool:
	var alive: Variant = fields.get("alive")
	return alive is bool and not alive
