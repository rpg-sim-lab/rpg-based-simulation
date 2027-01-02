class_name PanelSource
extends RefCounted
## What a panel is given to ask: the values of one run at its shown tick. Events are told as known at the newest
## tick watched, so that an opened one does not fall apart when one goes back, and nothing is given away.

var _run: Source = null


func _init(run: Source = null) -> void:
	_run = run


func value(thing: Thing, name: String) -> FactValue:
	if _run == null:
		return FactValue.not_recorded()
	return _run.value(thing, name, _run.clock.watched_until if thing.kind == Thing.EVENT else _run.clock.tick)


## What was watched happening, in order; not to be changed.
func events() -> Array[WorldEvent]:
	var none: Array[WorldEvent] = []
	return none if _run == null else _run.events.at(_run.clock.watched_until)


func weight(event: WorldEvent) -> String:
	return Events.weight(_run.record, event, _run.event_rules)


func shown_tick() -> int:
	return 0 if _run == null else _run.clock.tick


## The last tick of the time bar.
func end_tick() -> int:
	return 0 if _run == null else _run.clock.now()


func moment(at: int) -> DayTick:
	return DayTick.new(at, Source.TICKS_PER_DAY if _run == null else _run.ticks_per_day)


## The event before (`by` -1) or after (`by` 1) an opened one, of `body` when it takes part; null at the ends.
func beside(event: Thing, by: int, body: Variant) -> Thing:
	return null if _run == null else _run.event_beside(event, by, body, _run.clock.watched_until)


## The tile the map can be asked to show for a thing, or null.
func place(thing: Thing) -> Variant:
	if _run == null:
		return null
	return _run.place_of(thing, _run.clock.watched_until if thing.kind == Thing.EVENT else _run.clock.tick)


## As `Source.event_moment`, of what was watched.
func event_moment(event: Thing) -> Array:
	return [] if _run == null else _run.event_moment(event, _run.clock.watched_until)
