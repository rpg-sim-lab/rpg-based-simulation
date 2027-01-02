class_name HudForm
extends BoxContainer
## One way to draw a value, with its word in front, or above it where the scene's root stands upright. Its scene
## has the nodes `Word`, `Status` and `Shown`. It knows nothing of what the value means. It changes its nodes in
## place.

signal open_asked(thing: Thing)
## A switch of the map was pressed.
signal switched(on: bool)

enum State { KNOWN, EMPTY, NOT_RECORDED }

var state: State = State.NOT_RECORDED
## Height is scarce, as in a narrow window: a long list then asks for fewer rows at least.
var tight: bool = false


func show_value(row: HudRows.Fact, values: FormValues, words: HudWords) -> void:
	values.row = row
	var word: Label = $Word
	word.text = told(row.word, row.word_since, values.value, words)
	word.visible = row.word != ""
	word.custom_minimum_size.x = word.get_theme_constant(&"column", word.theme_type_variation)
	state = _state_of(values)
	var status: Label = $Status
	status.visible = state != State.KNOWN
	($Shown as Control).visible = state == State.KNOWN
	# Said on the row as a whole and on what is drawn, which may take the mouse itself.
	tooltip_text = explained(row, values, words)
	($Shown as Control).tooltip_text = tooltip_text
	if state == State.KNOWN:
		_show_known(values, words)
		return
	var missing: bool = state == State.NOT_RECORDED
	status.theme_type_variation = &"missing" if missing else &"quiet"
	status.text = words.text(HudWords.NOT_RECORDED if missing else HudWords.EMPTY)


## What the mouse over a fact says: the sentence of its row with the exact numbers; nothing for a row without
## one and for a value that is not known or empty.
func explained(row: HudRows.Fact, values: FormValues, words: HudWords) -> String:
	if row.sentence == "" or _state_of(values) != State.KNOWN:
		return ""
	return told(row.sentence, row.sentence_since, values.value, words).format(
		{"value": _exact(values.value.data), "of": _exact(values.of.data)})


## The listed words of `key`, or of `since_key` for a value that counts from a tick; "" without a key.
static func told(key: String, since_key: String, value: FactValue, words: HudWords) -> String:
	if value.since != null and since_key != "":
		return words.text(since_key).format({"tick": value.since})
	return "" if key == "" else words.text(key)


static func _exact(data: Variant) -> String:
	if data is float and is_equal_approx(data, roundf(data)):
		return str(int(data))
	return str(data) if data is float or data is int else ""


## Another thing is shown from now on: forget what belonged to the one before.
func reset() -> void:
	pass


## The form stands at the end of its page: a long list then takes the height that is left.
func grow() -> void:
	pass


## How much higher the form would be with all it has to show.
func missing_height() -> float:
	return 0.0


## The values this form draws.
func _needed(values: FormValues) -> Array[FactValue]:
	return [values.value]


## All needed values are known and not empty.
func _show_known(_values: FormValues, _words: HudWords) -> void:
	pass


func _state_of(values: FormValues) -> State:
	var out: State = State.KNOWN
	for value: FactValue in _needed(values):
		if not value.is_known():
			return State.NOT_RECORDED
		if _is_empty(value.data):
			out = State.EMPTY
	return out


static func _is_empty(data: Variant) -> bool:
	if data == null:
		return true
	if data is String:
		return (data as String).is_empty()
	return data is Array and (data as Array).is_empty()


## A whole number without a point, any other with one place after it.
static func amount(value: float) -> String:
	return str(int(value)) if is_equal_approx(value, roundf(value)) else "%.1f" % value
