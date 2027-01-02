extends HudForm
## A number's course over time. Data that is no course counts as not recorded.


func _state_of(values: FormValues) -> State:
	var out: State = super(values)
	return State.NOT_RECORDED if out == State.KNOWN and not values.value.data is NumberLine else out


func _show_known(values: FormValues, _words: HudWords) -> void:
	($Shown as LineGraph).show_line(values.value.data, values.until)
