extends GdUnitTestSuite
## Opening a record: the command line, the file window, a dropped file, the pictures and `--check`.

const Rows = preload("../core/record_rows_for_tests.gd")
const FULL: String = "frontier_living_world_42.jsonl"
const SCENE: String = "res://main.tscn"


## The real main scene, with a folder of the program that holds nothing unless a test puts it there.
func _main(words: PackedStringArray = [], beside: String = "", art: String = "") -> Node2D:
	var main: Node2D = (load(SCENE) as PackedScene).instantiate()
	main.words = words
	main.beside = create_temp_dir("opening/none") if beside.is_empty() else beside
	main.art_folder = art
	add_child(main)
	auto_free(main)
	main.set_process(false)
	return main


## What is on the screen of an opened record.
func _shown(main: Node2D) -> Array:
	var picture: WorldPicture = main.source.picture()
	var bodies: Array = []
	for id: int in picture.ids():
		bodies.append([id, picture.fields(id).get("position")])
	return [main.title_line(), bodies, main.camera.position, main.camera.zoom, main.view.objects.bodies.size()]


## A small world: one body, the ticks 0 and 1, of 40 by 30 tiles.
func _small_record(name: String = "small.jsonl") -> String:
	var header: Dictionary = Rows.header()
	header["world"] = {"width": 40, "height": 30}
	var body: Dictionary = {"type": "body", "id": 7, "kind": "wolf", "seq": 1}
	var key: Dictionary = Rows.key(0, {"7": {"position": [3, 4]}})
	key["seq"] = 2
	var change: Dictionary = Rows.change(1, {})
	change["seq"] = 3
	var lines: PackedStringArray = []
	for row: Dictionary in [header, body, key, change, {"type": "footer", "t": 1, "seq": 4}]:
		lines.append(JSON.stringify(row))
	var path: String = create_temp_dir("opening").path_join(name)
	FileAccess.open(path, FileAccess.WRITE).store_string("\n".join(lines) + "\n")
	return path


func _export(folder: String) -> String:
	var export: ExportForTests = ExportForTests.new(folder)
	export.add("terrain.grass", ExportForTests.plain(Color.GREEN))
	export.add("figure.human", ExportForTests.plain(Color.RED))
	export.add("figure.wolf", ExportForTests.plain(Color.GRAY))
	export.add("building.house", ExportForTests.plain(Color.BROWN))
	export.named("terrain.grass")
	export.write()
	return folder


func test_command_line_file_window_and_drop_give_the_same_picture() -> void:
	var path: String = Rows.fixture_path(FULL)
	var by_words: Node2D = _main(["--record", path])
	var by_window: Node2D = _main()
	by_window.screen.dialog.file_selected.emit(path)
	var by_drop: Node2D = _main()
	by_drop._on_files_dropped(PackedStringArray([path, "user://second.jsonl"]))
	assert_array(_shown(by_window)).is_equal(_shown(by_words))
	assert_array(_shown(by_drop)).is_equal(_shown(by_words))
	assert_str(by_drop.notice).is_equal(by_words.notice)


func test_without_a_record_there_is_a_sentence_and_the_button() -> void:
	var main: Node2D = _main()
	assert_str(main.notice).contains("Drop a record file")
	assert_str(main.screen.button.text).is_equal("Open a record")
	assert_bool(main.screen.button.visible).is_true()
	assert_array(main.screen.dialog.filters).contains(["*.jsonl, *.gz ; Review records"])
	assert_bool(main.screen.dialog.use_native_dialog).is_true()
	main.open(_small_record())
	assert_bool(main.screen.button.visible).is_false()
	assert_int(KeyList.read()["open_record"]).is_equal(KEY_O)


func test_a_second_record_leaves_nothing_of_the_first() -> void:
	var main: Node2D = _main(["--record", Rows.fixture_path(FULL)])
	var first_view: MapView = main.view
	var first_source: Source = main.source
	main.source.clock.jump(main.source.clock.now())
	main.source.clock.set_speed(16)
	var move: InputEventKey = InputEventKey.new()
	move.keycode = KeyList.read()["move_right"]
	move.pressed = true
	main._unhandled_input(move)
	main.open(_small_record())
	await get_tree().process_frame
	assert_bool(is_instance_valid(first_view)).is_false()
	assert_object(main.source).is_not_same(first_source)
	assert_str(main.title_line()).is_equal("tick 0 of 1, speed 1x, paused")
	assert_str(get_window().title).is_equal(main.title_line())
	assert_array(main.source.picture().ids()).contains_exactly([7])
	assert_int(main.view.objects.bodies.size()).is_equal(1)
	var fresh: Node2D = _main(["--record", _small_record("again.jsonl")])
	assert_array(_shown(main)).is_equal(_shown(fresh))
	# The held key of the first record does not move the camera of the second.
	var position: Vector2 = main.camera.position
	main._process(0.1)
	assert_vector(main.camera.position).is_equal(position)


func test_a_refused_file_changes_nothing_and_says_why() -> void:
	var main: Node2D = _main(["--record", Rows.fixture_path(FULL)])
	var view: MapView = main.view
	var before: Array = _shown(main)
	var wrong: String = create_temp_dir("opening").path_join("wrong.jsonl")
	FileAccess.open(wrong, FileAccess.WRITE).store_string("hello\n")
	main.open(wrong)
	assert_str(main.notice).contains("not a review record").contains("press O")
	assert_object(main.view).is_same(view)
	assert_array(_shown(main)).is_equal(before)
	var close: InputEventKey = InputEventKey.new()
	close.keycode = KeyList.read()["close"]
	close.pressed = true
	main._unhandled_input(close)
	assert_str(main.notice).not_contains("not a review record")


func test_a_tick_is_jumped_to_paused_and_ends_at_the_nearest_end() -> void:
	var path: String = Rows.fixture_path(FULL)
	var clock: PlayClock = _main(["--record", path]).source.clock
	var first: int = clock.tick
	var last: int = clock.now()
	var inside: Node2D = _main(["--record", path, "--tick", str(first + 3)])
	assert_int(inside.source.clock.tick).is_equal(first + 3)
	assert_bool(inside.source.clock.playing).is_false()
	assert_int(_main(["--tick", str(first - 50), "--record", path]).source.clock.tick).is_equal(first)
	assert_int(_main(["--record", path, "--tick", str(last + 50)]).source.clock.tick).is_equal(last)


func test_words_that_cannot_be_taken_give_the_usage_sentence() -> void:
	var path: String = Rows.fixture_path(FULL)
	var wrong: Array = [
		["--recrod", path], ["--record"], ["--record", path, "--tick", "3.5"], ["--record", path, "--tick"],
		["--tick", "3"], ["--check"], ["--record", "--check"],
	]
	for words: Array in wrong:
		var read: LaunchWords = LaunchWords.read(PackedStringArray(words))
		assert_str(read.refusal).override_failure_message(str(words)).contains(LaunchWords.USAGE)
		assert_bool(read.check).is_equal("--check" in words)
	var main: Node2D = _main(["--record", path, "--tick", "soon"])
	assert_str(main.notice).contains("--tick <number>")
	assert_object(main.source).is_null()


func test_the_example_beside_the_program_is_opened_when_started_without_words() -> void:
	var beside: String = create_temp_dir("opening/beside")
	var bytes: PackedByteArray = FileAccess.get_file_as_bytes(_small_record())
	FileAccess.open(beside.path_join(BesideProgram.EXAMPLE), FileAccess.WRITE).store_buffer(
		bytes.compress(FileAccess.COMPRESSION_GZIP))
	var main: Node2D = _main([], beside)
	assert_str(main.title_line()).is_equal("tick 0 of 1, speed 1x, paused")
	assert_object(_main(["--unknown"], beside).source).is_null()


func test_pictures_are_in_the_project_else_beside_the_program_else_nowhere() -> void:
	var beside: String = create_temp_dir("opening/program")
	var project: String = create_temp_dir("opening/project")
	# Nowhere, run by the engine's editor program: the project's place is named.
	assert_str(BesideProgram.art_folder(beside, project)).is_equal(project)
	var next_to: String = beside.path_join("art")
	DirAccess.make_dir_recursive_absolute(next_to)
	_export(next_to)
	assert_str(BesideProgram.art_folder(beside, project)).is_equal(next_to)
	_export(project)
	assert_str(BesideProgram.art_folder(beside, project)).is_equal(project)


func test_check_ends_with_0_only_for_a_record_drawn_with_pictures() -> void:
	var art: String = _export(create_temp_dir("opening/art"))
	var good: Node2D = _main(["--record", _small_record()], "", art)
	var result: RecordCheck = RecordCheck.of(good.source, good.view, good.notice)
	assert_int(result.code).is_equal(0)
	assert_str(result.line).starts_with("check: ticks 0 to 1, 1 bodies, ").contains("pictures missing")
	assert_int(good.view.library.loaded_count()).is_greater(0)
	var bare: Node2D = _main(["--record", _small_record()], "", create_temp_dir("opening/empty"))
	result = RecordCheck.of(bare.source, bare.view, bare.notice)
	assert_int(result.code).is_equal(1)
	assert_str(result.line).contains(" 0 pictures loaded")
	var refused: Node2D = _main(["--record", "user://no_such_file.jsonl"])
	result = RecordCheck.of(refused.source, refused.view, refused.notice)
	assert_int(result.code).is_equal(1)
	assert_str(result.line).starts_with("check failed: ").contains("cannot be opened")
