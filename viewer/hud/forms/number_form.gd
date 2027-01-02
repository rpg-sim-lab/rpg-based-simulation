extends HudForm


func _show_known(values: FormValues, words: HudWords) -> void:
	var number: float = values.value.number()
	($Shown as Label).text = words.text(str(values.value.data)) if is_nan(number) else amount(number)
