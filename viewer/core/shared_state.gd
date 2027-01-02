class_name SharedState
extends RefCounted
## What map and HUD share about one source and neither owns: the opened things, the way back and the filters.
## Ask for a change; a signal tells when something did change. The clock is the source's.

signal opened_changed
signal filter_changed(name: String)
## A place is asked to be shown; whoever draws the map answers.
signal go_to_asked(tile: Vector2i)

const SELECTABLE: Array[String] = [Thing.CREATURE, Thing.BUILDING]
## The filter that colours the map by which peoples live where; off when unset.
const PEOPLES: String = "peoples"

var _clock: PlayClock = null
var _opened: Array[Thing] = []
## [thing, tick] of what was left, the latest last.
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
	_opened = [thing]
	opened_changed.emit()


func close() -> void:
	if _opened.is_empty():
		return
	_leave()
	_opened = []
	opened_changed.emit()


## Opens what was left last, at the tick it was left.
func back() -> void:
	if _back.is_empty():
		return
	var entry: Array = _back.pop_back()
	var thing: Thing = entry[0]
	_opened = [thing]
	_clock.jump(entry[1])
	opened_changed.emit()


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


func _leave() -> void:
	if shown() != null:
		_back.append([shown(), _clock.tick])
