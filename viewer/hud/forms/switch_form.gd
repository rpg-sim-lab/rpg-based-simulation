extends HudForm
## A switch of the map: on or off. It shows what it is given and asks to be changed.


func _show_known(values: FormValues, words: HudWords) -> void:
	var button: CheckButton = $Shown
	button.text = "" if values.row.label == "" else words.text(values.row.label)
	button.set_pressed_no_signal(values.value.data == true)


func _on_toggled(on: bool) -> void:
	switched.emit(on)
