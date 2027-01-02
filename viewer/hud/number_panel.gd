class_name NumberPanel
extends PanelContainer
## One figure of one thing, on a button that asks to open the thing. Which fact, which thing and which of its pages
## the places list says. A small sign stands beside it while a switch of the map is on, and opens the same page.

signal page_asked(thing: Thing, page: String)

var _thing: Thing = null
var _page: String = ""


func show_number(thing: Thing, source: PanelSource, fact: HudRows.Fact, words: HudWords) -> void:
	_thing = thing
	var value: FactValue = source.value(thing, fact.value)
	var drawn: String = words.text(HudWords.NOT_RECORDED)
	if value.is_known():
		drawn = words.text(HudWords.EMPTY) if value.data == null else HudForm.amount(value.data)
	var figure: Button = $Line/Figure
	figure.text = drawn if fact.word == "" else "%s: %s" % [words.text(fact.word), drawn]
	var over: bool = fact.sentence != "" and value.is_known() and value.data != null
	figure.tooltip_text = words.text(fact.sentence).format({"value": drawn}) if over else ""


func show_sign(row: HudRows.Place, on: bool, words: HudWords) -> void:
	_page = row.page
	var sign_button: Button = $Line/Sign
	sign_button.visible = on
	if on:
		sign_button.text = words.text(row.sign_word)
		sign_button.tooltip_text = words.text(row.sign_over)


func _on_pressed() -> void:
	if _thing != null:
		page_asked.emit(_thing, _page)
