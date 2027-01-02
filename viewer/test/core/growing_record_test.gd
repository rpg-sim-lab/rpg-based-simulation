extends GdUnitTestSuite
## A file that grows, fed in pieces cut anywhere, gives the same record as the file read at once.

const Rows = preload("record_rows_for_tests.gd")
const FULL: String = "frontier_living_world_42.jsonl"


func _fed(data: PackedByteArray, piece: int) -> RecordFeed:
	var feed: RecordFeed = RecordFeed.new()
	var at: int = 0
	while at < data.size():
		feed.append(data.slice(at, at + piece))
		at += piece
	return feed


func _line(row: Dictionary, seq: int) -> PackedByteArray:
	var numbered: Dictionary = row.duplicate()
	numbered["seq"] = seq
	return (JSON.stringify(numbered) + "\n").to_utf8_buffer()


func test_a_file_fed_in_pieces_gives_the_same_pictures() -> void:
	var data: PackedByteArray = FileAccess.get_file_as_bytes(Rows.fixture_path(FULL))
	var whole: RunRecord = RecordReader.read_bytes(data).record
	var expected: PictureBuilder = PictureBuilder.new(whole)
	for piece: int in [1, 7, 4096]:
		var record: RunRecord = _fed(data, piece).record
		assert_array(record.problems()).is_equal(whole.problems())
		assert_bool(record.is_closed()).is_true()
		assert_int(record.first_tick()).is_equal(whole.first_tick())
		assert_int(record.last_tick()).is_equal(whole.last_tick())
		var builder: PictureBuilder = PictureBuilder.new(record)
		for tick: int in range(whole.first_tick(), whole.last_tick() + 1):
			assert_dict(builder.picture(tick).bodies()).is_equal(expected.picture(tick).bodies())
			assert_array(builder.picture(tick).marks).is_equal(expected.picture(tick).marks)


func test_now_moves_as_rows_arrive_and_a_half_line_waits() -> void:
	var feed: RecordFeed = RecordFeed.new()
	var first: PackedByteArray = Rows.bytes([Rows.key(0, {"1": {"hp": 5}})])
	feed.append(first.slice(0, 10))
	assert_object(feed.record).is_null()
	assert_str(feed.refusal).is_empty()
	feed.append(first.slice(10) + "\n".to_utf8_buffer())
	var next: PackedByteArray = _line(Rows.change(1, {"1": {"hp": 4}}), 2)
	feed.append(next.slice(0, 12))
	assert_int(feed.record.last_tick()).is_equal(0)
	assert_array(feed.record.problems()).is_equal(
		["the record is not closed: the run is still going or stopped badly"])
	feed.append(next.slice(12))
	assert_int(feed.record.last_tick()).is_equal(1)
	assert_int(feed.record.bad_lines).is_equal(0)


func test_a_picture_already_given_is_right_again_when_more_rows_arrive() -> void:
	var feed: RecordFeed = RecordFeed.new()
	feed.append(Rows.bytes([
		Rows.key(0, {"1": {"hp": 5}, "2": {"hp": 5}}),
		Rows.change(1, {"1": {"hp": 4}}),
	]) + "\n".to_utf8_buffer())
	var builder: PictureBuilder = PictureBuilder.new(feed.record)
	var before: WorldPicture = builder.picture(1)
	feed.append(_line(Rows.mark(1, "gone", 2), 3))
	assert_array(before.marks).is_empty()
	assert_array(builder.picture(1).ids()).is_equal([1])
	assert_int(builder.picture(1).marks.size()).is_equal(1)
	feed.append(_line(Rows.mark(1, "comet", 1), 4))
	feed.append(_line(Rows.change(2, {}), 5))
	assert_array(builder.picture(2).ids()).is_equal([1])
	assert_int(builder.picture(1).marks.size()).is_equal(2)


func test_a_wrong_first_line_is_refused_and_too_much_is_refused() -> void:
	var feed: RecordFeed = RecordFeed.new()
	feed.append("{\"type\": \"header\", \"schema\": 2}\n".to_utf8_buffer())
	assert_str(feed.refusal).contains("Schema version 2")
	assert_object(feed.record).is_null()
	var small: RecordFeed = RecordFeed.new(100)
	small.append(Rows.bytes([Rows.key(0, {})]) + "\n".to_utf8_buffer())
	assert_str(small.refusal).contains("too big")
