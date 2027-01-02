extends HudForm
## A name one can open. Data that is no thing is shown as its word and cannot be pressed.

var _thing: Thing = null


func _show_known(values: FormValues, words: HudWords) -> void:
	var button: Button = $Shown
	_thing = values.value.data as Thing
	button.disabled = _thing == null
	button.text = words.text(str(values.value.data)) if _thing == null else str(values.name_of.call(_thing))


func _on_pressed() -> void:
	if _thing != null:
		open_asked.emit(_thing)
