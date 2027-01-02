extends GdUnitTestSuite
## The rows of a tick stay in the file's bytes until a picture asks for them, and a long file is read beside the
## frames. What is shown is the same as with every row kept.

const Rows = preload("record_rows_for_tests.gd")
const FULL: String = "frontier_living_world_42.jsonl"


## Every row parsed and handed over whole, so that the record keeps them all.
func _all_kept(path: String) -> RunRecord:
	var record: RunRecord = null
	for line: String in FileAccess.get_file_as_string(path).split("\n", false):
		var row: Dictionary = RecordReader.whole(JSON.parse_string(line))
		if record == null:
			record = RunRecord.new(row)
		else:
			record.add_row(row)
	return record


func _assert_same_pictures(record: RunRecord, kept: RunRecord) -> void:
	var read: PictureBuilder = PictureBuilder.new(record)
	var held: PictureBuilder = PictureBuilder.new(kept)
	var ticks: Array = range(kept.first_tick(), kept.last_tick() + 1)
	var back: Array = ticks.duplicate()
	back.reverse()
	for tick: int in ticks + back:
		assert_dict(read.picture(tick).bodies()).is_equal(held.picture(tick).bodies())


func _path(name: String, data: PackedByteArray) -> String:
	var path: String = create_temp_dir("long").path_join(name)
	var file: FileAccess = FileAccess.open(path, FileAccess.WRITE)
	file.store_buffer(data)
	file.close()
	return path


func _main(at_once_bytes: int) -> Node2D:
	var main: Node2D = (load("res://main.tscn") as PackedScene).instantiate()
	main.words = []
	main.at_once_bytes = at_once_bytes
	add_child(main)
	auto_free(main)
	main.set_process(false)
	return main


func _until_opened(main: Node2D) -> void:
	while main.is_opening():
		OS.delay_msec(1)
		main._process(0.0)


func test_rows_read_from_the_bytes_give_the_pictures_of_rows_kept() -> void:
	var path: String = Rows.fixture_path(FULL)
	var record: RunRecord = RecordReader.read_file(path).record
	_assert_same_pictures(record, _all_kept(path))
	var tick: int = record.first_tick() + 1
	assert_bool(record.rows_at(tick).values()[0].is_read_only()).is_true()


func test_a_store_smaller_than_one_key_distance_changes_nothing() -> void:
	var path: String = Rows.fixture_path(FULL)
	var record: RunRecord = RecordReader.read_file(path).record
	record.rows_kept = 1
	_assert_same_pictures(record, _all_kept(path))
	assert_int(record._parsed.size()).is_equal(1)


func test_rows_read_ahead_are_the_rows_of_their_ticks() -> void:
	var path: String = Rows.fixture_path(FULL)
	var record: RunRecord = RecordReader.read_file(path).record
	var kept: RunRecord = _all_kept(path)
	var first: int = record.first_tick()
	record.read_ahead([first + 1, first + 20], 8)
	assert_int(record._ahead_task).is_not_equal(-1)
	while not WorkerThreadPool.is_task_completed(record._ahead_task):
		OS.delay_msec(1)
	for tick: int in [first + 1, first + 8, first + 20, first + 27]:
		assert_dict(record.rows_at(tick)).is_equal(kept.rows_at(tick))
	assert_int(record._ahead_task).is_equal(-1)
	assert_int(record._parsed.size()).is_equal(16)
	# A record let go while its reading runs waits for it.
	record.read_ahead([first + 30], 8)
	record = null


func test_a_damaged_tick_row_in_the_middle_is_found_at_opening() -> void:
	var lines: PackedStringArray = Rows.bytes([Rows.key(0, {"1": {"hp": 5}}), Rows.change(1, {"1": {"hp": 4}}),
		Rows.change(2, {"1": {"hp": 3}}), Rows.key(3, {"1": {"hp": 2}})]).get_string_from_utf8().split("\n")
	lines[2] = lines[2].left(20)
	var record: RunRecord = RecordReader.read_bytes("\n".join(lines).to_utf8_buffer()).record
	assert_int(record.bad_lines).is_equal(1)
	assert_array(record.gaps()).is_equal([Vector2i(1, 2)])
	assert_int(record.rows_at(3)[1]["hp"]).is_equal(2)


func test_a_long_file_read_beside_the_frames_is_the_same_and_grows_on() -> void:
	var rows: Array = [Rows.key(0, {"1": {"hp": 5}}), Rows.change(1, {"1": {"hp": 4}})]
	var data: PackedByteArray = Rows.bytes(rows)
	var path: String = _path("grows.jsonl", data)
	var tail: RecordTail = RecordTail.new(path, 0)
	assert_bool(tail.loading).is_true()
	tail.wait()
	assert_str(tail.refusal).is_empty()
	# The last line has no end yet: it waits for it.
	assert_int(tail.record.last_tick()).is_equal(0)
	var file: FileAccess = FileAccess.open(path, FileAccess.READ_WRITE)
	file.seek_end()
	var next: Dictionary = Rows.change(2, {"1": {"hp": 1}})
	next["seq"] = 3
	file.store_string("\n" + JSON.stringify(next) + "\n")
	file.close()
	tail.read_more()
	assert_int(tail.record.last_tick()).is_equal(2)
	assert_int(tail.record.rows_at(1)[1]["hp"]).is_equal(4)
	assert_int(tail.record.rows_at(2)[1]["hp"]).is_equal(1)
	assert_int(tail.watch.percent()).is_equal(100)


func test_the_window_says_how_far_and_shows_the_old_record_until_the_new_one_is_ready() -> void:
	var main: Node2D = _main(RecordTail.AT_ONCE_BYTES)
	main.open(Rows.fixture_path(FULL))
	var before: Source = main.source
	main.at_once_bytes = 0
	var packed: PackedByteArray = FileAccess.get_file_as_bytes(Rows.fixture_path(FULL)).compress(
		FileAccess.COMPRESSION_GZIP)
	main.open(_path("long.jsonl.gz", packed), 5)
	assert_bool(main.is_opening()).is_true()
	assert_str(main.notice).contains("Reading the record: ")
	assert_object(main.source).is_same(before)
	_until_opened(main)
	assert_object(main.source).is_not_same(before)
	assert_int(main.source.clock.tick).is_equal(5)
	assert_str(main.notice).not_contains("Reading the record")


func test_the_check_waits_for_a_long_file() -> void:
	var main: Node2D = _main(0)
	main.set_process(true)
	main.open(Rows.fixture_path(FULL))
	assert_bool(main.is_opening()).is_true()
	var result: RecordCheck = await main._check_when_read()
	assert_bool(main.is_opening()).is_false()
	assert_str(result.line).starts_with("check: ticks ")


func test_a_reading_is_given_up_for_the_next_file_and_on_leaving() -> void:
	var main: Node2D = _main(0)
	main.open(Rows.fixture_path(FULL))
	main.open(Rows.fixture_path("hole.jsonl"))
	_until_opened(main)
	assert_str(main.source.record.run_id).is_equal(
		RecordReader.read_file(Rows.fixture_path("hole.jsonl")).record.run_id)
	assert_array(main.source.record.gaps()).is_not_empty()
	main.open(Rows.fixture_path(FULL))
	remove_child(main)
	assert_bool(main.is_opening()).is_false()
	assert_array(main._given_up).is_empty()
	add_child(main)


func test_a_wrong_long_file_is_a_sentence_when_it_has_been_read() -> void:
	var main: Node2D = _main(0)
	main.open(_path("wrong.jsonl", "hello\n".to_utf8_buffer()))
	_until_opened(main)
	assert_str(main.notice).contains("not a review record")
	assert_object(main.source).is_null()
