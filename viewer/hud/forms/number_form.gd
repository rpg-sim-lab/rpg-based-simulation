extends HudForm
## A number; none at all is said quietly and not left out.


func _show_known(values: FormValues, words: HudWords) -> void:
	var number: float = values.value.number()
	var label: Label = $Shown
	label.theme_type_variation = &"quiet" if number == 0.0 else &"value"
	label.text = words.text(str(values.value.data)) if is_nan(number) else amount(number)
