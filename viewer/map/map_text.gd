class_name MapText
extends Node2D
## One short text on the map, centred on its place with its foot there, as large on the screen at every zoom.
## The Label hangs under this node because a scaled Control would be snapped to map pixels.

var _label: Label = Label.new()


func _init(above: int = 0) -> void:
	z_index = above
	add_child(_label)


## `box` is the plate behind the text; its side margins make it wider than the text.
func write(at: Vector2, text: String, zoom: int, settings: LabelSettings, box: StyleBox) -> void:
	position = at
	scale = Vector2.ONE / zoom
	show()
	if _label.text == text and _label.label_settings == settings:
		return
	_label.label_settings = settings
	_label.add_theme_stylebox_override("normal", box)
	_label.text = text
	_label.reset_size()
	# From the font: the Label's smallest size does not tell the text apart from its margins reliably.
	var font: Font = settings.font
	var width: float = font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, settings.font_size).x
	_label.position = Vector2(-floorf(width / 2.0) - box.get_margin(SIDE_LEFT), -font.get_ascent(settings.font_size))


func text() -> String:
	return _label.text if visible else ""
