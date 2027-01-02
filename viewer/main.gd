extends Node2D
## The program: opens the record named on the command line, hands real time to its source, turns mouse and keys
## into calls of the camera and the clock, and writes the tick into the window title. It draws no map itself.

const USAGE: String = "-- --record <path to a .jsonl or .jsonl.gz review record>"
## Seconds between two looks for more of a growing file.
const READ_EVERY: float = 1.0

## The words after `--` of the command line; a test sets its own before the scene is added.
var words: PackedStringArray = OS.get_cmdline_user_args()
var source: Source = null
var view: MapView = null
var camera: MapCamera = null
## The sentence on the screen; empty when all is well.
var notice: String = ""

var _tail: RecordTail = null
var _label: Label = null
var _keys: Dictionary = {}
## Move actions whose key is down.
var _held: Dictionary = {}
var _move_speed: float = 0.0
var _since_read: float = 0.0

const MOVES: Dictionary = {
	"move_up": Vector2.DOWN, "move_down": Vector2.UP, "move_left": Vector2.RIGHT, "move_right": Vector2.LEFT,
}


func _ready() -> void:
	_keys = KeyList.read()
	var layer: CanvasLayer = CanvasLayer.new()
	add_child(layer)
	_label = Label.new()
	_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_label.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	_label.add_theme_constant_override("outline_size", 6)
	_label.add_theme_color_override("font_outline_color", Color.BLACK)
	_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(_label)
	get_viewport().size_changed.connect(_on_size_changed)
	var at: int = words.find("--record")
	if at < 0 or at + 1 >= words.size():
		_say("No record was named. Start the program with: %s" % USAGE)
		return
	open(words[at + 1])


func open(path: String) -> void:
	_tail = RecordTail.new(path)
	if _tail.record == null:
		_say("%s Start the program again with another record: %s" % [_tail.refusal, USAGE])
		return
	show_record(_tail.record)


func show_record(record: RunRecord) -> void:
	source = Source.new(record)
	view = MapView.new()
	view.setup(source, SharedState.new(source.clock))
	add_child(view)
	var looks: Dictionary = MapView._json(MapView.LOOKS_PATH)
	_move_speed = float(looks["move_pixels_per_second"])
	var tile: int = view.tile_pixels
	var world: Vector2 = Vector2(record.static_world.width, record.static_world.height) * tile
	camera = MapCamera.new(looks, world, get_viewport_rect().size)
	camera.center_on(_middle_of_bodies(world, tile))
	_apply()
	view.paint_view(camera.area())
	_tell_problems()
	_title()


func _process(delta: float) -> void:
	if source == null:
		return
	for action: String in _held:
		camera.drag((MOVES[action] as Vector2) * _move_speed * delta)
	if not _held.is_empty():
		_apply()
	_since_read += delta
	if _since_read >= READ_EVERY and _tail != null:
		_since_read = 0.0
		var revision: int = source.record.revision
		_tail.read_more()
		if source.record.revision != revision or not _tail.refusal.is_empty():
			_tell_problems()
	source.advance(delta)
	_title()


func _unhandled_input(event: InputEvent) -> void:
	if source == null:
		return
	if event is InputEventKey:
		_key(event)
	elif event is InputEventMouseButton:
		_button(event)
	elif event is InputEventMouseMotion:
		camera.move(event.position)
		_apply()


func _notification(what: int) -> void:
	# The release of a key or button is not seen by a window without focus.
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_WM_WINDOW_FOCUS_OUT:
		_held.clear()
		if camera != null:
			camera.release()


func title_line() -> String:
	var clock: PlayClock = source.clock
	return "tick %d of %d, speed %dx, %s" % [
		clock.tick, clock.now(), clock.speed, "playing" if clock.playing else "paused"]


func _button(event: InputEventMouseButton) -> void:
	match event.button_index:
		MOUSE_BUTTON_LEFT, MOUSE_BUTTON_MIDDLE:
			if event.pressed:
				camera.press(event.position)
			else:
				camera.release()
		MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN:
			if event.pressed:
				camera.zoom_by(1 if event.button_index == MOUSE_BUTTON_WHEEL_UP else -1, event.position)
				_apply()


func _key(event: InputEventKey) -> void:
	var found: Variant = _keys.find_key(event.keycode)
	if found == null:
		return
	var action: String = found
	if MOVES.has(action):
		if event.pressed:
			_held[action] = true
		else:
			_held.erase(action)
		return
	if not event.pressed:
		return
	var clock: PlayClock = source.clock
	match action:
		"play_pause":
			if not event.echo:
				if clock.playing:
					clock.pause()
				else:
					clock.play()
		"step_back":
			clock.step(-1)
		"step_forward":
			clock.step(1)
		"slower", "faster":
			var index: int = PlayClock.SPEEDS.find(clock.speed) + (1 if action == "faster" else -1)
			clock.set_speed(PlayClock.SPEEDS[clampi(index, 0, PlayClock.SPEEDS.size() - 1)])
		"jump_to_start":
			clock.jump(source.record.first_tick())
		"jump_to_now":
			clock.jump_to_now()
		"zoom_in", "zoom_out":
			camera.zoom_at_middle(1 if action == "zoom_in" else -1)
			_apply()
	_title()


## The middle of all bodies of the shown tick; the middle of the world when there is none.
func _middle_of_bodies(world: Vector2, tile: int) -> Vector2:
	var sum: Vector2 = Vector2.ZERO
	var count: int = 0
	var picture: WorldPicture = source.picture()
	for id: int in picture.ids():
		var position: Variant = picture.fields(id).get("position")
		if position is Array:
			sum += (Vector2(position[0], position[1]) + Vector2(0.5, 0.5)) * tile
			count += 1
	return world / 2.0 if count == 0 else sum / count


func _apply() -> void:
	view.position = camera.position
	if int(view.scale.x) != camera.zoom or view.objects.zoom != camera.zoom:
		view.set_zoom(camera.zoom)
	view.look_at_area(camera.area())


func _on_size_changed() -> void:
	if camera != null:
		camera.set_screen(get_viewport_rect().size)
		_apply()


func _tell_problems() -> void:
	var said: PackedStringArray = []
	if not view.art_problem.is_empty():
		said.append("%s Stand-ins are drawn." % view.art_problem)
	var problems: PackedStringArray = source.record.problems()
	if _tail != null and not _tail.refusal.is_empty():
		problems.append(_tail.refusal)
	if not problems.is_empty():
		said.append("This record has problems: %s." % "; ".join(problems))
	_say("\n".join(said))


func _say(sentence: String) -> void:
	notice = sentence
	_label.text = sentence


func _title() -> void:
	var line: String = title_line()
	if get_window().title != line:
		get_window().title = line
