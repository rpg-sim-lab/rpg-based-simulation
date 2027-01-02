class_name ObjectPlaces
extends RefCounted
## What stands on the ground and where, in map pixels: places, then resources and buildings back to
## front. No nodes. Each entry: {sprites: [{image, at}], label, foot, id, under, family, corner}.

var _library: ArtLibrary = null
var _stand_in: StandIn = null
var _looks: Dictionary = {}
var _prefixes: Dictionary = {}
var _tile: int = 16


func _init(library: ArtLibrary, stand_in: StandIn, looks: Dictionary, prefixes: Dictionary, tile_pixels: int = 16) -> void:
	_library = library
	_stand_in = stand_in
	_looks = looks
	_prefixes = prefixes
	_tile = tile_pixels


func of(world: StaticWorld) -> Array:
	var places: Array = []
	for row: Dictionary in world.places:
		if row.get("position") is Array:
			places.append(_place(row))
	var standing: Array = []
	for row: Dictionary in world.nodes:
		if row.get("position") is Array:
			standing.append(_single(row, "resource"))
	for row: Dictionary in world.buildings:
		if row.get("position") is Array:
			standing.append(_single(row, "building"))
	standing.sort_custom(BodyLooks.in_front)
	return places + standing


## A building or a resource: one picture on its tile, its name only when there is no picture.
func _single(row: Dictionary, family: String) -> Dictionary:
	var kind: String = str(row.get("kind", ""))
	var tile: Vector2i = _tile_of(row)
	var image: Image = _found(family, kind, tile)
	var label: String = ""
	if image == null:
		_library.report_missing("%s %s" % [family, kind])
		image = _stand_in.picture(family)
		label = kind
	var out: Dictionary = _entry(row, tile, [_on_tile(image, tile)], label)
	out["under"] = false
	out["family"] = family
	# The lower right corner of the picture, where a building shows its number.
	out["corner"] = Vector2(out["sprites"][0]["at"] + image.get_size())
	return out


## A place: the location plate with its marker on it; held back or unknown, the empty plate and the name.
func _place(row: Dictionary) -> Dictionary:
	var kind: String = str(row.get("kind", ""))
	var tile: Vector2i = _tile_of(row)
	var plate: Image = _library.picture(_prefixes["place_plate"], tile)
	if plate == null:
		_library.report_missing(str(_prefixes["place_plate"]))
		plate = _stand_in.picture("plate")
	var sprites: Array = [_on_tile(plate, tile)]
	var held: bool = (_looks["held_back"] as Array).has(_library.key_for(_prefixes["place"], kind))
	var marker: Image = null if held else _found("place", kind, tile)
	if marker == null:
		if not held:
			_library.report_missing("place %s" % kind)
		return _entry(row, tile, sprites, kind)
	# The marker sits in the middle of the plate.
	sprites.append({"image": marker, "at": sprites[0]["at"] + (plate.get_size() - marker.get_size()) / 2})
	return _entry(row, tile, sprites, "")


func _found(family: String, kind: String, tile: Vector2i) -> Image:
	var key: String = _library.key_for(_prefixes[family], kind)
	return null if key.is_empty() else _library.picture(key, tile)


## The bottom centre of the picture on the bottom centre of the tile.
func _on_tile(image: Image, tile: Vector2i) -> Dictionary:
	return {"image": image, "at": _foot(tile) - Vector2i(image.get_width() / 2, image.get_height())}


func _foot(tile: Vector2i) -> Vector2i:
	return tile * _tile + Vector2i(_tile / 2, _tile)


func _entry(row: Dictionary, tile: Vector2i, sprites: Array, label: String) -> Dictionary:
	return {"id": row.get("id"), "foot": _foot(tile), "sprites": sprites,
		"label": label.replace("_", " ").to_lower(), "under": true}


static func _tile_of(row: Dictionary) -> Vector2i:
	var position: Array = row["position"]
	return Vector2i(int(position[0]), int(position[1]))
