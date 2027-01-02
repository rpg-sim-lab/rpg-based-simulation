class_name ThingNode
extends Node2D
## One thing in view: its pictures and texts. It stands on the thing's foot, so that Godot's y sorting draws from
## back to front, and it is used again for another thing when this one leaves the view.

## Names and numbers are drawn above all figures.
const NAME_ABOVE: int = 1
const COUNT_ABOVE: int = 2
## How far right of the foot the number of the bodies on one tile stands, in map pixels.
const NUMBER_ASIDE: float = 6.0

## The id of the shown thing.
var thing_id: Variant = null

var _pictures: Array[Sprite2D] = []
## Made when first needed: most things have no text.
var _letters: MapText = null
var _name: MapText = null
var _count: MapText = null
## The dot of the people most numerous in a building, beside its number.
var _dot: Sprite2D = null
## From the foot to the corner of a picture, where a building shows its number.
var _corner: Vector2 = Vector2.ZERO


## An entry of `ObjectPlaces` or `BodyLooks`. Everything hangs from its foot at rest (`end`, else `foot`).
func show_entry(entry: Dictionary, layer: ObjectLayer) -> void:
	var foot: Vector2 = Vector2(entry.get("end", entry["foot"]))
	var sprites: Array = entry["sprites"]
	thing_id = entry.get("id")
	while _pictures.size() < sprites.size():
		var made: Sprite2D = Sprite2D.new()
		made.centered = false
		add_child(made)
		_pictures.append(made)
	for index: int in _pictures.size():
		var sprite: Sprite2D = _pictures[index]
		sprite.visible = index < sprites.size()
		if sprite.visible:
			sprite.texture = layer.texture(sprites[index]["image"])
			sprite.position = Vector2(sprites[index]["at"]) - foot
			sprite.scale = Vector2.ONE * float(sprites[index].get("scale", 1.0))
	if entry.has("letters"):
		_letters = _text(_letters, 0)
		layer.write_plate(_letters, Vector2(0.0, entry["top"] - foot.y), entry["letters"])
	elif _letters != null:
		_letters.hide()
	if not (entry["label"] as String).is_empty():
		_name = _text(_name, NAME_ABOVE)
		# The name of a place lies under the figures, that of anything else over them.
		_name.z_index = 0 if entry.get("under", false) else NAME_ABOVE
		layer.write_name(_name, entry["label"])
	elif _name != null:
		_name.hide()
	_corner = Vector2(entry["corner"]) - foot if entry.get("family") == "building" else Vector2.ZERO


## The number on the thing: of the bodies in a building, else of those on one tile. None for `inside` 0 and one.
func show_count(entry: Dictionary, inside: int, layer: ObjectLayer) -> void:
	var number: int = inside if inside > 0 else int(entry.get("count", 1))
	if inside == 0 and number <= 1:
		if _count != null:
			_count.hide()
		return
	_count = _text(_count, COUNT_ABOVE)
	layer.write_plate(_count, _corner if inside > 0 else Vector2(NUMBER_ASIDE, 0.0), str(number))


## Right of the number `show_count` wrote on a building; `image` null takes the dot away. `factor` is screen pixels
## for a pixel of the dot.
func show_house_dot(image: Image, number: int, factor: float, layer: ObjectLayer) -> void:
	if image == null:
		if _dot != null:
			_dot.hide()
		return
	if _dot == null:
		_dot = Sprite2D.new()
		_dot.centered = false
		_dot.z_index = COUNT_ABOVE
		add_child(_dot)
	var wide: float = ThemeDB.fallback_font.get_string_size(str(number), HORIZONTAL_ALIGNMENT_LEFT, -1,
		int(layer.looks["label_pixels"])).x
	_dot.texture = layer.texture(image)
	_dot.scale = Vector2.ONE * factor / layer.zoom
	# Half of the number's plate, with its side margin, and one pixel of room.
	_dot.position = _corner + Vector2(ceilf(wide / 2.0) + 3.0, -image.get_height() * factor) / layer.zoom
	_dot.show()


func _text(made: MapText, above: int) -> MapText:
	if made != null:
		return made
	var out: MapText = MapText.new(above)
	add_child(out)
	return out
