extends HudForm
## A line across the page that says once what the facts below it are about. It draws no value: its fact's value only
## tells from which tick it is counted.


func _state_of(_values: FormValues) -> State:
	return State.KNOWN
