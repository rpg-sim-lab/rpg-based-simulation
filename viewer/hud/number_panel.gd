class_name NumberPanel
extends PanelContainer
## One figure of one thing, on a button that asks to open the thing. Which fact and which thing the places
## list says.

signal open_asked(thing: Thing)

var _thing: Thing = null


func show_number(thing: Thing, source: PanelSource, fact: HudRows.Fact, words: HudWords) -> void:
	_thing = thing
	var value: FactValue = source.value(thing, fact.value)
	var drawn: String = words.text(HudWords.NOT_RECORDED)
	if value.is_known():
		drawn = words.text(HudWords.EMPTY) if value.data == null else HudForm.amount(value.data)
	($Figure as Button).text = drawn if fact.word == "" else "%s: %s" % [words.text(fact.word), drawn]
	var over: bool = fact.sentence != "" and value.is_known() and value.data != null
	($Figure as Button).tooltip_text = words.text(fact.sentence).format({"value": drawn}) if over else ""


func _on_pressed() -> void:
	if _thing != null:
		open_asked.emit(_thing)
