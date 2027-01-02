extends GdUnitTestSuite
## The values of a creature and of the world, and the first page of the real lists against a count from the file.

const Rows = preload("../core/record_rows_for_tests.gd")
const Texts: GDScript = preload("res://tools/creature_texts.gd")
const FULL: String = "frontier_living_world_42.jsonl"


func test_a_living_creature_says_who_it_is_and_what_it_wants() -> void:
	var source: Source = Source.new(_record())
	assert_str(_value(source, 1, "name", 0).data.kind).is_equal("wolf")
	assert_str(_value(source, 1, "role", 0).data).is_equal("alpha")
	assert_str(_value(source, 1, "goal_kind", 0).data).is_equal("glim")
	assert_bool(_value(source, 1, "goal_whom", 0).data.equals(Thing.new(Thing.CREATURE, 2))).is_true()
	assert_bool(_value(source, 1, "people_thing", 0).data.equals(Thing.new(Thing.PEOPLE, "a"))).is_true()
	for name: String in ["death_cause", "death_killer", "death_tick"]:
		_assert_empty(_value(source, 1, name, 0))


func test_empty_and_not_recorded_are_never_mixed_up() -> void:
	var source: Source = Source.new(_record())
	for name: String in ["role", "goal_kind", "goal_whom", "people_thing"]:
		_assert_empty(_value(source, 2, name, 0))
	for name: String in ["name", "role", "goal_kind", "goal_whom", "people_thing"]:
		assert_bool(_value(source, 3, name, 0).is_known()).is_false()
	# A body in the picture that is not said to be dead has no death; one that is not there may have had one.
	_assert_empty(_value(source, 3, "death_tick", 0))
	assert_bool(_value(source, 5, "death_tick", 0).is_known()).is_false()


func test_a_dead_creature_says_how_it_died_and_nothing_before_it_did() -> void:
	var source: Source = Source.new(_record())
	_assert_empty(_value(source, 2, "death_cause", 0))
	for tick: int in [1, 2]:
		assert_str(_value(source, 2, "death_cause", tick).data).is_equal("FIRE")
		assert_bool(_value(source, 2, "death_killer", tick).data.equals(Thing.new(Thing.CREATURE, 1))).is_true()
		assert_int(_value(source, 2, "death_tick", tick).data.tick).is_equal(1)
		_assert_empty(_value(source, 2, "goal_kind", tick))
		# What it had when it died.
		assert_int(_value(source, 2, "hp", tick).data).is_equal(0)
		assert_int(_value(source, 2, "gold", tick).data).is_equal(3)


func test_in_a_gap_nothing_of_the_tick_is_known_and_a_death_marked_before_it_still_is() -> void:
	var run: RunRecord = Rows.record([
		Rows.key(0, {"1": {"alive": true, "goal": null}}), Rows.mark(0, "death", 2), Rows.key(2, {})])
	var source: Source = Source.new(run)
	assert_bool(_value(source, 1, "goal_kind", 1).is_known()).is_false()
	assert_bool(_value(source, 1, "death_cause", 1).is_known()).is_false()
	assert_int(_value(source, 2, "death_tick", 1).data.tick).is_equal(0)
	assert_bool(source.value(Thing.new(Thing.WORLD, null), "living", 1).is_known()).is_false()


func test_the_living_are_sorted_by_kind_and_id_and_the_same_list_while_nobody_changes() -> void:
	var source: Source = Source.new(_record())
	var world: Thing = Thing.new(Thing.WORLD, null)
	var first: Array = source.value(world, "living", 0).data
	assert_array(first.map(func(thing: Thing) -> int: return thing.id)).is_equal([3, 2, 1])
	var after: Array = source.value(world, "living", 1).data
	assert_array(after.map(func(thing: Thing) -> int: return thing.id)).is_equal([3, 1])
	assert_bool(is_same(source.value(world, "living", 1).data, after)).is_true()


func test_a_death_that_arrives_in_a_growing_record_is_found() -> void:
	var run: RunRecord = Rows.record([Rows.key(0, {"1": {"alive": true}})])
	var source: Source = Source.new(run)
	_assert_empty(_value(source, 1, "death_tick", 0))
	var seq: int = 1
	for row: Dictionary in [
			{"type": "mark", "t": 1, "kind": "death", "body": 1, "cause": "COMBAT", "killer": null},
			Rows.change(1, {"1": {"alive": false}})]:
		seq += 1
		row["seq"] = seq
		run.add_row(row)
	assert_int(_value(source, 1, "death_tick", 1).data.tick).is_equal(1)
	assert_str(_value(source, 1, "death_cause", 1).data).is_equal("COMBAT")
	_assert_empty(_value(source, 1, "death_killer", 1))


func test_the_page_of_ten_creatures_reads_as_counted_from_the_file() -> void:
	var path: String = Rows.fixture_path(FULL)
	var count: RefCounted = Texts.new(path)
	var source: Source = Source.new(RecordReader.read_file(path).record)
	var panel: ThingPanel = auto_free((load("res://hud/thing_panel.tscn") as PackedScene).instantiate())
	add_child(panel)
	var lists: HudLists = HudLists.read()
	var seen: int = 0
	for tick: int in [count.ticks / 10, count.ticks / 2, count.ticks]:
		var fields: Dictionary = count.fields_at(tick)
		source.clock.jump(tick)
		for id: int in count.ten():
			if fields.has(id):
				panel.show_thing(Thing.new(Thing.CREATURE, id), PanelSource.new(source), lists)
				assert_array(Texts.drawn(panel)).is_equal(count.texts(id, tick, fields[id]))
				seen += 1
	assert_int(seen).is_greater(25)


func test_an_unknown_goal_and_kind_are_shown_plain() -> void:
	var source: Source = Source.new(_record())
	var panel: ThingPanel = auto_free((load("res://hud/thing_panel.tscn") as PackedScene).instantiate())
	add_child(panel)
	var lists: HudLists = HudLists.read()
	source.clock.jump(2)
	panel.show_thing(Thing.new(Thing.CREATURE, 4), PanelSource.new(source), lists)
	var drawn: Array[String] = Texts.drawn(panel)
	assert_str(drawn[0]).is_equal("Sky whale 4")
	assert_array(drawn).contains(["Wants: Sing loud"])


func test_the_change_in_a_day_has_its_sign() -> void:
	var lists: HudLists = HudLists.read()
	var form: HudForm = auto_free(HudForms.make("change"))
	add_child(form)
	for case: Array in [[3, "+3"], [0, "0"], [-2, "-2"]]:
		var values: FormValues = FormValues.new()
		values.value = FactValue.known(case[0])
		form.show_value(lists.facts["alive_change"], values, lists.words)
		assert_str((form.get_node("Shown") as Label).text).is_equal(case[1])


func _value(source: Source, id: int, name: String, tick: int) -> FactValue:
	return source.value(Thing.new(Thing.CREATURE, id), name, tick)


func _assert_empty(value: FactValue) -> void:
	assert_bool(value.is_known()).is_true()
	assert_that(value.data).is_null()


## 1 is a wolf after 2; 2 dies on tick 1; 3 has no body row and no fields; 4 is of an unknown kind.
func _record() -> RunRecord:
	var wants: Dictionary = {"project_kind": "glim", "objective_kind": "x", "target_body": 2}
	return Rows.record([
		{"type": "body", "id": 1, "kind": "wolf", "occupation": "alpha"},
		{"type": "body", "id": 2, "kind": "human", "occupation": null, "max_hp": 10},
		{"type": "body", "id": 4, "kind": "sky_whale"},
		Rows.key(0, {"1": {"alive": true, "faction_id": "a", "goal": wants},
			"2": {"alive": true, "faction_id": null, "goal": null, "hp": 4, "gold": 3}, "3": {}}),
		{"type": "mark", "t": 1, "kind": "death", "body": 2, "cause": "HAZARD", "hazard_kind": "FIRE", "killer": 1},
		Rows.change(1, {"2": {"alive": false, "hp": 0}}),
		Rows.change(2, {"4": {"alive": true, "goal": {"project_kind": "sing_loud", "target_body": null}}}),
	])
