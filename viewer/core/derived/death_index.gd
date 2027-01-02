class_name DeathIndex
extends RefCounted
## The death marks of one record by body, so that a death is not searched for again with every asked value. Built
## at the first asking; of a growing record only the new marks are added.

var _record: RunRecord = null
## body id -> [tick, mark] of each of its death marks
var _of_body: Dictionary = {}
## tick -> how many of its marks have been looked at
var _taken: Dictionary = {}
var _revision: int = -1


func _init(record: RunRecord) -> void:
	_record = record


## The latest death of a body at or before `until`, null with none.
func last(id: int, until: int) -> Death:
	_take()
	var found: Array = []
	for entry: Array in _of_body.get(id, []):
		if entry[0] <= until and (found.is_empty() or entry[0] >= found[0]):
			found = entry
	return null if found.is_empty() else Deaths.death_of(_record, found[0], found[1])


func _take() -> void:
	if _revision == _record.revision:
		return
	_revision = _record.revision
	for tick: int in _record.mark_ticks():
		var marks: Array = _record.marks_at(tick)
		for index: int in range(_taken.get(tick, 0), marks.size()):
			var mark: Dictionary = marks[index]
			if str(mark.get("kind")) == "death":
				_of_body.get_or_add(mark.get("body"), []).append([tick, mark])
		_taken[tick] = marks.size()
