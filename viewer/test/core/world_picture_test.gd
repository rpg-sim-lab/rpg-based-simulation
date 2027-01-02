extends GdUnitTestSuite
## The picture of a tick: the same by any way to it, and the rules for who is in it.

const Rows = preload("record_rows_for_tests.gd")


func _in_order(record: RunRecord) -> Array:
	var builder: PictureBuilder = PictureBuilder.new(record)
	var out: Array = []
	for tick: int in range(record.first_tick(), record.last_tick() + 1):
		out.append(builder.picture(tick))
	return out


func test_every_tick_in_order_equals_the_same_tick_by_a_jump() -> void:
	for file: String in ["frontier_living_world_42.jsonl", "hole.jsonl"]:
		var record: RunRecord = RecordReader.read_file(Rows.fixture_path(file)).record
		var read_in_order: Array = _in_order(record)
		var jumper: PictureBuilder = PictureBuilder.new(record)
		var first: int = record.first_tick()
		var count: int = read_in_order.size()
		assert_int(count).is_greater(20)
		var order: Array = [40, 23, 23, 21, 20, 39, 24, 40, first, first + 1]
		for step: int in count:
			order.append(first + (step * 17) % count)
		for tick: int in order:
			var jumped: WorldPicture = jumper.picture(tick)
			var read: WorldPicture = read_in_order[tick - first]
			assert_bool(jumped.is_gap).is_equal(read.is_gap)
			assert_dict(jumped.bodies()).is_equal(read.bodies())
			assert_dict(PictureBuilder.new(record).picture(tick).bodies()).is_equal(read.bodies())


func test_the_picture_holds_what_the_record_says() -> void:
	var record: RunRecord = RecordReader.read_file(Rows.fixture_path("frontier_living_world_42.jsonl")).record
	var builder: PictureBuilder = PictureBuilder.new(record)
	assert_array(builder.picture(1).fields(18)["target"]).is_equal([66, 45])
	assert_array(builder.picture(25).fields(56)["target"]).is_equal([87.5, 50])
	assert_int(builder.picture(37).fields(18)["gold"]).is_equal(0)
	assert_bool(builder.picture(37).fields(18)["alive"]).is_false()
	assert_bool(builder.picture(38).has_body(18)).is_false()


func test_a_body_is_there_on_its_death_tick_and_not_after() -> void:
	var record: RunRecord = Rows.record([
		Rows.key(0, {"1": {"alive": true, "hp": 5}, "2": {"alive": true}}),
		Rows.change(1, {"1": {"alive": false, "hp": 0}}),
		Rows.change(2, {}),
	])
	var builder: PictureBuilder = PictureBuilder.new(record)
	assert_dict(builder.picture(1).fields(1)).is_equal({"alive": false, "hp": 0})
	assert_array(builder.picture(2).ids()).is_equal([2])


func test_a_gone_body_is_not_there_after_its_mark() -> void:
	var record: RunRecord = Rows.record([
		Rows.key(0, {"1": {"alive": true}, "2": {"alive": true}}),
		Rows.mark(1, "gone", 1),
		Rows.change(1, {}),
		Rows.change(2, {}),
	])
	var builder: PictureBuilder = PictureBuilder.new(record)
	assert_array(builder.picture(0).ids()).is_equal([1, 2])
	assert_array(builder.picture(1).ids()).is_equal([2])
	assert_array(builder.picture(2).ids()).is_equal([2])


func test_a_body_absent_from_a_key_is_gone() -> void:
	var record: RunRecord = Rows.record([
		Rows.key(0, {"1": {"hp": 5}, "2": {"hp": 5}}),
		Rows.key(1, {"2": {"hp": 5}}),
		Rows.change(2, {}),
	])
	var builder: PictureBuilder = PictureBuilder.new(record)
	builder.picture(0)
	assert_array(builder.picture(1).ids()).is_equal([2])
	assert_array(builder.picture(2).ids()).is_equal([2])


func test_a_missing_seq_drops_changes_until_the_next_key() -> void:
	var lines: PackedStringArray = Rows.bytes([
		Rows.key(0, {"1": {"hp": 5}}),
		Rows.change(1, {"1": {"hp": 4}}),
		Rows.change(2, {"1": {"hp": 3}}),
		Rows.key(3, {"1": {"hp": 2}}),
	]).get_string_from_utf8().split("\n")
	lines.remove_at(2)
	var record: RunRecord = RecordReader.read_bytes("\n".join(lines).to_utf8_buffer()).record
	assert_array(record.gaps()).is_equal([Vector2i(1, 2)])
	var builder: PictureBuilder = PictureBuilder.new(record)
	assert_bool(builder.picture(2).is_gap).is_true()
	assert_int(builder.picture(3).fields(1)["hp"]).is_equal(2)


func test_what_is_unknown_changes_nothing_and_stays_readable() -> void:
	var record: RunRecord = Rows.record([
		Rows.key(0, {"1": {"hp": 5, "mood": "glad"}}),
		{"type": "weather", "t": 1, "rain": 3},
		Rows.mark(1, "comet", 1),
		Rows.change(1, {"1": {"hp": 4}}),
	])
	assert_array(record.gaps()).is_empty()
	var picture: WorldPicture = PictureBuilder.new(record).picture(1)
	assert_dict(picture.fields(1)).is_equal({"hp": 4, "mood": "glad"})
	assert_int(picture.marks.size()).is_equal(1)


func test_a_picture_cannot_change_the_record() -> void:
	var record: RunRecord = Rows.record([Rows.key(0, {"1": {"hp": 5}}), Rows.change(1, {"1": {"hp": 4}})])
	var builder: PictureBuilder = PictureBuilder.new(record)
	for tick: int in [0, 1]:
		assert_bool(builder.picture(tick).bodies().is_read_only()).is_true()
		assert_bool(builder.picture(tick).fields(1).is_read_only()).is_true()
