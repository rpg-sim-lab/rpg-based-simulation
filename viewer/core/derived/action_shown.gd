class_name ActionShown
extends RefCounted
## What is shown as the action of a body: the running one of the shown tick, or one that ended while the
## clock played, for a short real time and marked as over. No action name is known here.

## The body field that holds the running action, an object of the record; null when the body does nothing.
const FIELD: String = "action"

## The setting: real seconds a finished action stays visible while the clock plays.
var keep_seconds: float = 0.5

## body id -> [action, seconds left]
var _over: Dictionary = {}


## The clock played from the tick of `before` to the next one, that of `after`.
func follow(before: WorldPicture, after: WorldPicture) -> void:
	if after.is_gap:
		_over.clear()
		return
	for id: int in _over.keys():
		if not after.has_body(id):
			_over.erase(id)
	for id: int in after.ids():
		var fields: Dictionary = after.fields(id)
		var was: Variant = before.fields(id).get(FIELD)
		# A new action and the body's death replace the finished one.
		if PictureBuilder.is_dead(fields) or fields.get(FIELD) != null:
			_over.erase(id)
		elif was != null and keep_seconds > 0.0:
			_over[id] = [was, keep_seconds]


## Real time passes; true when something stopped being shown.
func age(seconds: float) -> bool:
	var stopped: bool = false
	for id: int in _over.keys():
		_over[id][1] -= seconds
		if _over[id][1] <= 0.0:
			_over.erase(id)
			stopped = true
	return stopped


## Forgets the finished actions; true when there were any.
func clear() -> bool:
	var had: bool = not _over.is_empty()
	_over.clear()
	return had


## Known {action, over} or known null for no action; not recorded in a gap, for a body that is not there
## and for a record without the field.
func shown(picture: WorldPicture, id: int) -> FactValue:
	if not picture.has_body(id):
		return FactValue.not_recorded()
	var fields: Dictionary = picture.fields(id)
	if PictureBuilder.is_dead(fields):
		return FactValue.known(null)
	if fields.get(FIELD) != null:
		return FactValue.known({"action": fields[FIELD], "over": false})
	if _over.has(id):
		return FactValue.known({"action": _over[id][0], "over": true})
	return FactValue.known(null) if fields.has(FIELD) else FactValue.not_recorded()
