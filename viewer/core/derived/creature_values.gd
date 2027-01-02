class_name CreatureValues
extends RefCounted
## Who a creature is, what it wants and how it died, and who is alive. A value the record lacks is not recorded;
## one it says is empty is known null. Nothing after the asked tick is told.

const NAMES: Array[String] = [
	"name", "role", "goal_kind", "goal_whom", "people_thing", "death_cause", "death_killer", "death_tick"]

var _record: RunRecord = null
var _deaths: DeathIndex = null
## For the fields a dead body had on its death tick.
var _at_death: PictureBuilder = null
## body id -> [death tick, its fields then]
var _last_fields: Dictionary = {}
var _living: Array[Thing] = []
var _living_ids: Array = []
## building id -> [body ids, the same as things]
var _inside: Dictionary = {}


func _init(record: RunRecord, deaths: DeathIndex) -> void:
	_record = record
	_deaths = deaths
	_at_death = PictureBuilder.new(record)


## The death of a body that is dead at the tick of `picture`, else null.
func death(id: int, picture: WorldPicture) -> Death:
	if picture.has_body(id) and not PictureBuilder.is_dead(picture.fields(id)):
		return null
	return _deaths.last(id, picture.tick)


## The fields of a body at the tick of `picture`; of a dead one that has no rows any more, those of its death.
func fields(id: int, picture: WorldPicture) -> Dictionary:
	if picture.has_body(id):
		return picture.fields(id)
	var dead: Death = _deaths.last(id, picture.tick)
	if dead == null:
		return {}
	var kept: Array = _last_fields.get(id, [])
	if not kept.is_empty() and kept[0] == dead.tick:
		return kept[1]
	var out: Dictionary = _at_death.picture(dead.tick).fields(id)
	# Rows of the tick may still arrive.
	if not out.is_empty():
		_last_fields[id] = [dead.tick, out]
	return out


func of(id: int, name: String, picture: WorldPicture, ticks_per_day: int) -> FactValue:
	match name:
		"name":
			var facts: Dictionary = _record.body_facts(id)
			if facts.get("kind") is String:
				return FactValue.known(ThingName.new(facts["kind"], id))
		"role":
			var facts: Dictionary = _record.body_facts(id)
			if facts.has("occupation"):
				return FactValue.known(facts["occupation"])
		"goal_kind":
			return _goal(id, picture, "project_kind")
		"goal_whom":
			var target: FactValue = _goal(id, picture, "target_body")
			return target if target.data == null else FactValue.known(Thing.new(Thing.CREATURE, int(target.data)))
		"people_thing":
			var known: Dictionary = fields(id, picture)
			if known.has("faction_id"):
				var people: Variant = known["faction_id"]
				var none: bool = not people is String or (people as String).is_empty()
				return FactValue.known(null if none else Thing.new(Thing.PEOPLE, people))
		"death_cause", "death_killer", "death_tick":
			return _of_death(id, name, picture, ticks_per_day)
	return FactValue.not_recorded()


## Who is alive, by kind and then id. The same list is given again as long as nobody came or went.
func living(picture: WorldPicture) -> FactValue:
	if picture.is_gap:
		return FactValue.not_recorded()
	var found: Array = []
	for id: int in picture.bodies():
		if not PictureBuilder.is_dead(picture.fields(id)):
			found.append([str(_record.body_facts(id).get("kind", "")), id])
	found.sort()
	var ids: Array = found.map(func(entry: Array) -> int: return entry[1])
	if ids != _living_ids:
		_living_ids = ids
		_living = []
		for id: int in ids:
			_living.append(Thing.new(Thing.CREATURE, id))
	return FactValue.known(_living)


## The living bodies lodged in a building at the picture's tick, by kind then id. The same list again while
## nobody came or went.
func inside(building: Variant, picture: WorldPicture) -> FactValue:
	if picture.is_gap:
		return FactValue.not_recorded()
	var found: Array = []
	for id: int in picture.bodies():
		var fields: Dictionary = picture.fields(id)
		if fields.get("lodged_in") == building and not PictureBuilder.is_dead(fields):
			found.append([str(_record.body_facts(id).get("kind", "")), id])
	found.sort()
	var ids: Array = found.map(func(entry: Array) -> int: return entry[1])
	var held: Array = _inside.get(building, [])
	if held.is_empty() or held[0] != ids:
		var things: Array[Thing] = []
		for id: int in ids:
			things.append(Thing.new(Thing.CREATURE, id))
		held = [ids, things]
		_inside[building] = held
	return FactValue.known(held[1])


## A dead body wants nothing.
func _goal(id: int, picture: WorldPicture, part: String) -> FactValue:
	if death(id, picture) != null:
		return FactValue.known(null)
	var known: Dictionary = picture.fields(id)
	if not known.has("goal"):
		return FactValue.not_recorded()
	var goal: Variant = known["goal"]
	return FactValue.known((goal as Dictionary).get(part) if goal is Dictionary else null)


## A living body has no death values. How it died is the hazard where the mark names one, else the cause.
func _of_death(id: int, name: String, picture: WorldPicture, ticks_per_day: int) -> FactValue:
	var dead: Death = death(id, picture)
	if dead == null:
		var alive: bool = picture.has_body(id) and not PictureBuilder.is_dead(picture.fields(id))
		return FactValue.known(null) if alive else FactValue.not_recorded()
	match name:
		"death_tick":
			return FactValue.known(DayTick.new(dead.tick, ticks_per_day))
		"death_killer":
			if not dead.killer.is_known() or dead.killer.data == null:
				return dead.killer
			return FactValue.known(Thing.new(Thing.CREATURE, int(dead.killer.data)))
	var hazard: Variant = dead.hazard.data
	return dead.hazard if hazard is String and not (hazard as String).is_empty() else dead.cause
