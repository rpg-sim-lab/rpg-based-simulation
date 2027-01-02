class_name BodyLooks
extends RefCounted
## What a placed body looks like at a zoom step: far a dot, middle a figure, near the figure with its job mark.
## While `coloured`, the dot is that of the body's people, and beside the feet of a figure stands the same dot.
## Gives entries of the same shape as `ObjectPlaces`, sorted from back to front. No nodes.

const SHAPES_PATH: String = "res://data/stand_in_shapes.json"
const UNKNOWN: String = "unknown"

var peoples: PeoplesLooks = PeoplesLooks.read()
## Whether the map tells the peoples apart.
var coloured: bool = false

## Picture -> the part of it that is drawn.
var _drawn: Dictionary = {}
var _library: ArtLibrary = null
var _looks: Dictionary = {}
var _prefixes: Dictionary = {}
var _tile: int = 16
var _shapes: StandIn = StandIn.new(SHAPES_PATH)
## Picture -> the same picture looking left.
var _turned: Dictionary = {}


func _init(library: ArtLibrary, looks: Dictionary, prefixes: Dictionary, tile_pixels: int = 16) -> void:
	_library = library
	_looks = looks
	_prefixes = prefixes
	_tile = tile_pixels


## "far", "middle" or "near".
func step_of(zoom: int) -> String:
	if zoom <= int(_looks["far_up_to_zoom"]):
		return "far"
	return "near" if zoom >= int(_looks["near_from_zoom"]) else "middle"


## `others` holds the tiles with bodies on them (as keys) when `placed` is only a part of them.
func entries(placed: Array, zoom: int, others: Dictionary = {}) -> Array:
	var step: String = step_of(zoom)
	var taken: Dictionary = others
	if taken.is_empty():
		for body: Dictionary in placed:
			taken[body["tile"]] = true
	var out: Array = []
	for body: Dictionary in placed:
		out.append(_entry(body, step, _looks["hide_covering_marks"] and _below_another(body["tile"], taken)))
		if coloured and step != "far":
			_add_dot(out[-1], body.get("people", ""), zoom)
	out.sort_custom(in_front)
	return out


## A mark above the head would cover a body on one of the two tiles straight above.
static func _below_another(tile: Vector2i, taken: Dictionary) -> bool:
	return taken.has(tile + Vector2i(0, -1)) or taken.has(tile + Vector2i(0, -2))


## The order of drawing bodies: by foot, then by id.
static func in_front(a: Dictionary, b: Dictionary) -> bool:
	return a["foot"].y < b["foot"].y or (a["foot"].y == b["foot"].y and a["id"] < b["id"])


## The picture `figure.<species>` when there is one, else the stand-in of the species.
func figure(species: String) -> Image:
	var key: String = _library.key_for(_prefixes["creature"], species)
	var image: Image = null if key.is_empty() else _library.picture(key)
	if image != null:
		return image
	_library.report_missing("creature %s" % species)
	var shape: String = ArtLibrary.normalized(species)
	return _shapes.picture(shape if _shapes.has(shape) else UNKNOWN)


func _entry(body: Dictionary, step: String, no_mark: bool) -> Dictionary:
	var foot: Vector2 = body["foot"]
	var out: Dictionary = {"id": body["id"], "tile": body["tile"], "foot": foot, "sprites": [], "label": "",
		"count": body["count"],
		# The pictures hang from `end`; on the way there the whole entry is moved, from `from`.
		"end": foot, "from": body.get("from", foot)}
	if step == "far":
		var dot: Image = peoples.dot(body.get("people", "")) if coloured else peoples.plain_dot()
		out["sprites"].append({"image": dot, "at": foot - Vector2(dot.get_width() / 2, (_tile + dot.get_height()) / 2)})
		out["top"] = foot.y - _tile
		return out
	var image: Image = figure(body["species"])
	if body["mirrored"]:
		image = _looking_left(image)
	var at: Vector2 = foot - Vector2(image.get_width() / 2, image.get_height())
	out["sprites"].append({"image": image, "at": at})
	out["top"] = at.y
	if step == "near" and not no_mark and not (body["job"] as String).is_empty():
		_add_job(out, body["job"])
	return out


## Screen pixels for a pixel of a dot beside a figure or a building.
static func dot_factor(looks: Dictionary, zoom: int) -> float:
	return 2.0 if zoom >= int(looks["dot_double_from_zoom"]) else 1.0


## Right of the drawn part of the figure, its lower end on the foot line; once doubled it overlaps that part a
## little, at its lower right corner. On a tile with a number, right of the number.
func _add_dot(out: Dictionary, people: String, zoom: int) -> void:
	var figure_sprite: Dictionary = out["sprites"][0]
	var image: Image = figure_sprite["image"]
	if not _drawn.has(image):
		_drawn[image] = image.get_used_rect()
	var dot: Image = peoples.dot(people)
	var size: float = dot_factor(_looks, zoom) / zoom
	var x: float = (figure_sprite["at"] as Vector2).x + (_drawn[image] as Rect2i).end.x
	if dot_factor(_looks, zoom) > 1.0:
		x -= float(_looks["dot_overlap_screen_pixels"]) / zoom
	if int(out["count"]) > 1:
		x = maxf(x, (out["foot"] as Vector2).x + ThingNode.NUMBER_ASIDE + 10.0 / zoom)
	out["sprites"].append({"image": dot, "at": Vector2(x, (out["foot"] as Vector2).y - dot.get_height() * size),
		"scale": size})


## The top of an entry in map pixels, its job mark with it; a plate of letters is `letters` high.
static func top_of(entry: Dictionary, letters: float) -> float:
	var out: float = entry["top"]
	for sprite: Dictionary in entry["sprites"]:
		out = minf(out, sprite["at"].y)
	return out - letters if entry.has("letters") else out


## The job's picture above the head; without a picture, its first two letters on a small plate.
func _add_job(out: Dictionary, job: String) -> void:
	var key: String = _library.key_for(_prefixes["job"], job)
	var mark: Image = null if key.is_empty() else _library.picture(key)
	var head: Vector2 = Vector2(out["foot"].x, out["top"])
	if mark != null:
		out["sprites"].append({"image": mark, "at": head - Vector2(mark.get_width() / 2, mark.get_height())})
		return
	_library.report_missing("job %s" % job)
	out["letters"] = ArtLibrary.normalized(job).left(2)


func _looking_left(image: Image) -> Image:
	if not _turned.has(image):
		var turned: Image = image.duplicate()
		turned.flip_x()
		_turned[image] = turned
	return _turned[image]
