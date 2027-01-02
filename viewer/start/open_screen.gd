class_name OpenScreen
extends CanvasLayer
## What lies over the map: the sentence, the button "Open a record" while nothing is shown, and the file window.
## A chosen file is only told (`chosen`); opening is the program's.

signal chosen(path: String)

var label: Label = Label.new()
var button: Button = Button.new()
var dialog: FileDialog = FileDialog.new()


func _init() -> void:
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	label.add_theme_constant_override("outline_size", 6)
	label.add_theme_color_override("font_outline_color", Color.BLACK)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(label)
	button.text = "Open a record"
	# The keys are the map's: a focused button would take Space.
	button.focus_mode = Control.FOCUS_NONE
	button.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	button.grow_horizontal = Control.GROW_DIRECTION_BOTH
	button.grow_vertical = Control.GROW_DIRECTION_BOTH
	button.pressed.connect(choose)
	add_child(button)
	dialog.title = "Open a record"
	dialog.access = FileDialog.ACCESS_FILESYSTEM
	dialog.file_mode = FileDialog.FILE_MODE_OPEN_FILE
	dialog.use_native_dialog = true
	dialog.filters = PackedStringArray(["*.jsonl, *.gz ; Review records"])
	dialog.file_selected.connect(chosen.emit)
	add_child(dialog)


## The sentence at the top of `area` of a window of size `window`, as wide as the area.
func keep_in(area: Rect2, window: Vector2) -> void:
	# The label hangs on the top edge from side to side: its offsets are the distances from there.
	label.offset_left = area.position.x
	label.offset_right = area.end.x - window.x
	label.offset_top = area.position.y


## The system's own file window where there is one, else the engine's.
func choose() -> void:
	dialog.popup_centered_ratio(0.7)
