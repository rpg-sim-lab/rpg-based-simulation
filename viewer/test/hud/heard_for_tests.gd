extends Node
## Notes the presses that reach no panel.

var events: Array[InputEvent] = []


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		events.append(event)
