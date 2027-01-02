extends HudForm
## A list of rows of things, each two lines high: a picture, the name, a number and its change, and below them the
## number's bar and its course. The fact's row says which values these are. Only the rows one can see exist.

const ROW: String = "res://hud/forms/list_row.tscn"

var _things: Array = []
var _values: FormValues = null
var _seen: SeenRows = null
## The largest number of the list: its bar is full.
var _most: float = 0.0


func reset() -> void:
	($Shown/Scroll as VScrollBar).set_value_no_signal(0.0)
	_things = []


## The rows that show something now, from the top.
func shown_rows() -> Array[Control]:
	return [] as Array[Control] if _seen == null else _seen.shown()


func made_rows() -> int:
	return 0 if _seen == null else _seen.made()


func _show_known(values: FormValues, _words: HudWords) -> void:
	_values = values
	_things = values.value.data
	if _seen == null:
		_start()
	_most = 0.0
	if values.row.row_number != "":
		for thing: Thing in _things:
			var number: float = (values.value_of.call(thing, values.row.row_number) as FactValue).number()
			_most = _most if is_nan(number) else maxf(_most, number)
	var unit: int = get_theme_constant(&"row_height", &"list_rows")
	var area: Control = $Shown/Area
	area.custom_minimum_size.y = unit * mini(_things.size(), get_theme_constant(&"rows_shown", &"list_rows"))
	# Each row is one unit high.
	_seen.lay(PackedInt32Array(range(_things.size() + 1)), unit)
	_seen.fill()


func _start() -> void:
	var area: Control = $Shown/Area
	var bar: VScrollBar = $Shown/Scroll
	_seen = SeenRows.new(area, bar, _new_row, _show_row)
	area.resized.connect(_on_resized)
	area.gui_input.connect(_on_input)
	bar.value_changed.connect(_on_scrolled)


func _on_resized() -> void:
	_seen.fit()
	_seen.fill()


func _on_scrolled(_to: float) -> void:
	_seen.fill()


func _on_input(event: InputEvent) -> void:
	if _seen.wheel(event, 1.0):
		accept_event()


func _new_row() -> Control:
	var row: Control = (load(ROW) as PackedScene).instantiate()
	var named: Button = row.get_node("Top/Name")
	named.pressed.connect(func() -> void: open_asked.emit(row.get_meta(&"thing")))
	return row


func _show_row(row: Control, at: int) -> void:
	var thing: Thing = _things[at]
	var fact: HudRows.Fact = _values.row
	row.set_meta(&"thing", thing)
	var picture: TextureRect = row.get_node("Top/Picture")
	picture.texture = _values.dot_of.call(thing) if _values.dot_of.is_valid() else null
	picture.visible = picture.texture != null
	var size_of: int = get_theme_constant(&"picture", &"list_rows")
	picture.custom_minimum_size.x = size_of
	picture.custom_minimum_size.y = size_of
	(row.get_node("Top/Name") as Button).text = str(_values.name_of.call(thing))
	var number: FactValue = _asked(thing, fact.row_number)
	_write(row.get_node("Top/Number"), number, false)
	_write(row.get_node("Top/Change"), _asked(thing, fact.row_change), true)
	var length: ProgressBar = row.get_node("Bottom/Bar")
	length.max_value = _most if _most > 0.0 else 1.0
	length.value = 0.0 if is_nan(number.number()) else number.number()
	var course: FactValue = _asked(thing, fact.row_line)
	(row.get_node("Bottom/Line") as LineGraph).show_line(course.data as NumberLine, _values.until)
	var faint: FactValue = _asked(thing, fact.row_faint)
	row.modulate = get_theme_color(&"faint" if faint.data == true else &"now", &"list_rows")


func _asked(thing: Thing, name: String) -> FactValue:
	return FactValue.not_recorded() if name == "" else _values.value_of.call(thing, name)


## A number in its column; a change has a plus in front of a rise, and one that is not recorded is left blank.
func _write(label: Label, value: FactValue, change: bool) -> void:
	var number: float = value.number()
	label.custom_minimum_size.x = get_theme_constant(&"column", label.theme_type_variation)
	label.text = "" if is_nan(number) else amount(number)
	if change and number > 0.0:
		label.text = "+" + label.text
