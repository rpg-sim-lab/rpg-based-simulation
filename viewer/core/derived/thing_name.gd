class_name ThingName
extends RefCounted
## What names a thing that has no name of its own: the raw kind of the record and the id. Who draws it finds the
## word for the kind.

var kind: String = ""
var number: int = 0


func _init(raw_kind: String, id: int) -> void:
	kind = raw_kind
	number = id
