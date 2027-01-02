extends GdUnitTestSuite
## What is open, the way back, the filters, and the values a panel asks a source for.

const Rows = preload("record_rows_for_tests.gd")

var _told: int = 0


func _source(hp: int = 50) -> Source:
	var rows: Array = [Rows.key(0, {"1": {"hp": hp, "max_hp": 80, "alive": true, "target": null, "gold": 0}})]
	for tick: int in range(1, 6):
		rows.append(Rows.change(tick, {"1": {"hp": hp + tick}}))
	return Source.new(Rows.record(rows))


func _state(source: Source) -> SharedState:
	var state: SharedState = SharedState.new(source.clock)
	_told = 0
	state.opened_changed.connect(func() -> void: _told += 1)
	return state


func test_back_gives_the_thing_and_its_tick() -> void:
	var source: Source = _source()
	var state: SharedState = _state(source)
	source.clock.jump(1)
	state.open(Thing.new(Thing.CREATURE, 1))
	source.clock.jump(3)
	state.open(Thing.new(Thing.BUILDING, 20000))
	source.clock.jump(5)
	state.back()
	assert_bool(state.shown().equals(Thing.new(Thing.CREATURE, 1))).is_true()
	assert_int(source.clock.tick).is_equal(3)
	assert_int(state.opened().size()).is_equal(1)
	assert_int(_told).is_equal(3)


func test_back_on_an_empty_list_does_nothing() -> void:
	var source: Source = _source()
	var state: SharedState = _state(source)
	source.clock.jump(2)
	state.back()
	state.close()
	assert_object(state.shown()).is_null()
	assert_int(source.clock.tick).is_equal(2)
	assert_int(_told).is_equal(0)


func test_an_opened_event_is_left_for_nothing_open_with_the_tick_and_the_map() -> void:
	var source: Source = _source()
	var state: SharedState = _state(source)
	var asked: Array = []
	state.map_middle = func() -> Vector2: return Vector2(7.5, 8.5)
	state.go_to_asked.connect(func(tile: Vector2i) -> void: asked.append(tile))
	state.return_asked.connect(func(middle: Vector2) -> void: asked.append(middle))
	source.clock.jump(5)
	source.clock.play()
	state.open_event(Thing.new(Thing.EVENT, "a"), 2, Vector2i(3, 4))
	assert_bool(source.clock.playing).is_false()
	assert_int(source.clock.tick).is_equal(2)
	state.back()
	assert_object(state.shown()).is_null()
	assert_int(source.clock.tick).is_equal(5)
	assert_array(asked).is_equal([Vector2i(3, 4), Vector2(7.5, 8.5)])
	# Without a known place the map stays, on the way there and back.
	asked.clear()
	state.open_event(Thing.new(Thing.EVENT, "b"), 1)
	state.back()
	assert_array(asked).is_empty()


func test_the_way_back_keeps_at_most_100_steps() -> void:
	var state: SharedState = _state(_source())
	for id: int in 150:
		state.open(Thing.new(Thing.CREATURE, id))
	var steps: int = 0
	while state.can_go_back():
		state.back()
		steps += 1
	assert_int(steps).is_equal(SharedState.STEPS_KEPT)
	assert_int(state.shown().id).is_equal(49)


func test_opening_the_same_thing_twice_tells_once() -> void:
	var state: SharedState = _state(_source())
	state.open(Thing.new(Thing.CREATURE, 1))
	state.open(Thing.new(Thing.CREATURE, 1))
	assert_int(_told).is_equal(1)
	state.back()
	assert_bool(state.shown() != null).is_true()


func test_a_closed_thing_can_be_reached_by_back() -> void:
	var state: SharedState = _state(_source())
	state.open(Thing.new(Thing.PEOPLE, "goblins"))
	state.close()
	assert_object(state.shown()).is_null()
	state.back()
	assert_bool(state.shown().equals(Thing.new(Thing.PEOPLE, "goblins"))).is_true()


func test_the_map_selects_only_a_creature_or_a_building() -> void:
	var state: SharedState = _state(_source())
	assert_object(state.map_selection()).is_null()
	for kind: String in [Thing.CREATURE, Thing.BUILDING]:
		state.open(Thing.new(kind, 1))
		assert_bool(state.map_selection().equals(Thing.new(kind, 1))).is_true()
	for kind: String in [Thing.EVENT, Thing.PEOPLE, Thing.WORLD]:
		state.open(Thing.new(kind, 1))
		assert_object(state.map_selection()).is_null()


func test_a_filter_change_is_told_once() -> void:
	var state: SharedState = _state(_source())
	var names: Array = []
	state.filter_changed.connect(func(filter: String) -> void: names.append(filter))
	assert_bool(state.filter("dead", true)).is_true()
	state.set_filter("dead", false)
	state.set_filter("dead", false)
	assert_bool(state.filter("dead", true)).is_false()
	assert_array(names).is_equal(["dead"])


func test_two_sources_do_not_touch_each_other() -> void:
	var first: Source = _source(10)
	var second: Source = _source(60)
	var first_state: SharedState = _state(first)
	var second_state: SharedState = _state(second)
	second_state.open(Thing.new(Thing.CREATURE, 1))
	first_state.open(Thing.new(Thing.BUILDING, 2))
	first.clock.ticks_per_second = 4.0
	first.clock.play()
	first.clock.advance(0.75)
	assert_int(first.clock.tick).is_equal(3)
	assert_int(second.clock.tick).is_equal(0)
	assert_int(first.picture().fields(1)["hp"]).is_equal(13)
	assert_int(second.picture().fields(1)["hp"]).is_equal(60)
	assert_bool(second_state.shown().equals(Thing.new(Thing.CREATURE, 1))).is_true()


func test_a_missing_field_is_not_recorded_and_not_null_zero_or_false() -> void:
	var source: Source = _source()
	var body: Thing = Thing.new(Thing.CREATURE, 1)
	assert_int(source.value(body, "mood", 0).status).is_equal(FactValue.Status.NOT_RECORDED)
	for name: String in ["target", "gold"]:
		assert_int(source.value(body, name, 0).status).is_equal(FactValue.Status.KNOWN)
	assert_object(source.value(body, "target", 0).data).is_null()
	assert_float(source.value(body, "gold", 0).number()).is_equal(0.0)
	assert_bool(is_nan(source.value(body, "mood", 0).number())).is_true()
	assert_bool(is_nan(source.value(body, "target", 0).number())).is_true()
	assert_bool(source.value(Thing.new(Thing.CREATURE, 9), "hp", 0).is_known()).is_false()


func test_a_number_is_always_a_float() -> void:
	var source: Source = _source()
	var body: Thing = Thing.new(Thing.CREATURE, 1)
	assert_float(source.value(body, "hp", 0).number() / source.value(body, "max_hp", 0).number()).is_equal(0.625)


func test_a_value_is_that_of_the_asked_tick() -> void:
	var source: Source = _source()
	var body: Thing = Thing.new(Thing.CREATURE, 1)
	source.clock.jump(4)
	assert_float(source.value(body, "hp", 2).number()).is_equal(52.0)
	assert_float(source.value(body, "hp", 4).number()).is_equal(54.0)
	assert_bool(source.value(body, "hp", 6).is_known()).is_false()


func test_body_row_facts_buildings_and_peoples_are_readable() -> void:
	var source: Source = Source.new(RecordReader.read_file(Rows.fixture_path("frontier_living_world_42.jsonl")).record)
	assert_bool(source.value(Thing.new(Thing.CREATURE, 18), "kind", 1).is_known()).is_true()
	var hall: Thing = Thing.new(Thing.BUILDING, 20000)
	assert_str(source.value(hall, "kind", 1).data).is_equal("town_hall")
	var peoples: Dictionary = source.record.peoples
	for id: String in peoples:
		assert_str(source.value(Thing.new(Thing.PEOPLE, id), "name", 1).data).is_equal(peoples[id])
	assert_bool(source.value(Thing.new(Thing.EVENT, 1), "name", 1).is_known()).is_false()
