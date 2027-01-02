extends GdUnitTestSuite
## Where the bodies are drawn: outside, on buildings, on the way from the tick before, and what snaps.

const Rows = preload("../core/record_rows_for_tests.gd")
const SHARED: String = "frontier_living_world_42.jsonl"


## A record of one house (id 7) with these rows.
func _record(rows: Array) -> RunRecord:
	var header: Dictionary = Rows.header()
	header["world"] = {"buildings": [{"id": 7, "kind": "inn", "position": [9, 9]}]}
	var lines: PackedStringArray = [JSON.stringify(header)]
	for index: int in rows.size():
		var row: Dictionary = (rows[index] as Dictionary).duplicate()
		row["seq"] = index + 1
		lines.append(JSON.stringify(row))
	return RecordReader.read_bytes("\n".join(lines).to_utf8_buffer()).record


func _at(x: int, y: int, lodged: Variant = null) -> Dictionary:
	return {"position": [x, y], "lodged_in": lodged, "alive": true}


func _placed(places: BodyPlaces, source: Source, tick: int, part: float) -> Dictionary:
	source.clock.jump(tick)
	var before: Callable = func(id: int, name: String) -> FactValue:
		return source.value(Thing.new(Thing.CREATURE, id), name, tick - 1)
	return places.of(source.picture(), before, part)


func _of(rows: Array, tick: int, part: float = 1.0) -> Dictionary:
	var source: Source = Source.new(_record(rows))
	return _placed(BodyPlaces.new(source.record), source, tick, part)


## Body 1 goes from `from` to `to`; where it is drawn half way through the tick.
func _half_way(from: Dictionary, to: Dictionary) -> Vector2:
	var placed: Dictionary = _of([Rows.key(0, {"1": from}), Rows.change(1, {"1": to})], 1, 0.5)
	return placed["bodies"][0]["foot"]


func _foot(x: int, y: int) -> Vector2:
	return Vector2(x * 16 + 8, y * 16 + 16)


func test_a_body_outside_stands_on_its_tile_and_one_in_a_building_is_counted_on_it() -> void:
	var placed: Dictionary = _of([Rows.key(0, {"1": _at(2, 3), "2": _at(9, 9, 7), "3": _at(9, 9, 7)})], 0)
	assert_array(placed["bodies"]).has_size(1)
	assert_vector(placed["bodies"][0]["foot"]).is_equal(_foot(2, 3))
	assert_dict(placed["inside"]).is_equal({7: 2})


func test_two_outside_on_one_tile_are_one_figure_and_a_number() -> void:
	var placed: Dictionary = _of([Rows.key(0, {"4": _at(2, 3), "5": _at(2, 3)})], 0)
	assert_array(placed["bodies"]).has_size(1)
	assert_int(placed["bodies"][0]["id"]).is_equal(4)
	assert_int(placed["bodies"][0]["count"]).is_equal(2)


func test_a_dead_body_is_drawn_on_its_death_tick_and_then_gone() -> void:
	var dead: Dictionary = {"position": [3, 3], "alive": false}
	var rows: Array = [Rows.key(0, {"1": _at(2, 3)}), Rows.change(1, {"1": dead}), Rows.change(2, {})]
	# It fell a step further and does not slide there.
	assert_vector(_of(rows, 1, 0.5)["bodies"][0]["foot"]).is_equal(_foot(3, 3))
	assert_array(_of(rows, 2)["bodies"]).is_empty()


func test_a_gap_has_no_bodies() -> void:
	var placed: Dictionary = _of([Rows.key(0, {"1": _at(2, 3)}), Rows.change(2, {}), Rows.key(3, {})], 1)
	assert_array(placed["bodies"]).is_empty()
	assert_dict(placed["inside"]).is_empty()


func test_an_ordinary_step_is_half_done_after_half_a_tick() -> void:
	assert_vector(_half_way(_at(2, 3), _at(3, 4))).is_equal(_foot(2, 3).lerp(_foot(3, 4), 0.5))


func test_a_birth_snaps() -> void:
	var placed: Dictionary = _of([Rows.key(0, {}), Rows.change(1, {"1": _at(3, 3)})], 1, 0.5)
	assert_vector(placed["bodies"][0]["foot"]).is_equal(_foot(3, 3))


func test_a_longer_way_snaps() -> void:
	assert_vector(_half_way(_at(1, 3), _at(3, 3))).is_equal(_foot(3, 3))


func test_coming_out_of_a_building_snaps() -> void:
	assert_vector(_half_way(_at(2, 3, 7), _at(3, 3))).is_equal(_foot(3, 3))


func test_going_into_a_building_counts_at_once() -> void:
	var placed: Dictionary = _of([Rows.key(0, {"1": _at(2, 3)}), Rows.change(1, {"1": _at(3, 3, 7)})], 1, 0.5)
	assert_array(placed["bodies"]).is_empty()
	assert_dict(placed["inside"]).is_equal({7: 1})


func test_the_first_tick_after_a_gap_snaps() -> void:
	var rows: Array = [Rows.key(0, {"1": _at(2, 3)}), Rows.change(2, {}), Rows.key(3, {"1": _at(3, 3)})]
	assert_vector(_of(rows, 3, 0.5)["bodies"][0]["foot"]).is_equal(_foot(3, 3))


func test_a_body_keeps_looking_left_after_a_step_straight_down() -> void:
	var source: Source = Source.new(_record([Rows.key(0, {"1": _at(3, 3)}),
		Rows.change(1, {"1": _at(2, 3)}), Rows.change(2, {"1": _at(2, 4)}), Rows.change(3, {"1": _at(3, 4)})]))
	var places: BodyPlaces = BodyPlaces.new(source.record)
	var looks: Array = []
	for tick: int in [1, 2, 3]:
		looks.append(_placed(places, source, tick, 1.0)["bodies"][0]["mirrored"])
	assert_array(looks).is_equal([true, true, false])


func test_every_body_of_the_shared_record_is_drawn_or_counted() -> void:
	var source: Source = Source.new(RecordReader.read_file(Rows.fixture_path(SHARED)).record)
	var places: BodyPlaces = BodyPlaces.new(source.record)
	var looked: int = 0
	for tick: int in range(source.record.first_tick(), source.record.last_tick() + 1, 50):
		var placed: Dictionary = _placed(places, source, tick, 1.0)
		var sum: int = 0
		for body: Dictionary in placed["bodies"]:
			sum += body["count"]
		for number: int in placed["inside"].values():
			sum += number
		assert_int(sum).is_equal(source.picture().ids().size())
		looked += sum
	assert_int(looked).is_greater(0)


func test_the_view_shows_the_recorded_tile_paused_and_the_way_there_while_playing() -> void:
	var source: Source = Source.new(_record([Rows.key(0, {"1": _at(2, 3)}), Rows.change(1, {"1": _at(3, 3)}),
		Rows.change(2, {"1": _at(4, 3)}), Rows.change(3, {})]))
	source.clock.ticks_per_second = 4.0
	var view: MapView = auto_free(MapView.new())
	view.setup(source, SharedState.new(source.clock), create_temp_dir("no_art"))
	view.set_zoom(2)
	source.clock.play()
	source.advance(0.25)
	source.advance(0.125)
	view.refresh()
	assert_float(view.objects.bodies[0]["foot"].x).is_equal(_foot(2, 3).lerp(_foot(3, 3), 0.5).x)
	source.clock.pause()
	view.refresh()
	assert_float(view.objects.bodies[0]["foot"].x).is_equal(_foot(3, 3).x)
	# Playing on, it does not go back.
	source.clock.play()
	view.refresh()
	assert_float(view.objects.bodies[0]["foot"].x).is_equal(_foot(3, 3).x)
	source.clock.jump(2)
	view.refresh()
	assert_float(view.objects.bodies[0]["foot"].x).is_equal(_foot(4, 3).x)
