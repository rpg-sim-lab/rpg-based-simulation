class_name WorkedOut
extends RefCounted
## The named values of one record that must be worked out. Source asks here; nobody else does.

var creatures: CreatureValues = null

var _record: RunRecord = null
var _deaths: DeathIndex = null
## The moments of the body asked last: a timeline is asked for again on every tick.
var _moments: Array[Moment] = []
var _moments_of: Vector2i = Vector2i(-1, -1)


func _init(record: RunRecord) -> void:
	_record = record
	_deaths = DeathIndex.new(record)
	creatures = CreatureValues.new(record, _deaths)


func of_body(id: int, name: String, tick: int, picture: WorldPicture) -> FactValue:
	match name:
		"death":
			return _death(id, tick, picture)
		"kills":
			return _list(Deaths.of(_record, tick).filter(
				func(d: Death) -> bool: return d.killer.is_known() and d.killer.data == id), tick)
		"fights":
			return _list(Fights.of(_record, tick).filter(func(f: Fight) -> bool: return id in f.pair), tick)
		"heading":
			if _record.body_facts(id).is_empty():
				return FactValue.not_recorded()
			return FactValue.known(Timeline.heading(_record, id))
		"timeline":
			var lines: Array[Dictionary] = Timeline.lines(_record, _moments_for(id), tick)
			return FactValue.not_recorded() if lines.is_empty() else FactValue.known(lines)
	return FactValue.not_recorded()


func of_world(name: String, tick: int) -> FactValue:
	match name:
		"deaths":
			return _list(Deaths.of(_record, tick), tick)
		"fights":
			return _list(Fights.of(_record, tick), tick)
	return FactValue.not_recorded()


## A found death; known null for a body that is there and alive; else not recorded.
func _death(id: int, tick: int, picture: WorldPicture) -> FactValue:
	var found: Death = _deaths.last(id, tick)
	if found != null:
		return FactValue.known(found)
	if picture.has_body(id) and not PictureBuilder.is_dead(picture.fields(id)):
		return FactValue.known(null)
	return FactValue.not_recorded()


## What was recorded is known. "None" is not, when a gap may have held one.
func _list(found: Array, tick: int) -> FactValue:
	if found.is_empty():
		for gap: Vector2i in _record.gaps():
			if gap.x <= tick:
				return FactValue.not_recorded()
	return FactValue.known(found)


func _moments_for(id: int) -> Array[Moment]:
	var asked: Vector2i = Vector2i(id, _record.revision)
	if asked != _moments_of:
		_moments = Moments.of(_record, id)
		_moments_of = asked
	return _moments
