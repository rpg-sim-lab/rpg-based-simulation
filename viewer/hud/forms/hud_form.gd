class_name HudForm
extends HBoxContainer
## One way to draw a value, with its word in front. Its scene has the nodes `Word`, `Status` and `Shown`.
## It knows nothing of what the value means. It changes its nodes in place.

signal open_asked(thing: Thing)

enum State { KNOWN, EMPTY, NOT_RECORDED }

var state: State = State.NOT_RECORDED


func show_value(row: HudRows.Fact, values: FormValues, words: HudWords) -> void:
	var word: Label = $Word
	word.text = "" if row.word == "" else words.text(row.word)
	word.visible = row.word != ""
	word.custom_minimum_size.x = word.get_theme_constant(&"column", word.theme_type_variation)
	state = _state_of(values)
	var status: Label = $Status
	status.visible = state != State.KNOWN
	($Shown as Control).visible = state == State.KNOWN
	if state == State.KNOWN:
		_show_known(values, words)
		return
	var missing: bool = state == State.NOT_RECORDED
	status.theme_type_variation = &"missing" if missing else &"quiet"
	status.text = words.text(HudWords.NOT_RECORDED if missing else HudWords.EMPTY)


## Another thing is shown from now on: forget what belonged to the one before.
func reset() -> void:
	pass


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
