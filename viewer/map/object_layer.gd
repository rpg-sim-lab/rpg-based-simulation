class_name ObjectLayer
extends Node2D
## Draws what stands on the ground: places under all, then buildings, resources and bodies together from back
## to front, then names and numbers. Text keeps its size on the screen at every zoom.

## What `ObjectPlaces` worked out.
var entries: Array = []:
	set(value):
		entries = value
		_under = value.filter(func(entry: Dictionary) -> bool: return entry["under"])
		_standing = value.filter(func(entry: Dictionary) -> bool: return not entry["under"])
## What `BodyLooks` worked out, from back to front.
var bodies: Array = []
## Building id -> number of bodies in it.
var inside: Dictionary = {}
## Shown in `gap_at` when not empty.
var gap_line: String = ""
var gap_at: Vector2 = Vector2.ZERO
var looks: Dictionary = {}
var zoom: int = 1:
	set(value):
		zoom = value
		queue_redraw()

var _under: Array = []
var _standing: Array = []
var _textures: Dictionary = {}


func _draw() -> void:
	var all: Array = _under + merged(_standing, bodies)
	for entry: Dictionary in all:
		for sprite: Dictionary in entry["sprites"]:
			# On a whole screen pixel, also between two tiles.
			draw_texture(_texture(sprite["image"]), (Vector2(sprite["at"]) * zoom).round() / zoom)
		if entry.has("letters"):
			_write(Vector2(entry["foot"].x, entry["top"]), entry["letters"], true)
	for entry: Dictionary in all:
		if not (entry["label"] as String).is_empty():
			_write(Vector2(entry["foot"]) + Vector2(0.0, _label_height() / zoom), entry["label"], false)
	for entry: Dictionary in all:
		if entry.get("family") == "building" and inside.has(entry["id"]):
			_write(entry["corner"], str(inside[entry["id"]]), true)
		elif int(entry.get("count", 1)) > 1:
			_write(Vector2(entry["foot"].x + 6.0, entry["foot"].y), str(entry["count"]), true)
	if not gap_line.is_empty():
		_write(gap_at, gap_line, true)


## Two lists from back to front as one; on one foot line a body is in front of what stands.
static func merged(standing: Array, moving: Array) -> Array:
	var out: Array = []
	var next: int = 0
	for entry: Dictionary in standing:
		while next < moving.size() and moving[next]["foot"].y < entry["foot"].y:
			out.append(moving[next])
			next += 1
		out.append(entry)
	out.append_array(moving.slice(next))
	return out


func _label_height() -> float:
	return float(looks["label_pixels"])


## Text centred on `at` with its foot there; on a dark plate, or outlined.
func _write(at: Vector2, text: String, on_plate: bool) -> void:
	var font: Font = ThemeDB.fallback_font
	var size: int = int(looks["label_pixels"])
	draw_set_transform(at, 0.0, Vector2.ONE / zoom)
	var width: float = font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	var from: Vector2 = Vector2(-floorf(width / 2.0), 0.0)
	if on_plate:
		var ascent: float = font.get_ascent(size)
		draw_rect(Rect2(from - Vector2(2.0, ascent), Vector2(width + 4.0, ascent + font.get_descent(size))),
			Color.html(looks["plate_color"]))
	else:
		draw_string_outline(font, from, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size,
			int(looks["label_outline_pixels"]), Color.html(looks["label_outline_color"]))
	draw_string(font, from, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color.html(looks["label_color"]))
	draw_set_transform(Vector2.ZERO)


func _texture(image: Image) -> ImageTexture:
	if not _textures.has(image):
		_textures[image] = ImageTexture.create_from_image(image)
	return _textures[image]
