class_name TimeBar
extends PanelContainer
## Play and pause, step, speed, a slider over the recorded ticks with the gaps marked, day and tick, now. It
## shows the clock and asks it, as the keys do.

var _source: Source = null
var _words: HudWords = null
var _held: bool = false
var _syncing: bool = false
var _drawn_revision: int = -1


func setup(source: Source, words: HudWords) -> void:
	_source = source
	_words = words
	for part: Array in [["Back", "step_back"], ["Forward", "step_forward"], ["Slower", "slower"],
			["Faster", "faster"], ["Now", "go_now"]]:
		(_node(part[0]) as Button).text = words.text(part[1])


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
	if _drawn_revision != _source.record.revision:
		_drawn_revision = _source.record.revision
		(_node("Track/Gaps") as Control).queue_redraw()


## Where on the slider the gaps of the record lie.
func gap_marks() -> Array[Rect2]:
	var out: Array[Rect2] = []
	var track: HSlider = _node("Track")
	var first: int = _source.record.first_tick()
	var length: float = maxf(1.0, _source.clock.now() - first)
	# The middle of the grabber runs from half its width to the same before the end.
	var grab: float = track.get_theme_icon(&"grabber").get_width()
	var way: float = track.size.x - grab
	for gap: Vector2i in _source.record.gaps():
		var from: float = grab / 2.0 + way * (gap.x - first) / length
		var wide: float = maxf(2.0, way * (gap.y - gap.x + 1) / length)
		out.append(Rect2(from, 0.0, wide, track.size.y))
	return out


func _node(path: String) -> Node:
	return $Row.get_node(path)


func _notification(what: int) -> void:
	if what == NOTIFICATION_THEME_CHANGED:
		(_node("Track") as Control).custom_minimum_size.x = get_theme_constant(&"track_width", &"bar_panel")


func _draw_gaps() -> void:
	var over: Control = _node("Track/Gaps")
	for mark: Rect2 in gap_marks():
		over.draw_rect(mark, get_theme_color(&"gap", &"bar_panel"))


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


func _on_now_pressed() -> void:
	_source.clock.jump_to_now()
	sync()


## A jump keeps the clock playing or paused as it was.
func _on_track_changed(value: float) -> void:
	if not _syncing:
		_source.clock.jump(int(value))


func _on_drag_started() -> void:
	_held = true


func _on_drag_ended(_changed: bool) -> void:
	_held = false
