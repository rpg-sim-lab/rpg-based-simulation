extends GdUnitTestSuite
## Reading the shared records: what is read, what is refused and what is named as wrong.

const Rows = preload("record_rows_for_tests.gd")
const FULL: String = "frontier_living_world_42.jsonl"
const NOT_CLOSED: String = "the record is not closed: the run is still going or stopped badly"


func _read(file: String) -> RunRecord:
	var result: RecordReader.Result = RecordReader.read_file(Rows.fixture_path(file))
	assert_str(result.refusal).is_empty()
	return result.record


func test_a_whole_record_has_no_problem_and_whole_numbers() -> void:
	var record: RunRecord = _read(FULL)
	assert_array(record.problems()).is_empty()
	assert_int(record.first_tick()).is_equal(0)
	assert_int(record.last_tick()).is_equal(40)
	assert_str(record.body_facts(18).get("kind")).is_equal("human")
	assert_str(record.body_facts(56).get("kind")).is_equal("wolf")
	var picture: WorldPicture = PictureBuilder.new(record).picture(0)
	for id: Variant in picture.ids():
		assert_int(typeof(id)).is_equal(TYPE_INT)
	assert_array(picture.fields(18).get("position")).is_equal([66, 59])
	assert_int(typeof(picture.fields(18)["position"][0])).is_equal(TYPE_INT)
	assert_int(typeof(picture.fields(18)["hp"])).is_equal(TYPE_INT)
	assert_int(typeof(record.body_facts(18)["birth_tick"])).is_equal(TYPE_INT)


func test_the_static_world_is_read() -> void:
	var world: StaticWorld = _read(FULL).static_world
	assert_int(world.width).is_greater(0)
	assert_int(world.terrain.size()).is_equal(world.width * world.height)
	assert_array(world.buildings).is_not_empty()
	assert_array(world.nodes).is_not_empty()
	assert_array(world.places).is_not_empty()


func test_terrain_runs_fill_the_tiles_row_by_row() -> void:
	var world: StaticWorld = StaticWorld.new(
		{"terrain": {"width": 3, "height": 2, "names": ["plain", "road"], "runs": [0, 2, -1, 1, 1, 3]}}
	)
	assert_array(Array(world.terrain)).is_equal([0, 0, -1, 1, 1, 1])
	assert_str(world.terrain_at(0, 1)).is_equal("road")
	assert_str(world.terrain_at(2, 0)).is_empty()
	assert_str(world.terrain_at(3, 0)).is_empty()


func test_a_hole_is_a_gap_up_to_the_next_key() -> void:
	var record: RunRecord = _read("hole.jsonl")
	assert_array(record.problems()).contains(["ticks 25 to 39 missing"])
	var builder: PictureBuilder = PictureBuilder.new(record)
	for tick: int in range(25, 40):
		assert_bool(builder.picture(tick).is_gap).is_true()
		assert_array(builder.picture(tick).ids()).is_empty()
	assert_bool(builder.picture(24).is_gap).is_false()
	assert_bool(builder.picture(40).is_gap).is_false()


func test_a_record_stopped_at_its_size_cap_says_so_and_reads_to_the_end() -> void:
	var record: RunRecord = _read("size_cap.jsonl")
	assert_array(record.problems()).contains(["the record stopped at its size cap at tick 40"])
	assert_array(record.gaps()).is_empty()
	assert_int(record.last_tick()).is_equal(40)


func test_a_record_without_footer_says_so_and_reads() -> void:
	var record: RunRecord = _read("unclosed.jsonl")
	assert_array(record.problems()).contains([NOT_CLOSED])
	assert_array(record.gaps()).is_empty()
	assert_int(record.last_tick()).is_greater(0)
	assert_bool(PictureBuilder.new(record).picture(record.last_tick()).is_gap).is_false()


func test_another_schema_is_refused_with_its_number() -> void:
	var result: RecordReader.Result = RecordReader.read_file(Rows.fixture_path("wrong_schema.jsonl"))
	assert_object(result.record).is_null()
	assert_str(result.refusal).is_equal("Schema version 2: this viewer reads version 1.")


func test_what_is_no_record_is_refused() -> void:
	var footer: PackedByteArray = '{"type":"footer","seq":1,"t":0}\n'.to_utf8_buffer()
	assert_str(RecordReader.read_bytes(footer).refusal).contains("only a footer")
	for text: String in ["", "not a record\n", '{"type":"key","t":0,"bodies":{}}\n']:
		var result: RecordReader.Result = RecordReader.read_bytes(text.to_utf8_buffer())
		assert_object(result.record).is_null()
		assert_str(result.refusal).contains("not a review record")
	assert_str(RecordReader.read_file(Rows.fixture_path("no_such_file.jsonl")).refusal).contains("cannot be opened")


func test_a_record_above_the_size_limit_is_refused() -> void:
	var path: String = Rows.fixture_path(FULL)
	assert_str(RecordReader.read_file(path, 1024).refusal).contains("too big")
	var packed: PackedByteArray = FileAccess.get_file_as_bytes(path).compress(FileAccess.COMPRESSION_GZIP)
	assert_str(RecordReader.read_bytes(packed, packed.size() + 1).refusal).contains("too big")
	assert_int(RecordReader.MAX_PLAIN_BYTES).is_equal(210 * 1024 * 1024)


func test_the_packed_form_gives_the_same_record() -> void:
	var plain: RunRecord = _read(FULL)
	var bytes: PackedByteArray = FileAccess.get_file_as_bytes(Rows.fixture_path(FULL))
	var packed: RunRecord = RecordReader.read_bytes(bytes.compress(FileAccess.COMPRESSION_GZIP)).record
	assert_array(packed.problems()).is_empty()
	assert_int(packed.last_tick()).is_equal(plain.last_tick())
	var from_plain: PictureBuilder = PictureBuilder.new(plain)
	var from_packed: PictureBuilder = PictureBuilder.new(packed)
	for tick: int in range(0, plain.last_tick() + 1):
		assert_dict(from_packed.picture(tick).bodies()).is_equal(from_plain.picture(tick).bodies())
		assert_array(from_packed.picture(tick).marks).is_equal(from_plain.picture(tick).marks)


func test_bad_lines_are_counted_and_the_rest_is_read() -> void:
	var lines: PackedStringArray = Rows.bytes([Rows.key(0, {"1": {"hp": 5}})]).get_string_from_utf8().split("\n")
	lines.append('{"type":"tick","t":1,"bod')
	lines.append("7")
	lines.append('{"type":"tick","t":1,"seq":2}')
	lines.append('{"type":"tick","t":1,"seq":2,"bodies":{"1":{"hp":4}}}')
	var record: RunRecord = RecordReader.read_bytes("\n".join(lines).to_utf8_buffer()).record
	assert_array(record.problems()).contains(["3 unreadable line(s)"])
	assert_int(PictureBuilder.new(record).picture(1).fields(1)["hp"]).is_equal(4)


func test_losses_counted_by_the_footer_are_named() -> void:
	var footer: Dictionary = {"type": "footer", "t": 2, "reason": "shutdown", "dropped": 2, "errors": 0}
	var record: RunRecord = Rows.record([Rows.key(0, {}), footer])
	assert_array(record.problems()).is_equal(
		PackedStringArray(["the footer counts dropped = 2", "ticks 1 to 2 missing"])
	)
