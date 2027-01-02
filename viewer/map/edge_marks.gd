class_name EdgeMarks
extends Control
## The marks at the edge of the free area for fights and deaths out of it: a button with the mark's picture on a
## dark plate, a small arrow outside it and, for joined ones, their number. It lies over the map and under the HUD,
## takes its own clicks and no keys. A button once made is used again.

signal go_to_asked(tile: Vector2i)

## The picture's place on the plate, and around it.
const PADDING: int = 2
## Pointing right, its base on the plate's border; the second one lies under it as a dark edge.
const ARROW: PackedVector2Array = [Vector2(0, -5), Vector2(7, 0), Vector2(0, 5)]
const ARROW_EDGE: PackedVector2Array = [Vector2(-1, -7), Vector2(9, 0), Vector2(-1, 7)]

## (kind, tick) -> what the mouse over a mark says; not set where no one can tell.
var told: Callable = Callable()

var _view: MapView = null
var _box: StyleBoxFlat = StyleBoxFlat.new()
var _size: float = 0.0
var _buttons: Array[Button] = []


func setup(view: MapView) -> void:
	_view = view
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	z_index = 10
	_box.bg_color = Color.html(view.looks["plate_color"])
	_box.set_content_margin_all(PADDING)
	_size = view.tile_pixels * float(view.looks["mark_screen_scale"]) + 2 * PADDING


## For the map as it lies now; `free` is what of the screen no panel covers.
func show_marks(free: Rect2) -> void:
	var places: Array[Dictionary] = []
	for mark: Dictionary in _view.marks:
		var middle: Vector2 = (Vector2(mark["tile"] as Vector2i) + Vector2(0.5, 0.5)) * _view.tile_pixels
		var place: Dictionary = mark.duplicate()
		place["screen"] = _view.position + middle * _view.scale.x
		places.append(place)
	var marks: Array[Dictionary] = EdgePlaces.of(places, free, float(_view.looks["edge_margin_pixels"]), _size,
		int(_view.looks["edge_marks_most"]))
	for index: int in marks.size():
		if index == _buttons.size():
			_buttons.append(_make())
		_show(_buttons[index], marks[index])
	for index: int in range(marks.size(), _buttons.size()):
		_buttons[index].hide()


func shown() -> Array[Button]:
	return _buttons.filter(func(button: Button) -> bool: return button.visible)


func _make() -> Button:
	var button: Button = Button.new()
	button.focus_mode = Control.FOCUS_NONE
	button.expand_icon = true
	button.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	for state: String in ["normal", "hover", "pressed"]:
		button.add_theme_stylebox_override(state, _box)
	for part: Array in [[ARROW_EDGE, _box.bg_color], [ARROW, Color.WHITE]]:
		var arrow: Polygon2D = Polygon2D.new()
		arrow.polygon = part[0]
		arrow.color = part[1]
		button.add_child(arrow)
	var number: Label = Label.new()
	number.name = "Number"
	number.add_theme_font_size_override("font_size", int(_view.looks["label_pixels"]))
	number.add_theme_color_override("font_color", Color.html(_view.looks["label_color"]))
	number.add_theme_color_override("font_outline_color", Color.html(_view.looks["label_outline_color"]))
	number.add_theme_constant_override("outline_size", int(_view.looks["label_outline_pixels"]))
	button.add_child(number)
	button.pressed.connect(func() -> void: go_to_asked.emit(button.get_meta("tile")))
	add_child(button)
	return button


func _show(button: Button, mark: Dictionary) -> void:
	button.set_meta("tile", mark["tile"])
	button.set_meta("kind", mark["kind"])
	button.icon = _view.mark_layer.textures[mark["kind"]]
	button.tooltip_text = told.call(mark["kind"], mark["tick"]) if told.is_valid() else ""
	button.size = Vector2.ONE * _size
	button.position = (mark["at"] as Vector2) - button.size / 2.0
	var towards: Vector2 = mark["towards"]
	var border: float = _size / 2.0 / maxf(absf(towards.x), absf(towards.y))
	for index: int in 2:
		var arrow: Polygon2D = button.get_child(index)
		arrow.position = button.size / 2.0 + towards * (border + 1.0)
		arrow.rotation = towards.angle()
	var number: Label = button.get_node("Number")
	number.visible = mark["count"] > 1
	number.text = str(mark["count"])
	number.reset_size()
	number.position = button.size - number.size
	button.show()
