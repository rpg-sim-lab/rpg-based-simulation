class_name Source
extends RefCounted
## ONE opened run: its record, its clock and what can be asked about it. Two sources know nothing of each other.

var record: RunRecord = null
var clock: PlayClock = null

var _shown: PictureBuilder = null
## For other ticks than the shown one, so that asking about them does not disturb playing.
var _asked: PictureBuilder = null


func _init(run: RunRecord) -> void:
	record = run
	clock = PlayClock.new(run)
	_shown = PictureBuilder.new(run)
	_asked = PictureBuilder.new(run)


## The picture of the clock's tick.
func picture() -> WorldPicture:
	return _shown.picture(clock.tick)


## What the record says of `name` about a thing at a tick. A field this code does not know is readable too.
func value(thing: Thing, name: String, tick: int) -> FactValue:
	match thing.kind:
		Thing.CREATURE:
			return _of_body(thing.id, name, tick)
		Thing.BUILDING:
			for building: Dictionary in record.static_world.buildings:
				if building.get("id") == thing.id:
					return _field(building, name)
		Thing.PEOPLE:
			if name == "name" and record.peoples.has(thing.id):
				return FactValue.known(record.peoples[thing.id])
	return FactValue.not_recorded()


## A field of the tick; else one of the body's own row, which holds for every tick.
func _of_body(id: int, name: String, tick: int) -> FactValue:
	var builder: PictureBuilder = _shown if tick == clock.tick else _asked
	var fields: Dictionary = builder.picture(tick).fields(id)
	return _field(fields if fields.has(name) else record.body_facts(id), name)


static func _field(fields: Dictionary, name: String) -> FactValue:
	return FactValue.known(fields[name]) if fields.has(name) else FactValue.not_recorded()
