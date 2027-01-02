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

var _shown: PictureBuilder = null
## For other ticks than the shown one and the one before it, so that asking about them does not disturb playing.
var _asked: PictureBuilder = null
var _worked_out: WorkedOut = null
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
			return _of_body(thing.id, name, tick)
		Thing.BUILDING:
			for building: Dictionary in record.static_world.buildings:
				if building.get("id") == thing.id:
					return _field(building, name)
		Thing.PEOPLE:
			if name == "name" and record.peoples.has(thing.id):
				return FactValue.known(record.peoples[thing.id])
			return _numbers(name, tick, thing.id)
		Thing.WORLD:
			if name in ["alive", "alive_change"]:
				return _numbers(name, tick, "")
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
		return Changes.alive(_picture_of(tick), people)
	if name == "alive_change" and tick - ticks_per_day >= record.first_tick():
		var now: FactValue = Changes.alive(_picture_of(tick), people)
		return Changes.difference(now, Changes.alive(_picture_of(tick - ticks_per_day), people))
	return FactValue.not_recorded()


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
