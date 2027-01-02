class_name BodyPlaces
extends RefCounted
## Where the bodies of a picture are drawn: outside on their tile (or on the way to it), or counted on the
## building they are in. No nodes. It remembers only which way each body last stepped.

var _record: RunRecord = null
var _tile: int = 16
## Building id -> true.
var _buildings: Dictionary = {}
## Body id -> true when its last sideways step went left.
var _left: Dictionary = {}


func _init(record: RunRecord, tile_pixels: int = 16) -> void:
	_record = record
	_tile = tile_pixels
	for row: Dictionary in record.static_world.buildings:
		_buildings[row.get("id")] = true


## `before` is `func(id: int, name: String) -> FactValue` for the tick before the picture's; `part` is how much
## of the way from there is done, 1 for the recorded tile.
## Returns {bodies: [{id, tile, foot, mirrored, count, species, job}], inside: {building id: number}}.
func of(picture: WorldPicture, before: Callable, part: float) -> Dictionary:
	var bodies: Array = []
	var inside: Dictionary = {}
	var taken: Dictionary = {}
	for id: int in picture.ids():
		var fields: Dictionary = picture.fields(id)
		var house: Variant = fields.get("lodged_in")
		# A building the world does not hold cannot show a number: the body stays on its tile.
		if house != null and _buildings.has(house):
			inside[house] = inside.get(house, 0) + 1
			continue
		if not fields.get("position") is Array:
			continue
		var tile: Vector2i = _tile_of(fields["position"])
		if taken.has(tile):
			bodies[taken[tile]]["count"] += 1
			continue
		var from: Vector2i = _step_from(id, fields, tile, before)
		if from.x != tile.x:
			_left[id] = tile.x < from.x
		taken[tile] = bodies.size()
		var facts: Dictionary = _record.body_facts(id)
		bodies.append({
			"id": id,
			"tile": tile,
			"foot": _foot(from).lerp(_foot(tile), clampf(part, 0.0, 1.0)),
			"mirrored": _left.get(id, false),
			"count": 1,
			"species": _word(fields, facts, "kind"),
			"job": _word(fields, facts, "occupation"),
		})
	return {"bodies": bodies, "inside": inside}


## The tile of the tick before, when the body made an ordinary step from it; else its own tile, so that it snaps:
## birth, death, a longer way, into or out of a building, and after a gap.
func _step_from(id: int, fields: Dictionary, tile: Vector2i, before: Callable) -> Vector2i:
	if PictureBuilder.is_dead(fields):
		return tile
	var position: FactValue = before.call(id, "position")
	if not (position.is_known() and position.data is Array):
		return tile
	var house: FactValue = before.call(id, "lodged_in")
	if house.data != null or fields.get("lodged_in") != null:
		return tile
	var from: Vector2i = _tile_of(position.data)
	return from if absi(tile.x - from.x) <= 1 and absi(tile.y - from.y) <= 1 else tile


## The bottom centre of a tile, in map pixels.
func _foot(tile: Vector2i) -> Vector2:
	return Vector2(tile * _tile + Vector2i(_tile / 2, _tile))


static func _tile_of(position: Array) -> Vector2i:
	return Vector2i(int(position[0]), int(position[1]))


static func _word(fields: Dictionary, facts: Dictionary, name: String) -> String:
	var value: Variant = fields.get(name, facts.get(name))
	return value if value is String else ""
