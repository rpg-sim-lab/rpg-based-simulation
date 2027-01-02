extends HudForm


func _show_known(values: FormValues, words: HudWords) -> void:
	($Shown as Label).text = words.text(str(values.value.data))
