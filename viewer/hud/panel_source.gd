class_name PanelSource
extends RefCounted
## What a panel is given to ask: the values of one run at its shown tick.

var _run: Source = null


func _init(run: Source = null) -> void:
	_run = run


func value(thing: Thing, name: String) -> FactValue:
	return FactValue.not_recorded() if _run == null else _run.value(thing, name, _run.clock.tick)
