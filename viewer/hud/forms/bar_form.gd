extends HudForm
## A value against its full length. A value that is no number counts as not recorded.


func _needed(values: FormValues) -> Array[FactValue]:
	return [values.value, values.of]


func _state_of(values: FormValues) -> State:
	var out: State = super(values)
	if out == State.KNOWN and (is_nan(values.value.number()) or is_nan(values.of.number())):
		return State.NOT_RECORDED
	return out


func _show_known(values: FormValues, _words: HudWords) -> void:
	var bar: ProgressBar = $Shown/Bar
	var full: float = values.of.number()
	# A bar needs a length above 0; with none it stays empty.
	bar.max_value = full if full > 0.0 else 1.0
	bar.value = values.value.number() if full > 0.0 else 0.0
	($Shown/Amount as Label).text = "%s / %s" % [amount(values.value.number()), amount(full)]
