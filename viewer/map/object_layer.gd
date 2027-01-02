class_name ObjectLayer
extends Node2D
## Draws what `ObjectPlaces` worked out. Names keep their size on the screen at every zoom.

var entries: Array = []
var looks: Dictionary = {}
var zoom: int = 1:
	set(value):
		zoom = value
		queue_redraw()

var _textures: Dictionary = {}


func _draw() -> void:
	for entry: Dictionary in entries:
		for sprite: Dictionary in entry["sprites"]:
			draw_texture(_texture(sprite["image"]), Vector2(sprite["at"]))
	var font: Font = ThemeDB.fallback_font
	var size: int = int(looks["label_pixels"])
	for entry: Dictionary in entries:
		var label: String = entry["label"]
		if label.is_empty():
			continue
		draw_set_transform(Vector2(entry["foot"]), 0.0, Vector2.ONE / zoom)
		var width: float = font.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
		var at: Vector2 = Vector2(-floorf(width / 2.0), size)
		draw_string_outline(font, at, label, HORIZONTAL_ALIGNMENT_LEFT, -1, size,
			int(looks["label_outline_pixels"]), Color.html(looks["label_outline_color"]))
		draw_string(font, at, label, HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color.html(looks["label_color"]))
	draw_set_transform(Vector2.ZERO)


func _texture(image: Image) -> ImageTexture:
	if not _textures.has(image):
		_textures[image] = ImageTexture.create_from_image(image)
	return _textures[image]
