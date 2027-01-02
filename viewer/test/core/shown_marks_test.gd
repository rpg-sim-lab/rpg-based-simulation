extends GdUnitTestSuite
## Which fight and death marks show at a tick.

const Rows = preload("record_rows_for_tests.gd")
const SHARED: String = "frontier_living_world_42.jsonl"
## A record of a nightly run; looked at only where this host has it.
const NIGHTLY: String = "/data/vboxuser/tmp/viewer-trial/nightly/frontier_living_world__s43.review_record.jsonl.gz"


static func _fight(tick: int, attacker: int, victim: int) -> Dictionary:
	return {"type": "mark", "t": tick, "kind": "fight", "attacker": attacker, "victim": victim, "damage": 1}


static func _at(x: int, y: int) -> Dictionary:
	return {"position": [x, y]}


static func _marks(record: RunRecord) -> ShownMarks:
	return ShownMarks.new(record, 3, 5)


## "kind x y" of each mark of a tick, sorted.
static func _told(marks: ShownMarks, tick: int) -> Array:
	var out: Array = marks.at(tick).map(func(mark: Dictionary) -> String:
		return "%s %d %d" % [mark["kind"], mark["tile"].x, mark["tile"].y])
	out.sort()
	return out


## The tiles are those the whole picture of the tick gives, which is another way through the rows.
func _check_every_row(path: String) -> void:
	var record: RunRecord = RecordReader.read_file(path).record
	var builder: PictureBuilder = PictureBuilder.new(record)
	var marks: ShownMarks = ShownMarks.new(record, 8, 20)
	var rows: int = 0
	for tick: int in record.mark_ticks():
		if not record.is_recorded(tick):
			continue
		var expected: Dictionary = {}
		var picture: WorldPicture = builder.picture(tick)
		for row: Dictionary in record.marks_at(tick):
			var kind: String = str(row.get("kind"))
			if not kind in [ShownMarks.FIGHT, ShownMarks.DEATH]:
				continue
			var body: int = row.get("body" if kind == ShownMarks.DEATH else "victim")
			var position: Array = picture.fields(body)["position"]
			var tile: Vector2i = Vector2i(int(position[0]), int(position[1]))
			if kind == ShownMarks.DEATH or not expected.has(tile):
				expected[tile] = kind
			rows += 1
		var shown: Dictionary = {}
		var of_now: Array = []
		for mark: Dictionary in marks.at(tick):
			shown[mark["tile"]] = mark["kind"]
			if mark["tick"] == tick:
				of_now.append(mark["tile"])
		for tile: Vector2i in expected:
			# A death of some ticks ago keeps its tile before a fight of now.
			assert_bool(shown.get(tile) == expected[tile] or shown.get(tile) == ShownMarks.DEATH) \
				.override_failure_message("tick %d, %s %s: %s" % [tick, expected[tile], tile, shown]).is_true()
		for tile: Vector2i in of_now:
			assert_bool(expected.has(tile)).is_true()
	assert_int(rows).is_greater(0)


func test_every_mark_row_of_a_record_stands_at_the_tile_of_its_body() -> void:
	_check_every_row(Rows.fixture_path(SHARED))
	if FileAccess.file_exists(NIGHTLY):
		_check_every_row(NIGHTLY)


func test_playing_stepping_back_and_jumping_give_the_same() -> void:
	var record: RunRecord = RecordReader.read_file(Rows.fixture_path(SHARED)).record
	var ticks: Array = range(record.first_tick(), record.last_tick() + 1)
	var playing: ShownMarks = _marks(record)
	var forward: Array = ticks.map(func(tick: int) -> Array: return _told(playing, tick))
	var backward: Array = []
	for index: int in range(ticks.size() - 1, -1, -1):
		backward.push_front(_told(playing, ticks[index]))
	assert_array(backward).is_equal(forward)
	for index: int in range(0, ticks.size(), 17):
		assert_array(_told(_marks(record), ticks[index])).is_equal(forward[index])


func test_a_mark_stands_for_its_ticks_from_the_last_blow_of_its_pair() -> void:
	var record: RunRecord = Rows.record([
		Rows.key(0, {"1": _at(1, 1), "2": _at(2, 1), "3": _at(7, 7)}),
		_fight(1, 1, 2), Rows.change(1, {}),
		_fight(2, 1, 2), Rows.change(2, {"2": _at(3, 1)}),
		Rows.mark(3, "death", 3), Rows.change(3, {}),
		Rows.change(4, {}), Rows.change(5, {}), Rows.change(6, {}), Rows.change(7, {}), Rows.change(8, {})])
	var marks: ShownMarks = _marks(record)
	assert_array(_told(marks, 0)).is_empty()
	assert_array(_told(marks, 1)).is_equal(["fight 2 1"])
	# The later blow takes the mark along.
	assert_array(_told(marks, 2)).is_equal(["fight 3 1"])
	assert_array(_told(marks, 4)).is_equal(["death 7 7", "fight 3 1"])
	assert_array(_told(marks, 5)).is_equal(["death 7 7"])
	assert_array(_told(marks, 7)).is_equal(["death 7 7"])
	assert_array(_told(marks, 8)).is_empty()


func test_a_gap_shows_nothing_and_no_mark_of_before_it_comes_back() -> void:
	var record: RunRecord = Rows.record([
		Rows.key(0, {"1": _at(1, 1), "2": _at(2, 1), "3": _at(7, 7)}),
		_fight(1, 1, 2), Rows.mark(1, "death", 3), Rows.change(1, {}),
		Rows.change(3, {}),
		Rows.key(4, {"1": _at(1, 1), "2": _at(2, 1)})])
	var marks: ShownMarks = _marks(record)
	assert_array(_told(marks, 1)).is_equal(["death 7 7", "fight 2 1"])
	assert_array(_told(marks, 2)).is_empty()
	assert_array(_told(marks, 3)).is_empty()
	assert_array(_told(marks, 4)).is_empty()


func test_one_mark_a_tile_the_death_first_and_none_for_an_unknown_tile() -> void:
	var record: RunRecord = Rows.record([
		Rows.key(0, {"1": _at(1, 1), "2": _at(2, 1), "3": _at(2, 1), "4": _at(5, 5), "5": _at(6, 5)}),
		_fight(1, 1, 2), _fight(1, 1, 3), _fight(1, 4, 5), _fight(1, 5, 4), _fight(1, 1, 9),
		Rows.change(1, {}),
		Rows.mark(2, "death", 3), Rows.change(2, {}),
		_fight(3, 1, 2), Rows.change(3, {})])
	var marks: ShownMarks = _marks(record)
	# Two victims on one tile are one mark; two who strike each other are both victims.
	assert_array(_told(marks, 1)).is_equal(["fight 2 1", "fight 5 5", "fight 6 5"])
	assert_array(_told(marks, 2)).is_equal(["death 2 1", "fight 5 5", "fight 6 5"])
	assert_array(_told(marks, 3)).contains(["death 2 1"]).not_contains(["fight 2 1"])
