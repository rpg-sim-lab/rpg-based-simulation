class_name Source
extends RefCounted
## ONE opened run: its record, its clock and what can be asked about it. Two sources know nothing of each other.
## Real time is handed in here (`advance`), not to the clock, so that finished actions are shown.

## What the clock shows may be different: map and HUD draw again.
signal picture_changed

## The setting: ticks in a day, for a record whose header does not say.
const TICKS_PER_DAY: int = 2400
## A long frame at high speed is not looked through further back than this for finished actions.
const FOLLOWED_TICKS: int = 200
## While playing, the rows of so many ticks to come are read on a worker thread.
const AHEAD_TICKS: int = 32

var record: RunRecord = null
var clock: PlayClock = null
var action_shown: ActionShown = ActionShown.new()
var ticks_per_day: int = TICKS_PER_DAY
var events: Events = null
## The rules of the weight of an event, as `Events.weight` takes them; set by who makes the source.
var event_rules: Dictionary = {}

## The events last given as things, and [tick, revision, body or -1] of them.
var _event_things: Array[Thing] = []
var _event_things_of: Vector3i = Vector3i(-1, -1, -1)
var _shown: PictureBuilder = null
## For other ticks than the shown one and the one before it, so that asking about them does not disturb playing.
var _asked: PictureBuilder = null
var _worked_out: WorkedOut = null
var _peoples: PeoplesValues = null
var _tick: int = 0
var _stamp: int = 0
var _advancing: bool = false
var _told: bool = false
## Something stopped being shown during this advance.
var _stopped: bool = false


func _init(run: RunRecord) -> void:
	record = run
	clock = PlayClock.new(run)
	_shown = PictureBuilder.new(run)
	_asked = PictureBuilder.new(run)
	_worked_out = WorkedOut.new(run)
	events = Events.new(run)
	_peoples = PeoplesValues.new(run, events)
	if run.ticks_per_day > 0:
		ticks_per_day = run.ticks_per_day
	_tick = clock.tick
	_stamp = run.stamp(_tick)
	clock.tick_changed.connect(_on_tick_changed)
	clock.playing_changed.connect(_on_playing_changed)
	run.grew.connect(_on_grew)


func advance(seconds: float) -> void:
	_advancing = true
	_told = false
	_stopped = action_shown.age(seconds)
	clock.advance(seconds)
	_advancing = false
	if _stopped and not _told:
		_tell()


## The picture of the clock's tick.
func picture() -> WorldPicture:
	return _shown.picture(clock.tick)


## The picture of the tick before the clock's, for what is asked of every body at once.
func picture_before() -> WorldPicture:
	return _picture_of(clock.tick - 1)


## What the record says of `name` about a thing at a tick. A field this code does not know is readable too.
func value(thing: Thing, name: String, tick: int) -> FactValue:
	match thing.kind:
		Thing.CREATURE:
			if name == "events":
				return _events(thing.id, tick)
			return _of_body(thing.id, name, tick)
		Thing.EVENT:
			return _of_event(str(thing.id), name, tick)
		Thing.BUILDING:
			if name == "inside":
				return _worked_out.creatures.inside(thing.id, _picture_of(tick))
			for building: Dictionary in record.static_world.buildings:
				if building.get("id") == thing.id:
					return _field(building, name)
		Thing.PEOPLE:
			if name == "name" and record.peoples.has(thing.id):
				return FactValue.known(record.peoples[thing.id])
			if name == "members":
				return _peoples.members(thing.id, _picture_of(tick))
			if name in PeoplesValues.OF_PEOPLE:
				return _peoples.of_people(thing.id, name, tick, ticks_per_day)
			return _numbers(name, tick, thing.id)
		Thing.WORLD:
			if name in PeoplesValues.OF_WORLD:
				return _peoples.of_world(name, tick, ticks_per_day)
			if name in ["alive", "alive_change"]:
				return _numbers(name, tick, "")
			if name == "events":
				return _events(-1, tick)
			if name == "living":
				return _worked_out.creatures.living(_picture_of(tick))
			return _worked_out.of_world(name, tick)
	return FactValue.not_recorded()


## A worked-out value, else a field of the tick, else one of the body's own row, which holds for every tick.
## `action_shown` is of the clock's tick only.
func _of_body(id: int, name: String, tick: int) -> FactValue:
	if name == "action_shown":
		return action_shown.shown(picture(), id) if tick == clock.tick else FactValue.not_recorded()
	var at: WorldPicture = _picture_of(tick)
	if name in ["death", "kills", "fights", "heading", "timeline"]:
		return _worked_out.of_body(id, name, tick, at)
	if name in CreatureValues.NAMES:
		return _worked_out.creatures.of(id, name, at, ticks_per_day)
	var fields: Dictionary = _worked_out.creatures.fields(id, at)
	return _field(fields if fields.has(name) else record.body_facts(id), name)


## The number alive, of one people or of all, and its change over the day before.
func _numbers(name: String, tick: int, people: String) -> FactValue:
	if name == "alive":
		return record.tally.alive(record, tick, people)
	if name == "alive_change" and tick - ticks_per_day >= record.first_tick():
		var now: FactValue = record.tally.alive(record, tick, people)
		return Changes.difference(now, record.tally.alive(record, tick - ticks_per_day, people))
	return FactValue.not_recorded()


## The event `by` places after the one opened (before it when negative), of the creature `body` when it takes
## part, else of the world, as known at `tick`; null at the ends.
func event_beside(thing: Thing, by: int, body: Variant, tick: int) -> Thing:
	var found: WorldEvent = events.beside(str(thing.id), by, body, tick)
	return null if found == null else Thing.new(Thing.EVENT, found.id)


## [the tick an event began, its place as a tile or null] as known at `tick`; empty for an unknown one.
func event_moment(thing: Thing, tick: int) -> Array:
	var event: WorldEvent = events.find(str(thing.id), tick)
	return [] if event == null else [event.tick, place_of(thing, tick)]


## The tile of a creature at `tick`, of a building, or of an event as known at `tick`; null where not recorded.
func place_of(thing: Thing, tick: int) -> Variant:
	var at: FactValue = FactValue.not_recorded()
	match thing.kind:
		Thing.EVENT:
			at = value(thing, "place", tick)
		Thing.CREATURE:
			at = BodyTrack.position_at(record, thing.id, tick)
		Thing.BUILDING:
			at = value(thing, "position", tick)
	return Vector2i(int(at.data[0]), int(at.data[1])) if at.data is Array else null


## The events up to a tick as things, of one body or of the world with `body` -1.
func _events(body: int, tick: int) -> FactValue:
	var asked: Vector3i = Vector3i(tick, record.revision, body)
	if asked != _event_things_of:
		_event_things = _things_of(events.at(tick) if body < 0 else events.of_body(body, tick))
		_event_things_of = asked
	return FactValue.known(_event_things)


func _of_event(id: String, name: String, tick: int) -> FactValue:
	var event: WorldEvent = events.find(id, tick)
	if event == null:
		return FactValue.not_recorded()
	match name:
		"event_kind":
			return FactValue.known(event.kind)
		"who":
			if not event.who_recorded:
				return FactValue.not_recorded()
			var of: String = Thing.PEOPLE if event.kind == WorldEvent.PEOPLE_GONE else Thing.CREATURE
			return FactValue.known(null if event.who == null else Thing.new(of, event.who))
		"whom":
			return FactValue.known(null if event.whom == null else Thing.new(Thing.CREATURE, event.whom))
		"bodies":
			return FactValue.known(event.bodies.map(func(body: int) -> Thing: return Thing.new(Thing.CREATURE, body)))
		"began":
			return FactValue.known(DayTick.new(event.tick, ticks_per_day))
		"place":
			return BodyTrack.position_at(record, event.placed_by, event.known_to)
		"cause":
			return FactValue.not_recorded() if event.cause == null else event.cause
		"blows":
			return FactValue.not_recorded() if event.blows.is_empty() else FactValue.known(event.blows.size())
		"damage":
			return FactValue.not_recorded() if event.blows.is_empty() else FactValue.known(event.damage)
		"level":
			return FactValue.known(event.level) if event.kind == WorldEvent.LEVEL_UP else FactValue.not_recorded()
		"led_to":
			return FactValue.known(_things_of(events.led_to(event, tick, ticks_per_day)))
		"weight":
			return FactValue.known(Events.weight(record, event, event_rules))
	return FactValue.not_recorded()


static func _things_of(list: Array[WorldEvent]) -> Array[Thing]:
	var out: Array[Thing] = []
	for event: WorldEvent in list:
		out.append(Thing.new(Thing.EVENT, event.id))
	return out


func _picture_of(tick: int) -> WorldPicture:
	if tick == clock.tick:
		return picture()
	if tick == clock.tick - 1:
		# The map asks for the tick before: it is passed on the way to the shown one.
		picture()
		var passed: WorldPicture = _shown.kept(tick)
		if passed != null:
			return passed
	return _asked.picture(tick)


func _on_tick_changed(tick: int) -> void:
	# Only playing forward carries finished actions; a jump and a step give exactly the tick.
	if _advancing and clock.playing and tick > _tick:
		# One walk: it follows the actions and leaves the shown picture and the one before it built.
		_shown.follow(maxi(_tick, tick - FOLLOWED_TICKS), tick, ActionShown.FIELD, action_shown.follow)
		# The HUD also asks for the same time a day before.
		record.read_ahead([tick + 1, tick + 1 - ticks_per_day], AHEAD_TICKS)
	else:
		action_shown.clear()
	_tick = tick
	_tell()


func _on_playing_changed(playing: bool) -> void:
	if playing or not action_shown.clear():
		return
	# A clock that pauses at its end while advancing may still change the tick: tell once, after it.
	if _advancing:
		_stopped = true
	else:
		_tell()


## Rows and marks of the shown tick arrived; those of other ticks tell nothing.
func _on_grew() -> void:
	if record.stamp(clock.tick) != _stamp:
		_tell()


func _tell() -> void:
	_stamp = record.stamp(clock.tick)
	_told = true
	picture_changed.emit()


static func _field(fields: Dictionary, name: String) -> FactValue:
	return FactValue.known(fields[name]) if fields.has(name) else FactValue.not_recorded()
