class_name PictureBuilder
extends RefCounted
## Builds the picture of a tick: forward from the last picture when that is not before the tick's key, else from
## the key. The ticks on the way change one table of its own; a picture is made of it only at the end, and what
## was given out never changes.

## How many ticks the last picture that was built took; for tests.
var steps: int = 0

var _record: RunRecord = null
var _last: WorldPicture = null
## The ids that are dead in the last picture: they are not followed into the next tick.
var _dead: Array = []
## The key the last picture was built from, the record's stamps from there to its tick, and the record's
## revision when they were added up.
var _last_key: int = 0
var _last_stamps: int = 0
var _last_revision: int = 0
## The picture of the tick before the last one, when it was passed on the way, and the revision it was made at.
var _before: WorldPicture = null
var _before_revision: int = 0


func _init(record: RunRecord) -> void:
	_record = record


func picture(tick: int) -> WorldPicture:
	# A gap is not kept: a file that grows may still record the tick.
	if not _record.is_recorded(tick):
		return WorldPicture.new(tick, {}, _record.marks_at(tick), _record.static_world, true)
	var fresh: bool = _is_fresh()
	if fresh and _last.tick == tick:
		return _last
	var from: int = _record.key_tick_for(tick)
	# Forward from the last picture only with no key row up to the tick before: a gap always ends at a key, so
	# none is stepped over. The tick itself may be a key: then the tick before is still built on the way.
	if fresh and _last.tick < tick and _record.is_recorded(tick - 1) and _record.key_tick_for(tick - 1) <= _last.tick:
		from = _last.tick + 1
	return _build(from, tick)


## The picture of `tick`, reached through every tick after `from`. For each of them `each` is called with
## (is_gap, was, now): `was` is id -> the value of the field `watched` before that tick, of the bodies that have a
## row on it and had a value there; `now` is every body at it, to be read during the call only.
func follow(from: int, tick: int, watched: String, each: Callable) -> WorldPicture:
	picture(from)
	return _build(from + 1, tick, watched, each)


## The picture of `tick` when it was passed on the way to the last one and no row has arrived since; else null.
func kept(tick: int) -> WorldPicture:
	if _before == null or _before.tick != tick or _record.revision != _before_revision:
		return null
	return _before


## No row has arrived for any tick the last picture was made from.
func _is_fresh() -> bool:
	if _last == null:
		return false
	if _record.revision != _last_revision:
		if _record.stamps(_last_key, _last.tick) != _last_stamps:
			return false
		_last_revision = _record.revision
	return true


## The ticks `from` to `to`, on the last picture when that is of the tick before `from`. Without `each` there
## is no gap among them.
func _build(from: int, to: int, watched: String = "", each: Callable = Callable()) -> WorldPicture:
	var goes_on: bool = _last != null and _last.tick == from - 1
	var bodies: Dictionary = _last.bodies().duplicate() if goes_on else {}
	var dead: Array = _dead.duplicate() if goes_on else []
	# id -> the fields of a body that were copied on this walk and no picture holds yet.
	var own: Dictionary = {}
	_before = _last if goes_on and from == to else null
	for at: int in range(from, to + 1):
		if at == to and at > from and _record.is_recorded(at - 1):
			_seal(bodies, own)
			_before = _picture_of(at - 1, bodies.duplicate())
		if not _record.is_recorded(at):
			bodies = {}
			dead = []
			own = {}
			each.call(true, {}, bodies)
			continue
		var rows: Dictionary = _record.rows_at(at)
		var was: Dictionary = {}
		if each.is_valid():
			for id: int in rows:
				var value: Variant = (bodies.get(id, {}) as Dictionary).get(watched)
				if value != null:
					was[id] = value
		if _record.is_key(at):
			bodies = rows.duplicate()
			own = {}
			dead = []
			for id: int in rows:
				if is_dead(rows[id]):
					dead.append(id)
		else:
			# A body is not followed after its death tick.
			for id: int in dead:
				bodies.erase(id)
				own.erase(id)
			dead = []
			_apply(rows, bodies, own, dead)
		for mark: Dictionary in _record.marks_at(at):
			var kind: Variant = mark.get("kind")
			if kind is String and kind == "gone":
				bodies.erase(mark.get("body"))
				own.erase(mark.get("body"))
		if each.is_valid():
			each.call(false, was, bodies)
	steps = to + 1 - from
	_before_revision = _record.revision
	if not _record.is_recorded(to):
		return picture(to)
	_seal(bodies, own)
	_last = _picture_of(to, bodies)
	_dead = dead
	_last_key = _record.key_tick_for(to)
	_last_stamps = _record.stamps(_last_key, to)
	_last_revision = _record.revision
	return _last


## The changed fields of one tick; `dead` gets the ids that die by them.
static func _apply(rows: Dictionary, bodies: Dictionary, own: Dictionary, dead: Array) -> void:
	for id: int in rows:
		var row: Dictionary = rows[id]
		var fields: Variant = own.get(id)
		if fields == null:
			fields = (bodies.get(id, {}) as Dictionary).duplicate()
			bodies[id] = fields
			own[id] = fields
		(fields as Dictionary).merge(row, true)
		# The dead were taken out before: only a row that says so can leave one here.
		if row.has("alive") and is_dead(fields):
			dead.append(id)


## From here on the fields belong to a picture.
static func _seal(bodies: Dictionary, own: Dictionary) -> void:
	for fields: Dictionary in own.values():
		fields.make_read_only()
	own.clear()


func _picture_of(tick: int, bodies: Dictionary) -> WorldPicture:
	bodies.make_read_only()
	return WorldPicture.new(tick, bodies, _record.marks_at(tick), _record.static_world)


## The record says the body is not alive. A body without the field is not dead.
static func is_dead(fields: Dictionary) -> bool:
	var alive: Variant = fields.get("alive")
	return alive is bool and not alive
