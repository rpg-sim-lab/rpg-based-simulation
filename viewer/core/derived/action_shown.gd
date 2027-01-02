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


## The clock played one tick on, as `PictureBuilder.follow` tells it: `was` is id -> the action before it of
## the bodies with a row on it that had one, the only ones whose action can have ended; `now` is every body at it.
func follow(gap: bool, was: Dictionary, now: Dictionary) -> void:
	if gap:
		_over.clear()
		return
	# A new action and the body's death replace the finished one.
	for id: int in _over.keys():
		if not now.has(id) or not _is_idle(now[id]):
			_over.erase(id)
	if keep_seconds <= 0.0:
		return
	for id: int in was:
		if now.has(id) and _is_idle(now[id]):
			_over[id] = [was[id], keep_seconds]


## Alive and doing nothing.
static func _is_idle(fields: Dictionary) -> bool:
	return not PictureBuilder.is_dead(fields) and fields.get(FIELD) == null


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
