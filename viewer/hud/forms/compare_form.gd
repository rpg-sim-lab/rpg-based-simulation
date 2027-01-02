extends HudForm
## Comparison bars: one for each entry, its words above it, the longest bar for the largest number. An entry is a
## dictionary with `count` and the values its words name; a thing among them is a link. The entries come largest
## first: only as many as the theme says are shown, and how many more there are is said below.

const ENTRY: String = "res://hud/forms/compare_entry.tscn"
const AMOUNT: String = "count"

var _entries: Array = []
var _words: HudWords = null


func reset() -> void:
	_entries = []


func show_value(row: HudRows.Fact, values: FormValues, words: HudWords) -> void:
	super(row, values, words)
	var left: int = _entries.size() - _most_shown()
	var more: Label = $More
	more.visible = state == State.KNOWN and left > 0
	if more.visible:
		more.text = words.text(HudWords.MORE).format({"count": left})


func _most_shown() -> int:
	return get_theme_constant(&"entries", &"words_line")


func _show_known(values: FormValues, words: HudWords) -> void:
	# The same list again is drawn already.
	if not _entries.is_empty() and words == _words and is_same(values.value.data, _entries):
		return
	_words = words
	_entries = values.value.data if values.value.data is Array else []
	var box: VBoxContainer = $Shown
	var seen: int = mini(_entries.size(), _most_shown())
	while box.get_child_count() < seen:
		box.add_child((load(ENTRY) as PackedScene).instantiate())
	var most: float = 0.0
	for entry: Dictionary in _entries:
		most = maxf(most, entry[AMOUNT])
	for index: int in box.get_child_count():
		var row: Control = box.get_child(index)
		row.visible = index < seen
		if row.visible:
			_fill(row, _entries[index], most, values)


func _fill(row: Control, entry: Dictionary, most: float, values: FormValues) -> void:
	var template: String = _words.text(values.row.label)
	var parts: Array[HudTelling.Part] = HudTelling.parts_of(template, entry, values.name_of, _words)
	var line: HFlowContainer = row.get_node("Label")
	while line.get_child_count() < parts.size():
		line.add_child(_new_part())
	for index: int in line.get_child_count():
		var button: Button = line.get_child(index)
		button.visible = index < parts.size()
		if not button.visible:
			continue
		button.text = parts[index].text
		button.disabled = parts[index].thing == null
		button.set_meta(&"thing", parts[index].thing)
	var bar: ProgressBar = row.get_node("Amount/Bar")
	bar.max_value = most if most > 0.0 else 1.0
	bar.value = entry[AMOUNT]
	var number: Label = row.get_node("Amount/Number")
	number.text = amount(entry[AMOUNT])
	number.custom_minimum_size.x = get_theme_constant(&"column", number.theme_type_variation)


func _new_part() -> Button:
	var button: Button = Button.new()
	button.theme_type_variation = &"link"
	button.pressed.connect(func() -> void: open_asked.emit(button.get_meta(&"thing")))
	return button
