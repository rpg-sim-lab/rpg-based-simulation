extends "res://hud/forms/number_form.gd"
## A number that says how much something changed: a rise has a plus in front.


func _show_known(values: FormValues, words: HudWords) -> void:
	super(values, words)
	if values.value.number() > 0.0:
		($Shown as Label).text = "+" + ($Shown as Label).text
