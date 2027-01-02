class_name TimeBar
extends PanelContainer
## Play and pause, step, speed, a slider over the recorded ticks with the gaps and what was watched happening
## marked, day and tick, now. It shows the clock and asks it, as the keys do. Nothing ahead of the newest tick
## watched is marked.

var _source: Source = null
var _asks: PanelSource = null
var _lists: HudLists = null
var _words: HudWords = null
var _held: bool = false
var _syncing: bool = false
## The revision of the record and the newest tick watched the marks were last drawn for.
var _drawn_revision: int = -1
var _drawn_until: int = -1


func setup(source: Source, lists: HudLists) -> void:
	_source = source
	_asks = PanelSource.new(source)
	_lists = lists
	_words = lists.words
	for part: Array in [["Back", "step_back"], ["Forward", "step_forward"], ["Slower", "slower"],
			["Faster", "faster"], ["Now", "go_now"]]:
		(_node(part[0]) as Button).text = _words.text(part[1])


static func toggle(clock: PlayClock) -> void:
	if clock.playing:
		clock.pause()
	else:
		clock.play()


## One step of the list of speeds up (1) or down (-1).
static func change_speed(clock: PlayClock, by: int) -> void:
	var index: int = PlayClock.SPEEDS.find(clock.speed) + by
	clock.set_speed(PlayClock.SPEEDS[clampi(index, 0, PlayClock.SPEEDS.size() - 1)])


## Puts on the bar what the clock and the record say now.
func sync() -> void:
	var clock: PlayClock = _source.clock
	(_node("Play") as Button).text = _words.text("pause" if clock.playing else "play")
	(_node("Speed") as Label).text = _words.text("speed").format({"speed": clock.speed})
	var day: int = clock.tick / _source.ticks_per_day + 1
	(_node("When") as Label).text = _words.text("day_tick").format({"day": day, "tick": clock.tick})
	var track: HSlider = _node("Track")
	_syncing = true
	# While it is held the slider stays under the hand.
	if not _held:
		track.max_value = clock.now()
		track.min_value = _source.record.first_tick()
		track.set_value_no_signal(clock.tick)
	_syncing = false
	if _drawn_revision != _source.record.revision or _drawn_until != clock.watched_until:
		_drawn_revision = _source.record.revision
		_drawn_until = clock.watched_until
		(_node("Track/Gaps") as Control).queue_redraw()


## Where on the slider the gaps of the record lie.
func gap_marks() -> Array[Rect2]:
	var out: Array[Rect2] = []
	var height: float = (_node("Track") as Control).size.y
	for gap: Vector2i in _source.record.gaps():
		var from: float = _x_of(gap.x)
		out.append(Rect2(from, 0.0, maxf(2.0, _x_of(gap.y + 1) - from), height))
	return out


## What is marked of what was watched: {tick, weight, at: its place on the slider}. Every big event, and an
## event of normal weight whose row of the list asks for it.
func event_marks() -> Array[Dictionary]:
	var out: Array[Dictionary] = []
	var wide: float = get_theme_constant(&"mark_width", &"bar_panel")
	var high: float = get_theme_constant(&"mark_height", &"bar_panel")
	for event: WorldEvent in _asks.events():
		var row: HudRows.Event = _lists.events.get(event.kind)
		var weight: String = _asks.weight(event)
		if weight != Events.WEIGHT_BIG and (weight != Events.WEIGHT_NORMAL or row == null or not row.on_time_bar):
			continue
		var at: Rect2 = Rect2(_x_of(event.tick) - wide / 2.0, 0.0, wide, high)
		out.append({"tick": event.tick, "weight": weight, "at": at})
	return out


## The middle of the grabber at `tick`: it runs from half its width to the same before the end.
func _x_of(tick: int) -> float:
	var track: HSlider = _node("Track")
	var first: int = _source.record.first_tick()
	var grab: float = track.get_theme_icon(&"grabber").get_width()
	return grab / 2.0 + (track.size.x - grab) * (tick - first) / maxf(1.0, _source.clock.now() - first)


func _node(path: String) -> Node:
	return $Row.get_node(path)


func _notification(what: int) -> void:
	if what == NOTIFICATION_THEME_CHANGED:
		(_node("Track") as Control).custom_minimum_size.x = get_theme_constant(&"track_width", &"bar_panel")


func _draw_gaps() -> void:
	var over: Control = _node("Track/Gaps")
	for mark: Rect2 in gap_marks():
		over.draw_rect(mark, get_theme_color(&"gap", &"bar_panel"))
	for mark: Dictionary in event_marks():
		over.draw_rect(mark["at"], get_theme_color(StringName("mark_" + mark["weight"]), &"bar_panel"))


func _on_play_pressed() -> void:
	toggle(_source.clock)
	sync()


func _on_back_pressed() -> void:
	_source.clock.step(-1)
	sync()


func _on_forward_pressed() -> void:
	_source.clock.step(1)
	sync()


func _on_slower_pressed() -> void:
	change_speed(_source.clock, -1)
	sync()


func _on_faster_pressed() -> void:
	change_speed(_source.clock, 1)
	sync()


## After going back: to the newest tick watched. Else, in a growing file, to its newest tick.
func _on_now_pressed() -> void:
	var clock: PlayClock = _source.clock
	if clock.tick < clock.watched_until:
		clock.jump(clock.watched_until)
	elif not _source.record.is_closed():
		clock.jump_to_now()
	sync()


## A jump keeps the clock playing or paused as it was.
func _on_track_changed(value: float) -> void:
	if not _syncing:
		_source.clock.jump(int(value))


func _on_drag_started() -> void:
	_held = true


func _on_drag_ended(_changed: bool) -> void:
	_held = false
