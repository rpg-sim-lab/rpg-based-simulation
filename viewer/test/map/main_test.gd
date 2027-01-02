extends GdUnitTestSuite
## The program as a whole: the real main scene, driven by made-up input.

const Rows = preload("../core/record_rows_for_tests.gd")
const FULL: String = "frontier_living_world_42.jsonl"
const SCENE: String = "res://main.tscn"


class Errors:
	extends Logger
	var said: PackedStringArray = []

	func _log_error(_function: String, _file: String, _line: int, code: String, rationale: String,
			_editor_notify: bool, _error_type: int, _script_backtraces: Array[ScriptBacktrace]) -> void:
		said.append(code + " " + rationale)


func _main(words: PackedStringArray) -> Node2D:
	var main: Node2D = (load(SCENE) as PackedScene).instantiate()
	main.words = words
	add_child(main)
	auto_free(main)
	return main


func _open(path: String) -> Node2D:
	return _main(["--record", path])


func _press(main: Node2D, action: String, pressed: bool = true) -> void:
	var event: InputEventKey = InputEventKey.new()
	event.keycode = KeyList.read()[action]
	event.pressed = pressed
	main._unhandled_input(event)


func test_every_key_of_the_list_has_a_code_of_its_own() -> void:
	var codes: Dictionary = {}
	var keys: Dictionary = KeyList.read()
	for action: String in keys:
		assert_int(keys[action]).is_not_equal(KEY_NONE)
		codes[keys[action]] = action
	assert_int(codes.size()).is_equal(keys.size())


func test_keys_play_step_change_speed_zoom_and_move() -> void:
	var main: Node2D = _open(Rows.fixture_path(FULL))
	main.set_process(false)
	var clock: PlayClock = main.source.clock
	var first: int = clock.tick
	_press(main, "step_forward")
	_press(main, "step_forward")
	_press(main, "step_back")
	assert_int(clock.tick).is_equal(first + 1)
	_press(main, "jump_to_now")
	assert_int(clock.tick).is_equal(clock.now())
	_press(main, "jump_to_start")
	assert_int(clock.tick).is_equal(first)
	_press(main, "play_pause")
	assert_bool(clock.playing).is_true()
	_press(main, "faster")
	_press(main, "faster")
	_press(main, "slower")
	assert_int(clock.speed).is_equal(2)
	assert_str(main.title_line()).is_equal("tick %d of %d, speed 2x, playing" % [first, clock.now()])
	_press(main, "play_pause")
	assert_bool(clock.playing).is_false()
	_press(main, "zoom_in")
	assert_int(main.camera.zoom).is_equal(3)
	assert_float(main.view.scale.x).is_equal(3.0)
	_press(main, "zoom_out")
	assert_int(main.camera.zoom).is_equal(2)
	var start: Vector2 = main.camera.position
	_press(main, "move_right")
	main._process(0.1)
	_press(main, "move_right", false)
	main._process(0.1)
	assert_vector(main.view.position).is_equal(start + Vector2(-60, 0))


func test_playing_200_ticks_moves_no_camera_and_writes_no_error() -> void:
	var errors: Errors = Errors.new()
	OS.add_logger(errors)
	push_warning("the logger hears")
	assert_int(errors.said.size()).is_equal(1)
	errors.said.clear()
	var main: Node2D = _open(Rows.fixture_path(FULL))
	main.set_process(false)
	var position: Vector2 = main.camera.position
	var zoom: int = main.camera.zoom
	var clock: PlayClock = main.source.clock
	# The fixture is shorter than 200 ticks: it is played again from its start until 200 have gone by.
	var played: int = 0
	clock.set_speed(16)
	clock.play()
	for frame: int in 400:
		if played >= 200:
			break
		if not clock.playing:
			clock.jump(main.source.record.first_tick())
			clock.play()
		var before: int = clock.tick
		main._process(0.025)
		played += clock.tick - before
		await get_tree().process_frame
	OS.remove_logger(errors)
	assert_int(played).is_greater_equal(200)
	assert_vector(main.camera.position).is_equal(position)
	assert_vector(main.view.position).is_equal(position)
	assert_int(main.camera.zoom).is_equal(zoom)
	assert_array(errors.said).is_empty()


func test_the_keys_of_the_hud_open_back_close_and_hide() -> void:
	var main: Node2D = _open(Rows.fixture_path(FULL))
	main.set_process(false)
	var hud: Hud = main.hud
	var first: Thing = Thing.new(Thing.CREATURE, 1)
	hud.shared.open(first)
	hud.shared.open(Thing.new(Thing.WORLD, null))
	_press(main, "back")
	assert_bool(hud.shared.shown().equals(first)).is_true()
	_press(main, "close")
	assert_object(hud.shared.shown()).is_null()
	var covered: Rect2 = hud.free_area()
	_press(main, "hide_hud")
	assert_that(hud.free_area()).is_equal(main.get_viewport_rect())
	_press(main, "hide_hud")
	assert_that(hud.free_area()).is_equal(covered)


func test_what_is_shown_first_stands_in_the_free_area_and_opening_moves_no_map() -> void:
	var main: Node2D = _open(Rows.fixture_path(FULL))
	var free: Rect2 = main.hud.free_area()
	assert_float(free.size.y).is_less(main.get_viewport_rect().size.y)
	assert_float(free.size.y).is_greater(0.0)
	var position: Vector2 = main.camera.position
	main.hud.shared.open(Thing.new(Thing.CREATURE, 1))
	await get_tree().process_frame
	await get_tree().process_frame
	assert_float(main.hud.free_area().position.x).is_greater(free.position.x)
	assert_vector(main.camera.position).is_equal(position)


func test_a_second_record_leaves_nothing_of_the_first_and_faults_of_the_lists_are_said() -> void:
	var main: Node2D = _open(Rows.fixture_path(FULL))
	var first: Hud = main.hud
	first.shared.open(Thing.new(Thing.CREATURE, 1))
	main.open(Rows.fixture_path(FULL))
	assert_object(main.hud).is_not_same(first)
	assert_object(main.hud.shared.shown()).is_null()
	await get_tree().process_frame
	assert_bool(is_instance_valid(first)).is_false()
	main.hud.lists.errors.append("an invented fault")
	main._tell_problems()
	assert_str(main.notice).contains("an invented fault")


func test_one_square_is_painted_a_frame_those_in_view_first() -> void:
	var main: Node2D = _open(Rows.fixture_path(FULL))
	main.set_process(false)
	main.view.set_process(false)
	var view: MapView = main.view
	var at_start: int = view.painted_squares().size()
	assert_int(at_start).is_greater(0)
	var waiting: int = 0
	while view.paint_next():
		waiting += 1
	assert_int(view.painted_squares().size()).is_equal(at_start + waiting)


func test_no_record_a_wrong_path_and_a_wrong_file_are_a_sentence() -> void:
	assert_str(_main([]).notice).contains("No record is open")
	assert_str(_open("user://no_such_file.jsonl").notice).contains("cannot be opened")
	var path: String = create_temp_dir("main").path_join("wrong.jsonl")
	FileAccess.open(path, FileAccess.WRITE).store_string("hello\n")
	var main: Node2D = _open(path)
	assert_str(main.notice).contains("not a review record")
	assert_object(main.source).is_null()


func test_a_growing_record_is_read_on_and_its_problems_are_said() -> void:
	var path: String = create_temp_dir("main").path_join("growing.jsonl")
	var file: FileAccess = FileAccess.open(path, FileAccess.WRITE)
	file.store_string(Rows.bytes([Rows.key(0, {})]).get_string_from_utf8() + "\n")
	file.flush()
	var main: Node2D = _open(path)
	main.set_process(false)
	assert_str(main.notice).contains("not closed")
	var row: Dictionary = Rows.change(1, {})
	row["seq"] = 2
	file.store_string(JSON.stringify(row) + "\n")
	file.store_string(JSON.stringify({"type": "footer", "t": 1, "seq": 3}) + "\n")
	file.flush()
	main._process(1.5)
	assert_int(main.source.clock.now()).is_equal(1)
	assert_str(main.notice).not_contains("not closed")
