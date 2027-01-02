class_name SharedState
extends RefCounted
## What map and HUD share about one source and neither owns: the opened things, the way back and the filters.
## Ask for a change; a signal tells when something did change. The clock is the source's.

signal opened_changed
signal filter_changed(name: String)
## A place is asked to be shown; whoever draws the map answers.
signal go_to_asked(tile: Vector2i)
## A step back moved the map before: this point, in tiles, is to stand in the middle again.
signal return_asked(middle: Vector2)

const SELECTABLE: Array[String] = [Thing.CREATURE, Thing.BUILDING]
## The filter that colours the map by which peoples live where; off when unset.
const PEOPLES: String = "peoples"
## The most steps of the way back.
const STEPS_KEPT: int = 100

## Where the middle of the map is now, in tiles; set by who draws the map, not set where there is none.
var map_middle: Callable = Callable()
## The id of the creature opened last, or null.
var last_creature: Variant = null

var _clock: PlayClock = null
var _opened: Array[Thing] = []
## [thing or null, tick, map middle or null] of what was left, the latest last.
var _back: Array[Array] = []
var _filters: Dictionary = {}


func _init(clock: PlayClock) -> void:
	_clock = clock


## A copy of the list of opened things.
func opened() -> Array[Thing]:
	return _opened.duplicate()


## The thing opened last, or null.
func shown() -> Thing:
	return null if _opened.is_empty() else _opened[-1]


## The opened creature or building, else null.
func map_selection() -> Thing:
	var thing: Thing = shown()
	return thing if thing != null and thing.kind in SELECTABLE else null


func open(thing: Thing) -> void:
	if thing.equals(shown()):
		return
	_leave()
	_show(thing)
	opened_changed.emit()


## Opens an event: pauses, goes to the tick it began and asks for its place, when it has one. What was left is
## remembered, also when nothing was open.
func open_event(event: Thing, began: int, place: Variant = null) -> void:
	var middle: Variant = map_middle.call() if place != null and map_middle.is_valid() else null
	if not event.equals(shown()) or _clock.tick != began:
		_remember(shown(), middle)
	_show(event)
	_clock.pause()
	_clock.jump(began)
	opened_changed.emit()
	if place != null:
		go_to(place)


func close() -> void:
	if _opened.is_empty():
		return
	_leave()
	_show(null)
	opened_changed.emit()


func can_go_back() -> bool:
	return not _back.is_empty()


## Shows what was left last, at the tick it was left, and the map where it was if that step had moved it.
func back() -> void:
	if _back.is_empty():
		return
	var entry: Array = _back.pop_back()
	_show(entry[0])
	_clock.jump(entry[1])
	opened_changed.emit()
	if entry[2] != null:
		return_asked.emit(entry[2])


## Asks the map to go to a place. It is a request, not state: nothing is kept and nothing opens.
func go_to(tile: Vector2i) -> void:
	go_to_asked.emit(tile)


func filter(name: String, unset: Variant = null) -> Variant:
	return _filters.get(name, unset)


func set_filter(name: String, value: Variant) -> void:
	if _filters.has(name) and typeof(_filters[name]) == typeof(value) and _filters[name] == value:
		return
	_filters[name] = value
	filter_changed.emit(name)


func _show(thing: Thing) -> void:
	_opened = []
	if thing == null:
		return
	_opened.append(thing)
	if thing.kind == Thing.CREATURE:
		last_creature = thing.id


func _leave() -> void:
	if shown() != null:
		_remember(shown(), null)


func _remember(thing: Thing, middle: Variant) -> void:
	_back.append([thing, _clock.tick, middle])
	if _back.size() > STEPS_KEPT:
		_back.pop_front()
