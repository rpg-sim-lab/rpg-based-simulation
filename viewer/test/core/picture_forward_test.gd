extends GdUnitTestSuite
## A picture built forward from the last one is the picture a fresh builder gives.

const Rows = preload("record_rows_for_tests.gd")


func _fixture(file: String) -> RunRecord:
	return RecordReader.read_file(Rows.fixture_path(file)).record


## Ticks 0 to 4, then 5 to 9 lost, then 10 to 14. Body 2 is not in the second key.
func _gap_record() -> RunRecord:
	var rows: Array = [Rows.key(0, {"1": {"hp": 50}, "2": {"hp": 5}})]
	for tick: int in range(1, 5):
		rows.append(Rows.change(tick, {"1": {"hp": 50 - tick}}))
	rows.append(Rows.key(10, {"1": {"hp": 40}}))
	for tick: int in range(11, 15):
		rows.append(Rows.change(tick, {"1": {"hp": 40 - tick}}))
	return Rows.record(rows)


func _assert_same(builder: PictureBuilder, record: RunRecord, tick: int) -> void:
	var got: WorldPicture = builder.picture(tick)
	var fresh: WorldPicture = PictureBuilder.new(record).picture(tick)
	assert_bool(got.is_gap).is_equal(fresh.is_gap)
	assert_dict(got.bodies()).is_equal(fresh.bodies())
	assert_array(got.marks).is_equal(fresh.marks)


## Every pair: a builder that showed `from` and is then asked for `to`.
func _assert_every_pair(record: RunRecord) -> void:
	for from: int in range(record.first_tick(), record.last_tick() + 1):
		for to: int in range(record.first_tick(), record.last_tick() + 1):
			var builder: PictureBuilder = PictureBuilder.new(record)
			builder.picture(from)
			_assert_same(builder, record, to)


func test_every_pair_of_the_shared_fixtures() -> void:
	for file: String in ["frontier_living_world_42.jsonl", "hole.jsonl"]:
		_assert_every_pair(_fixture(file))


func test_every_pair_of_a_record_with_a_gap_between_two_keys() -> void:
	var record: RunRecord = _gap_record()
	assert_array(record.gaps()).is_equal([Vector2i(5, 9)])
	_assert_every_pair(record)


func test_it_steps_forward_only_while_no_key_and_so_no_gap_lies_between() -> void:
	var builder: PictureBuilder = PictureBuilder.new(_gap_record())
	builder.picture(1)
	builder.picture(4)
	assert_int(builder.steps).is_equal(3)
	# Over the gap: from the key at 10, not through the ticks 5 to 9.
	builder.picture(12)
	assert_int(builder.steps).is_equal(3)
	builder.picture(14)
	assert_int(builder.steps).is_equal(2)
	# Back: from the key.
	builder.picture(13)
	assert_int(builder.steps).is_equal(4)


func test_every_pair_of_a_growing_record() -> void:
	var lines: PackedStringArray = Rows.bytes([
		Rows.key(0, {"1": {"hp": 9}, "2": {"hp": 9}}),
		Rows.change(1, {"1": {"hp": 8}}),
		Rows.change(2, {"2": {"hp": 7}}),
		Rows.key(3, {"1": {"hp": 6}, "2": {"hp": 7}}),
		Rows.change(4, {"1": {"hp": 5}}),
		Rows.mark(4, "gone", 2),
		Rows.change(5, {}),
		# Late: a mark and a row written again, for ticks already passed over.
		Rows.mark(1, "gone", 2),
		Rows.key(3, {"1": {"hp": 1}}),
		Rows.change(4, {"1": {"hp": 2}}),
	]).get_string_from_utf8().split("\n")
	var feed: RecordFeed = RecordFeed.new()
	feed.append((lines[0] + "\n" + lines[1] + "\n").to_utf8_buffer())
	var builders: Dictionary = {}
	for line: int in range(2, lines.size()):
		# One builder for each tick, left standing there while the file grows.
		for from: int in builders:
			for to: int in range(from, feed.record.last_tick() + 1):
				var builder: PictureBuilder = PictureBuilder.new(feed.record)
				builder.picture(from)
				_assert_same(builder, feed.record, to)
			_assert_same(builders[from], feed.record, from)
		for tick: int in range(feed.record.first_tick(), feed.record.last_tick() + 1):
			if not builders.has(tick):
				builders[tick] = PictureBuilder.new(feed.record)
				builders[tick].picture(tick)
		feed.append((lines[line] + "\n").to_utf8_buffer())
		for from: int in builders:
			var at: int = feed.record.last_tick()
			_assert_same(builders[from], feed.record, at)
			_assert_same(builders[from], feed.record, from)


func test_a_late_row_for_a_tick_passed_over_is_not_missed() -> void:
	var record: RunRecord = Rows.record([
		Rows.key(0, {"1": {"hp": 9}, "2": {"hp": 9}}),
		Rows.change(1, {}),
		Rows.change(2, {}),
		Rows.change(3, {}),
	])
	var builder: PictureBuilder = PictureBuilder.new(record)
	builder.picture(2)
	record.add_row({"type": "mark", "t": 1, "kind": "gone", "body": 2, "seq": 5})
	assert_array(builder.picture(3).ids()).is_equal([1])
