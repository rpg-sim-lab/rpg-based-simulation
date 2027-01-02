class_name DayTick
extends RefCounted
## A moment as it is told: the day, counted from 1, and the tick.

var day: int = 1
var tick: int = 0


func _init(at: int, ticks_per_day: int) -> void:
	tick = at
	day = at / ticks_per_day + 1
