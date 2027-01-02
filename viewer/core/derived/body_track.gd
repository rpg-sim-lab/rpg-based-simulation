class_name BodyTrack
extends RefCounted
## One body followed through the recorded ticks, by the same rules as PictureBuilder but without the others.


## [tick, fields] of every recorded tick up to `until` on which the body is followed.
static func of(record: RunRecord, id: int, until: int) -> Array[Array]:
	var out: Array[Array] = []
	var current: Variant = null
	for tick: int in range(record.first_tick(), mini(until, record.last_tick()) + 1):
		if not record.is_recorded(tick):
			continue
		current = _step(record, id, tick, current)
		if current != null:
			out.append([tick, current])
	return out


## The body's tile on a tick; not recorded in a gap or when no row since the key names it.
static func position_at(record: RunRecord, id: int, tick: int) -> FactValue:
	if not record.is_recorded(tick):
		return FactValue.not_recorded()
	for at: int in range(tick, record.key_tick_for(tick) - 1, -1):
		var fields: Dictionary = record.rows_at(at).get(id, {})
		if fields.has("position"):
			return FactValue.known(fields["position"])
	return FactValue.not_recorded()


static func _step(record: RunRecord, id: int, tick: int, before: Variant) -> Variant:
	var rows: Dictionary = record.rows_at(tick)
	var current: Variant = before
	if record.is_key(tick):
		current = rows.get(id)
	else:
		# A body is not followed after its death tick.
		if current != null and PictureBuilder.is_dead(current):
			current = null
		if rows.has(id):
			var fields: Dictionary = {} if current == null else (current as Dictionary).duplicate()
			fields.merge(rows[id], true)
			current = fields
	for mark: Dictionary in record.marks_at(tick):
		if str(mark.get("kind")) == "gone" and mark.get("body") == id:
			return null
	return current
