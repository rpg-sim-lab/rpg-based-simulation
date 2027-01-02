class_name WorldPicture
extends RefCounted
## The world at one tick: every body and its fields, the marks of the tick and the static world.
## In a gap `is_gap` is true and there are no bodies; nothing is carried across.

var tick: int = 0
var is_gap: bool = false
var marks: Array = []
var static_world: StaticWorld = null

var _bodies: Dictionary = {}


func _init(at_tick: int, bodies: Dictionary, tick_marks: Array, world: StaticWorld, gap: bool = false) -> void:
	tick = at_tick
	_bodies = bodies
	# A copy: the record's list grows with a growing file, a picture does not change.
	marks = tick_marks.duplicate()
	marks.make_read_only()
	static_world = world
	is_gap = gap


func ids() -> Array:
	var out: Array = _bodies.keys()
	out.sort()
	return out


func has_body(id: int) -> bool:
	return _bodies.has(id)


## All recorded fields of a body, by name; empty when the body is not in the picture. Read-only.
func fields(id: int) -> Dictionary:
	return _bodies.get(id, {})


## id -> fields of every body. Read-only.
func bodies() -> Dictionary:
	return _bodies
