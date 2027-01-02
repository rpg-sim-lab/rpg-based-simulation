extends HudForm
## Rows of names. Only as many rows are made as one can see (the theme says how many); the others are
## reached by the wheel or the scroll bar.

var _things: Array = []
var _values: FormValues = null
var _words: HudWords = null


func reset() -> void:
	($Shown/Scroll as VScrollBar).set_value_no_signal(0.0)
	_things = []


func _show_known(values: FormValues, words: HudWords) -> void:
	# The same list again is drawn already: its names do not change.
	var drawn: bool = not _things.is_empty() and words == _words and is_same(values.value.data, _things)
	_values = values
	_words = words
	if drawn:
		return
	_things = values.value.data if values.value.data is Array else []
	var rows: VBoxContainer = $Shown/Rows
	var seen: int = mini(_things.size(), maxi(1, get_theme_constant(&"rows_shown", &"link")))
	while rows.get_child_count() < seen:
		rows.add_child(_new_row(rows.get_child_count()))
	for index: int in rows.get_child_count():
		(rows.get_child(index) as Button).visible = index < seen
	var scroll: VScrollBar = $Shown/Scroll
	scroll.max_value = _things.size()
	scroll.page = seen
	scroll.visible = _things.size() > seen
	_fill(0.0)


func _new_row(slot: int) -> Button:
	var button: Button = Button.new()
	button.theme_type_variation = &"link"
	button.alignment = HORIZONTAL_ALIGNMENT_LEFT
	# A name can be a whole sentence.
	button.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	button.pressed.connect(_on_row_pressed.bind(slot))
	button.gui_input.connect(_on_row_input)
	return button


## Puts the names from the scrolled place on into the rows.
func _fill(_moved_to: float) -> void:
	var first: int = int(($Shown/Scroll as VScrollBar).value)
	var rows: VBoxContainer = $Shown/Rows
	for slot: int in rows.get_child_count():
		var button: Button = rows.get_child(slot)
		if not button.visible or first + slot >= _things.size():
			continue
		var item: Variant = _things[first + slot]
		button.disabled = not item is Thing
		button.text = str(_values.name_of.call(item)) if item is Thing else _words.text(str(item))


func _on_row_pressed(slot: int) -> void:
	var at: int = int(($Shown/Scroll as VScrollBar).value) + slot
	if at < _things.size() and _things[at] is Thing:
		open_asked.emit(_things[at])


func _on_row_input(event: InputEvent) -> void:
	var button: InputEventMouseButton = event as InputEventMouseButton
	if button == null or not button.pressed:
		return
	var scroll: VScrollBar = $Shown/Scroll
	if button.button_index == MOUSE_BUTTON_WHEEL_DOWN:
		scroll.value += 1.0
		accept_event()
	elif button.button_index == MOUSE_BUTTON_WHEEL_UP:
		scroll.value -= 1.0
		accept_event()
