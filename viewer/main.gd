extends Node2D
## The program: opens a record (command line, file window, dropped file), hands real time to its source, turns
## mouse and keys into calls of the camera and the clock, a click into opening what lies under it, and writes the
## tick into the window title. It draws no map itself.

## Seconds between two looks for more of a growing file.
const READ_EVERY: float = 1.0

## The words after `--` of the command line; a test sets its own before the scene is added, and the two below.
var words: PackedStringArray = OS.get_cmdline_user_args()
## The folder of the program: the example record and the pictures may lie there.
var beside: String = BesideProgram.folder()
## Where the pictures are; empty for `BesideProgram` to decide.
var art_folder: String = ""
var screen: OpenScreen = null
var source: Source = null
var view: MapView = null
var camera: MapCamera = null
var hud: Hud = null
var edges: EdgeMarks = null
## The sentence on the screen; empty when all is well.
var notice: String = ""

var _tail: RecordTail = null
## The long file being read, and the tick asked for with it; what was shown before stays until it is ready.
var _opening: RecordTail = null
var _opening_tick: Variant = null
## Readings given up that have not ended yet.
var _given_up: Array[RecordTail] = []
## A file with more plain text than this is read beside the frames.
var at_once_bytes: int = RecordTail.AT_ONCE_BYTES
## Why the last file asked for was not opened, while another record stays shown.
var _refused: String = ""
var _keys: Dictionary = {}
## Move actions whose key is down.
var _held: Dictionary = {}
var _move_speed: float = 0.0
var _since_read: float = 0.0
## The press that holds is of the left button: its release may be a click.
var _left_pressed: bool = false
## Where the mouse is, null when not over the window; and what was looked at there last.
var _mouse: Variant = null
var _looked: Array = []

const MOVES: Dictionary = {
	"move_up": Vector2.DOWN, "move_down": Vector2.UP, "move_left": Vector2.RIGHT, "move_right": Vector2.LEFT,
}


func _ready() -> void:
	_keys = KeyList.read()
	screen = OpenScreen.new()
	add_child(screen)
	screen.chosen.connect(open)
	get_window().files_dropped.connect(_on_files_dropped)
	get_viewport().size_changed.connect(_on_size_changed)
	var asked: LaunchWords = LaunchWords.read(words)
	var path: String = asked.record if not words.is_empty() else BesideProgram.example(beside)
	if not asked.refusal.is_empty():
		_say("%s Or drop a record file on this window." % asked.refusal)
	elif path.is_empty():
		_say("No record is open. Drop a record file on this window, or press the button below.")
	else:
		open(path, asked.tick)
	if asked.check:
		_end_with_check()


## The one way in: the command line, the file window and a dropped file all end here. A refused file changes
## nothing that is shown. `tick` is a whole number to jump to, or null.
## A long file is read over the frames that follow; another call gives that reading up.
func open(path: String, tick: Variant = null) -> void:
	if _opening != null:
		_opening.give_up()
		_given_up.append(_opening)
		_opening = null
	var tail: RecordTail = RecordTail.new(path, at_once_bytes)
	if tail.loading:
		_opening = tail
		_opening_tick = tick
		_refused = ""
		_tell_reading()
		return
	_opened(tail, tick)


func is_opening() -> bool:
	return _opening != null


func _opened(tail: RecordTail, tick: Variant) -> void:
	if tail.record == null:
		_refused = "%s Choose another record: press O or drop it on this window." % tail.refusal
		if source == null:
			_say(_refused)
		else:
			_tell_problems()
		return
	_close()
	_tail = tail
	show_record(tail.record, tick)


func show_record(record: RunRecord, tick: Variant = null) -> void:
	var pictures: String = BesideProgram.art_folder(beside) if art_folder.is_empty() else art_folder
	var parts: RunParts = RunParts.of(record, tick, pictures, get_viewport_rect().size)
	source = parts.source
	view = parts.view
	camera = parts.camera
	hud = parts.hud
	add_child(view)
	edges = EdgeMarks.new()
	edges.setup(view)
	add_child(edges)
	add_child(hud)
	edges.told = hud.mark_text
	edges.go_to_asked.connect(hud.shared.go_to)
	hud.shared.go_to_asked.connect(_on_go_to_asked)
	hud.shared.return_asked.connect(_on_return_asked)
	hud.shared.map_middle = _map_middle
	# After the view's own listening, so that its marks are those of the new picture.
	source.picture_changed.connect(_mark_edges)
	view.marks_changed.connect(_mark_edges)
	hud.free_area_changed.connect(_on_free_area_changed)
	parts.center_in_free_area()
	_on_free_area_changed()
	screen.button.hide()
	_move_speed = float(view.looks["move_pixels_per_second"])
	_apply()
	view.paint_view(camera.area())
	_tell_problems()
	_title()


## Nothing of the shown record stays: not its view, source, camera, reading or held keys.
func _close() -> void:
	if view != null:
		remove_child(view)
		view.queue_free()
	view = null
	if edges != null:
		remove_child(edges)
		edges.queue_free()
	edges = null
	if hud != null:
		remove_child(hud)
		hud.queue_free()
	hud = null
	screen.keep_in(get_viewport_rect(), get_viewport_rect().size)
	source = null
	camera = null
	_tail = null
	_held.clear()
	_since_read = 0.0
	_refused = ""
	_left_pressed = false
	_looked = []


func _on_files_dropped(files: PackedStringArray) -> void:
	if not files.is_empty():
		open(files[0])


## For the build: after one drawn frame, one line and the program ends.
func _end_with_check() -> void:
	var result: RecordCheck = await _check_when_read()
	print(result.line)
	get_tree().quit(result.code)


## The check after one drawn frame, and not before a long file is read.
func _check_when_read() -> RecordCheck:
	await get_tree().process_frame
	while is_opening():
		await get_tree().process_frame
	return RecordCheck.of(source, view, notice)


func _exit_tree() -> void:
	if _opening != null:
		_given_up.append(_opening)
		_opening = null
	for tail: RecordTail in _given_up:
		tail.give_up()
		tail.wait()
	_given_up.clear()


## Takes a long file when its reading is done, and says how far it is until then.
func _go_on_opening() -> void:
	for index: int in range(_given_up.size() - 1, -1, -1):
		if _given_up[index].poll():
			_given_up.remove_at(index)
	if _opening == null:
		return
	if not _opening.poll():
		_tell_reading()
		return
	var tail: RecordTail = _opening
	_opening = null
	_opened(tail, _opening_tick)


func _tell_reading() -> void:
	if source != null:
		_tell_problems()
	else:
		_say(_reading_line())


func _reading_line() -> String:
	return "Reading the record: %d %%" % _opening.watch.percent()


func _process(delta: float) -> void:
	_go_on_opening()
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
	_look_under_mouse()
	_title()


## Also a motion a panel takes: over one, nothing of the map is under the mouse.
func _input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_mouse = event.position


## Looks again only when the mouse, the map or what is placed on it changed.
func _look_under_mouse() -> void:
	var over_panel: bool = get_viewport().gui_get_hovered_control() != null
	var now: Array = [_mouse, view.position, view.scale, view.placed, over_panel]
	if now == _looked:
		return
	_looked = now
	view.hover(null if _mouse == null or over_panel else view.thing_at(_mouse))


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and _open_key(event):
		return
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
		_left_pressed = false
		if camera != null:
			camera.release()
	elif what == NOTIFICATION_WM_MOUSE_EXIT:
		_mouse = null


func title_line() -> String:
	var clock: PlayClock = source.clock
	return "tick %d of %d, speed %dx, %s" % [
		clock.tick, clock.now(), clock.speed, "playing" if clock.playing else "paused"]


func _button(event: InputEventMouseButton) -> void:
	match event.button_index:
		MOUSE_BUTTON_LEFT, MOUSE_BUTTON_MIDDLE:
			# A press on a panel or an edge mark does not come here, so its release opens nothing.
			if event.pressed:
				_left_pressed = event.button_index == MOUSE_BUTTON_LEFT
				camera.press(event.position)
			elif camera.release() and _left_pressed and event.button_index == MOUSE_BUTTON_LEFT:
				_open_at(event.position)
		MOUSE_BUTTON_WHEEL_UP, MOUSE_BUTTON_WHEEL_DOWN:
			if event.pressed:
				camera.zoom_by(1 if event.button_index == MOUSE_BUTTON_WHEEL_UP else -1, event.position)
				_apply()


## Only the shared state changes: the camera stays. Ground opens and closes nothing.
func _open_at(screen_point: Vector2) -> void:
	var thing: Thing = view.thing_at(screen_point)
	if thing != null:
		hud.shared.open(thing)


## The keys that work with and without a record. True when the key was one of them.
func _open_key(event: InputEventKey) -> bool:
	var found: Variant = _keys.find_key(event.keycode)
	if found == "open_record":
		if event.pressed and not event.echo:
			# The file window takes the keyboard: the release of a held key would not be seen.
			_held.clear()
			screen.choose()
		return true
	if found == "close" and event.pressed and source != null and not _refused.is_empty():
		_refused = ""
		_tell_problems()
		return true
	return false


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
				TimeBar.toggle(clock)
		"back":
			hud.shared.back()
		"close":
			hud.shared.close()
		"hide_hud":
			if not event.echo:
				hud.toggle_hidden()
		"peoples":
			if not event.echo:
				hud.shared.set_filter(SharedState.PEOPLES, not hud.shared.filter(SharedState.PEOPLES, false))
		"step_back":
			clock.step(-1)
		"step_forward":
			clock.step(1)
		"slower", "faster":
			TimeBar.change_speed(clock, 1 if action == "faster" else -1)
		"jump_to_start":
			clock.jump(source.record.first_tick())
		"jump_to_now":
			clock.jump_to_now()
		"zoom_in", "zoom_out":
			camera.zoom_at_middle(1 if action == "zoom_in" else -1)
			_apply()
	_title()


func _apply() -> void:
	view.position = camera.position
	if int(view.scale.x) != camera.zoom or view.objects.zoom != camera.zoom:
		view.set_zoom(camera.zoom)
	view.look_at_area(camera.area())
	_mark_edges()


func _mark_edges() -> void:
	if edges != null:
		edges.show_marks(hud.free_area())


## The place comes to the middle of what no panel covers; zoom, selection and clock stay.
func _on_go_to_asked(tile: Vector2i) -> void:
	_show_middle(Vector2(tile) + Vector2(0.5, 0.5))


func _on_return_asked(middle: Vector2) -> void:
	_show_middle(middle)


func _show_middle(tiles: Vector2) -> void:
	# What was just opened changes what the panels cover.
	hud.settle()
	camera.center_on(tiles * view.tile_pixels, hud.free_area().get_center())
	_apply()


## The point of the map, in tiles, in the middle of what no panel covers.
func _map_middle() -> Vector2:
	return camera.map_point(hud.free_area().get_center()) / view.tile_pixels


func _on_size_changed() -> void:
	if camera != null:
		camera.set_screen(get_viewport_rect().size)
		_apply()


## The sentence stands where no panel is.
func _on_free_area_changed() -> void:
	screen.keep_in(hud.free_area(), get_viewport_rect().size)
	_mark_edges()


func _tell_problems() -> void:
	var said: PackedStringArray = []
	if _opening != null:
		said.append(_reading_line())
	if not _refused.is_empty():
		said.append(_refused)
	if not view.art_problem.is_empty():
		said.append("%s Stand-ins are drawn." % view.art_problem)
	var problems: PackedStringArray = source.record.problems()
	if _tail != null and not _tail.refusal.is_empty():
		problems.append(_tail.refusal)
	if not problems.is_empty():
		said.append("This record has problems: %s." % "; ".join(problems))
	if not hud.lists.errors.is_empty():
		said.append("The lists of the HUD have faults: %s." % "; ".join(hud.lists.errors))
	_say("\n".join(said))


func _say(sentence: String) -> void:
	notice = sentence
	screen.label.text = sentence


func _title() -> void:
	var line: String = title_line()
	if get_window().title != line:
		get_window().title = line
