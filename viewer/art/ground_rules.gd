class_name GroundRules
extends RefCounted
## The ground rules every client shares (docs/assets/store_contract.md): which variant a tile shows
## and which border pieces lie on it. Data from `ground_rules.json`; knows no picture and no screen.

const EDGE: String = "edge"
const OUTER: String = "outer_corner"
const INNER: String = "inner_corner"

## Side: offset and clockwise turn. The order is the draw order of the edges.
const SIDES: Dictionary = {
	"N": [Vector2i(0, -1), 0], "E": [Vector2i(1, 0), 90], "S": [Vector2i(0, 1), 180], "W": [Vector2i(-1, 0), 270],
}
## Corner: offset, turn and the two sides next to it. The order is the draw order of the corners.
const CORNERS: Dictionary = {
	"NE": [Vector2i(1, -1), 0, "N", "E"], "SE": [Vector2i(1, 1), 90, "E", "S"],
	"SW": [Vector2i(-1, 1), 180, "S", "W"], "NW": [Vector2i(-1, -1), 270, "W", "N"],
}

var seed_value: int = 1
var tile_pixels: int = 16
var border_depth: int = 4
## Kind of piece -> registry key of its mask.
var mask_keys: Dictionary = {}

var _variant_text: String = "{key}|{x}|{y}|{seed}"
var _piece_text: String = "border:{mask_key}:{number}:{turn}"
## Name -> place in the border order, lowest first. Hard-edged and unknown names are not in it.
var _rank: Dictionary = {}
var _number: Dictionary = {}


func _init(data: Dictionary = {}) -> void:
	if data.is_empty():
		return
	seed_value = int(data["seed"])
	tile_pixels = int(data["tile_pixels"])
	border_depth = int(data["border_depth"])
	mask_keys = data["mask_keys"]
	_variant_text = data["hash_texts"]["variant"]
	_piece_text = data["hash_texts"]["border_piece_key"]
	for entry: Dictionary in data["border_order"]:
		_rank[entry["name"]] = _rank.size()
		_number[entry["name"]] = int(entry["number"])


## Without the file there are no borders, and the ground is still drawn.
static func read(path: String) -> GroundRules:
	var data: Variant = null
	if FileAccess.file_exists(path):
		data = JSON.parse_string(FileAccess.get_file_as_string(path))
	return GroundRules.new(data if data is Dictionary else {})


static func fnv1a32(text: String) -> int:
	var value: int = 0x811C9DC5
	for byte: int in text.to_utf8_buffer():
		value = ((value ^ byte) * 0x01000193) & 0xFFFFFFFF
	return value


## The declared value that the cell (x, y) shows for a key.
func pick(key: String, x: int, y: int, values: Array) -> String:
	var text: String = _variant_text.format({"key": key, "x": x, "y": y, "seed": seed_value})
	return str(values[fnv1a32(text) % values.size()])


## The pieces over the cell (x, y), in draw order: {neighbour, kind, turn, variant}.
## `name_at.call(x, y)` gives the resolved terrain name, empty off the map. `masks` holds the declared
## variants of every kind of piece that has a picture.
func pieces(name_at: Callable, x: int, y: int, masks: Dictionary) -> Array:
	var own: String = name_at.call(x, y)
	if not _rank.has(own):
		return []
	var sides: Dictionary = {}
	for side: String in SIDES:
		sides[side] = _higher(name_at, own, Vector2i(x, y) + (SIDES[side][0] as Vector2i))
	var corners: Dictionary = {}
	for corner: String in CORNERS:
		corners[corner] = _higher(name_at, own, Vector2i(x, y) + (CORNERS[corner][0] as Vector2i))
	var found: Array = []
	for name: String in sides.values() + corners.values():
		if not name.is_empty() and not found.has(name):
			found.append(name)
	found.sort_custom(func(a: String, b: String) -> bool: return _rank[a] < _rank[b])
	var out: Array = []
	for neighbour: String in found:
		for shape: Array in _shapes(neighbour, sides, corners, masks.has(INNER)):
			var kind: String = shape[0]
			if not masks.has(kind):
				continue
			var key: String = _piece_text.format(
				{"mask_key": mask_keys[kind], "number": _number[neighbour], "turn": shape[1]})
			out.append({"neighbour": neighbour, "kind": kind, "turn": shape[1], "variant": pick(key, x, y, masks[kind])})
	return out


## The name of the tile at `at` when it draws onto `own`, else empty.
func _higher(name_at: Callable, own: String, at: Vector2i) -> String:
	var other: String = name_at.call(at.x, at.y)
	return other if _rank.has(other) and _rank[other] > _rank[own] else ""


## [kind, turn] of one higher neighbour: edges, then inner corners, then outer corners.
static func _shapes(neighbour: String, sides: Dictionary, corners: Dictionary, has_inner: bool) -> Array:
	var used: Array = []
	var inner: Array = []
	if has_inner:
		for corner: String in CORNERS:
			var first: String = CORNERS[corner][2]
			var second: String = CORNERS[corner][3]
			if sides[first] == neighbour and sides[second] == neighbour and not used.has(first) and not used.has(second):
				inner.append([INNER, CORNERS[corner][1]])
				used.append_array([first, second])
	var out: Array = []
	for side: String in SIDES:
		if sides[side] == neighbour and not used.has(side):
			out.append([EDGE, SIDES[side][1]])
	out.append_array(inner)
	for corner: String in CORNERS:
		var spec: Array = CORNERS[corner]
		if corners[corner] == neighbour and sides[spec[2]] != neighbour and sides[spec[3]] != neighbour:
			out.append([OUTER, spec[1]])
	return out


## The mask of one piece, ready to cut with: the authored picture, capped to `border_depth` from the edge
## it may cover, turned clockwise. Opaque where the neighbour's tile shows.
func cut(mask: Image, kind: String, turn: int) -> Image:
	var size: int = tile_pixels
	var out: Image = Image.create_empty(size, size, false, Image.FORMAT_RGBA8)
	for y: int in mini(size, mask.get_height()):
		for x: int in mini(size, mask.get_width()):
			var north: bool = y < border_depth
			var east: bool = x >= size - border_depth
			var allowed: bool = north if kind == EDGE else (north and east if kind == OUTER else north or east)
			if allowed and mask.get_pixel(x, y).a8 >= 128:
				out.set_pixel(x, y, Color.WHITE)
	for quarter: int in int(turn / 90.0):
		out.rotate_90(CLOCKWISE)
	return out
