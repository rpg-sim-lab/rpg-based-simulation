class_name Thing
extends RefCounted
## Something that can be opened: a pair (kind, id), unique within one run.

const CREATURE: String = "creature"
const EVENT: String = "event"
const PEOPLE: String = "people"
const WORLD: String = "world"
const BUILDING: String = "building"

var kind: String:
	get:
		return _kind
## A whole number, or a name where the record names things so (a people).
var id: Variant:
	get:
		return _id

var _kind: String = ""
var _id: Variant = null


func _init(thing_kind: String, thing_id: Variant) -> void:
	_kind = thing_kind
	_id = thing_id


func equals(other: Thing) -> bool:
	return other != null and other.kind == kind and typeof(other.id) == typeof(id) and other.id == id
