class_name PictureBuilder
extends RefCounted
## Builds the picture of a tick: from the last picture when it is the next tick, else from the key before it.

var _record: RunRecord = null
var _last: WorldPicture = null
## The record's stamp of the last picture's tick when it was built.
var _last_stamp: int = 0


func _init(record: RunRecord) -> void:
	_record = record


func picture(tick: int) -> WorldPicture:
	# A gap is not kept: a file that grows may still record the tick.
	if not _record.is_recorded(tick):
		return WorldPicture.new(tick, {}, _record.marks_at(tick), _record.static_world, true)
	var fresh: bool = _last != null and _record.stamp(_last.tick) == _last_stamp
	if fresh and _last.tick == tick:
		return _last
	var from: int = 0
	var bodies: Dictionary = {}
	if fresh and _last.tick == tick - 1 and not _record.is_key(tick):
		from = tick
		bodies = _last.bodies()
	else:
		from = _record.key_tick_for(tick)
	for at: int in range(from, tick + 1):
		bodies = _step(bodies, at)
	_last = WorldPicture.new(tick, bodies, _record.marks_at(tick), _record.static_world)
	_last_stamp = _record.stamp(tick)
	return _last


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
