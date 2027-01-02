class_name OpenedLayer
extends Node2D
## What marks the opened thing and the one under the mouse, drawn on the ground: a ring at the feet of a creature,
## corners around a building or a tile. Every line has a dark edge and one width on the screen at every zoom step.
## The lines of the members of an opened people hang on their figures (`MemberLine`), with the same widths.

const RING: String = "ring"
const CORNERS: String = "corners"
const RING_POINTS: int = 32

## The shown shapes, from the lowest up: {shape, color, strength} with `center` and `radius` (ring) or `rect`
## (corners), in map pixels.
var shapes: Array[Dictionary] = []
var outline: Color = Color.BLACK
## In screen pixels.
var line_pixels: float = 2.0
var edge_pixels: float = 1.0
var zoom: int = 1


func show_shapes(made: Array[Dictionary], at_zoom: int) -> void:
	if made == shapes and at_zoom == zoom:
		return
	shapes = made
	zoom = at_zoom
	queue_redraw()


## The shapes of what `places` names, among what stands near the view. `entries` is Vector2i tile -> the entry of
## the body there, `buildings` building id -> its entry; `far` says that bodies are dots.
static func shapes_of(places: OpenedPlaces, strength: float, entries: Dictionary, buildings: Dictionary,
		tile_pixels: int, far: bool, at_zoom: int) -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var tile: float = tile_pixels
	var pixel: float = 1.0 / at_zoom
	if places.building != null and buildings.has(places.building):
		out.append({"shape": CORNERS, "rect": _rect(buildings[places.building]).grow(2.0 * pixel),
			"color": Color.WHITE, "strength": strength})
	if places.tile != null:
		var at: Vector2i = places.tile
		if not places.at_feet:
			out.append({"shape": CORNERS, "rect": Rect2(Vector2(at) * tile, Vector2(tile, tile)),
				"color": Color.WHITE, "strength": strength})
		else:
			var foot: Vector2 = entries[at]["foot"] if entries.has(at) else Vector2(at.x + 0.5, at.y + 1) * tile
			var ring: Dictionary = {"shape": RING, "center": foot - Vector2(0.0, 1.0),
				"radius": Vector2(tile * 0.7, tile * 0.35), "color": Color.WHITE, "strength": strength}
			if far:
				ring["center"] = foot - Vector2(0.0, tile / 2.0)
				ring["radius"] = Vector2(tile, tile) / 2.0
			out.append(ring)
	return out


## The picture of an entry where it stands now.
static func _rect(entry: Dictionary) -> Rect2:
	var sprite: Dictionary = entry["sprites"][0]
	var moved: Vector2 = Vector2(entry["foot"]) - Vector2(entry.get("end", entry["foot"]))
	return Rect2(Vector2(sprite["at"]) + moved, (sprite["image"] as Image).get_size())


## The polylines of a ring or of corners.
func lines_of(shape: Dictionary) -> Array[PackedVector2Array]:
	var out: Array[PackedVector2Array] = []
	match shape["shape"]:
		RING:
			var ring: PackedVector2Array = []
			for index: int in RING_POINTS + 1:
				var angle: float = TAU * index / RING_POINTS
				ring.append(shape["center"] + shape["radius"] * Vector2(cos(angle), sin(angle)))
			out.append(ring)
		CORNERS:
			var rect: Rect2 = shape["rect"]
			var arm: float = minf(rect.size.x, rect.size.y) * 0.3
			for corner: Vector2 in [Vector2(0, 0), Vector2(1, 0), Vector2(1, 1), Vector2(0, 1)]:
				var at: Vector2 = rect.position + rect.size * corner
				var inwards: Vector2 = Vector2.ONE - corner * 2.0
				out.append(PackedVector2Array([at + Vector2(0.0, arm * inwards.y), at,
					at + Vector2(arm * inwards.x, 0.0)]))
	return out


func _draw() -> void:
	var pixel: float = 1.0 / zoom
	var wide: float = (line_pixels + 2.0 * edge_pixels) * pixel
	for shape: Dictionary in shapes:
		var strength: float = shape["strength"]
		var lines: Array[PackedVector2Array] = lines_of(shape)
		for line: PackedVector2Array in lines:
			# The edge reaches past the ends too.
			var longer: PackedVector2Array = line.duplicate()
			var last: int = line.size() - 1
			longer[0] += (line[0] - line[1]).normalized() * edge_pixels * pixel
			longer[last] += (line[last] - line[last - 1]).normalized() * edge_pixels * pixel
			draw_polyline(longer, Color(outline, strength), wide)
		for line: PackedVector2Array in lines:
			draw_polyline(line, Color(shape["color"] as Color, strength), line_pixels * pixel)
