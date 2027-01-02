class_name BodyPlaces
extends RefCounted
## Where the bodies of a picture are drawn: outside on their tile (or on the way to it), or counted on the
## building they are in. No nodes. It remembers which way each body last stepped.
## Who stands where is found once for a picture (`take`), over all bodies; only those asked for are then told
## in full (`within`).

## Building id -> number of bodies in it, of the taken picture.
var inside: Dictionary = {}
## Building id -> the people most numerous in it, of equal numbers the first by id; "" when the record tells none.
var house_peoples: Dictionary = {}
## Vector2i tile -> the number in `_stacks` of the bodies on it.
var taken: Dictionary = {}

var _record: RunRecord = null
var _tile: int = 16
## Building id -> true.
var _buildings: Dictionary = {}
## Body id -> true when its last sideways step went left.
var _left: Dictionary = {}
var _picture: WorldPicture = null
## One for each tile with bodies, in the order of the first body's id: [id, tile, tile it comes from, count].
var _stacks: Array = []
var _cells: CellTable = null


func _init(record: RunRecord, tile_pixels: int = 16) -> void:
	_record = record
	_tile = tile_pixels
	_cells = CellTable.new(tile_pixels)
	for row: Dictionary in record.static_world.buildings:
		_buildings[row.get("id")] = true


## `before` is `func(id: int, name: String) -> FactValue` for the tick before the picture's; `part` is how much
## of the way from there is done, 1 for the recorded tile.
## Returns {bodies: [{id, tile, foot, from, mirrored, count, species, job, people}], inside: {building id: number}};
## `from` is the foot on the tile it comes from.
func of(picture: WorldPicture, before: Callable, part: float) -> Dictionary:
	take(picture, before)
	return {"bodies": _told(range(_stacks.size()), part), "inside": inside}


func take(picture: WorldPicture, before: Callable) -> void:
	_picture = picture
	inside = {}
	taken = {}
	_stacks = []
	_cells.clear()
	## Building id -> people -> how many of them are in it.
	var lodged: Dictionary = {}
	for id: int in picture.ids():
		var fields: Dictionary = picture.fields(id)
		var house: Variant = fields.get("lodged_in")
		# A building the world does not hold cannot show a number: the body stays on its tile.
		if house != null and _buildings.has(house):
			inside[house] = inside.get(house, 0) + 1
			var numbers: Dictionary = lodged.get_or_add(house, {})
			var people: String = _word(fields, _record.body_facts(id), "faction_id")
			numbers[people] = numbers.get(people, 0) + 1
			continue
		if not fields.get("position") is Array:
			continue
		var tile: Vector2i = _tile_of(fields["position"])
		if taken.has(tile):
			_stacks[taken[tile]][3] += 1
			continue
		var from: Vector2i = _step_from(id, fields, tile, before)
		if from.x != tile.x:
			_left[id] = tile.x < from.x
		taken[tile] = _stacks.size()
		_cells.add(_foot(tile), _stacks.size())
		_stacks.append([id, tile, from, 1])
	house_peoples = {}
	for house: Variant in lodged:
		house_peoples[house] = _most(lodged[house])


static func _most(numbers: Dictionary) -> String:
	var out: String = ""
	for people: String in numbers:
		if people.is_empty():
			continue
		if out.is_empty() or numbers[people] > numbers[out] or (numbers[people] == numbers[out] and people < out):
			out = people
	return out


## The bodies of the taken picture whose tile is in these squares, as `of` tells them.
func within(cells: Rect2i, part: float) -> Array:
	return _told(_cells.within(cells), part)


func _told(numbers: Array, part: float) -> Array:
	var out: Array = []
	for number: int in numbers:
		var stack: Array = _stacks[number]
		var id: int = stack[0]
		var fields: Dictionary = _picture.fields(id)
		var facts: Dictionary = _record.body_facts(id)
		out.append({
			"id": id,
			"tile": stack[1],
			"foot": _foot(stack[2]).lerp(_foot(stack[1]), clampf(part, 0.0, 1.0)),
			"from": _foot(stack[2]),
			"mirrored": _left.get(id, false),
			"count": stack[3],
			"species": _word(fields, facts, "kind"),
			"job": _word(fields, facts, "occupation"),
			"people": _word(fields, facts, "faction_id"),
		})
	return out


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
