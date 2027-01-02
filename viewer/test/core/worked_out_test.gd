extends GdUnitTestSuite
## Timelines, fights, deaths, numbers alive and the keys.

const Rows = preload("record_rows_for_tests.gd")
const FULL: String = "frontier_living_world_42.jsonl"
const EXPECTED: String = "timelines_expected.json"


func _source(file: String) -> Source:
	return Source.new(RecordReader.read_file(Rows.fixture_path(file)).record)


func _creature(id: int) -> Thing:
	return Thing.new(Thing.CREATURE, id)


func _hit(tick: int, attacker: int, victim: int, damage: int) -> Dictionary:
	return {"type": "mark", "t": tick, "kind": "fight", "attacker": attacker, "victim": victim, "damage": damage}


func _quiet(last: int) -> Array:
	var rows: Array = [Rows.key(0, {"1": {"alive": true}, "2": {"alive": true}})]
	for tick: int in range(1, last + 1):
		rows.append(Rows.change(tick, {}))
	return rows


func test_the_shared_timelines_come_out_line_for_line() -> void:
	var cases: Array = JSON.parse_string(FileAccess.get_file_as_string(Rows.fixture_path(EXPECTED)))
	assert_int(cases.size()).is_equal(5)
	for case: Dictionary in cases:
		var source: Source = _source(case["file"])
		var thing: Thing = _creature(int(case["body"]))
		var last: int = source.record.last_tick()
		assert_str(source.value(thing, "heading", last).data).is_equal(case["heading"])
		var lines: Array = source.value(thing, "timeline", last).data.map(
			func(line: Dictionary) -> String: return line["text"])
		assert_array(lines).is_equal(case["lines"])


func test_a_timeline_at_an_earlier_tick_holds_nothing_later() -> void:
	var source: Source = _source(FULL)
	var lines: Array = source.value(_creature(18), "timeline", 13).data
	assert_int(lines[-1]["tick"]).is_less_equal(13)
	assert_str(lines[-1]["text"]).is_equal("t13 fights human#14: 1 hit(s), 1 dealt, 0 taken")


func test_a_fight_ends_after_the_quiet_ticks_and_pairs_are_apart() -> void:
	var rows: Array = _quiet(40)
	# The second blow of the pair comes 15 ticks after the first, the third 16 after the second.
	rows.append_array([_hit(1, 1, 2, 5), _hit(1, 3, 4, 7), _hit(16, 2, 1, 2), _hit(32, 1, 2, 1)])
	var found: Array[Fight] = Fights.of(Rows.record(rows), 40)
	assert_int(found.size()).is_equal(3)
	assert_array([found[0].first, found[0].last, found[0].hits]).is_equal([1, 16, 2])
	assert_array([found[0].dealt_by(1), found[0].dealt_by(2)]).is_equal([5, 2])
	assert_array(found[1].pair).is_equal([3, 4])
	assert_int(found[2].first).is_equal(32)
	assert_int(Fights.of(Rows.record(rows), 15)[0].hits).is_equal(1)
	# The timeline's shorter stretch, asked for, parts the first two as well.
	assert_int(Fights.of(Rows.record(rows), 40, Moments.WEB_PAGE_QUIET_TICKS).size()).is_equal(4)


func test_a_gap_cuts_a_fight() -> void:
	var rows: Array = [Rows.key(0, {}), Rows.change(1, {}), _hit(1, 1, 2, 5),
		Rows.key(3, {}), _hit(3, 1, 2, 5)]
	var found: Array[Fight] = Fights.of(Rows.record(rows), 3)
	assert_int(found.size()).is_equal(2)
	assert_bool(found[0].cut_by_gap).is_true()
	assert_bool(found[1].cut_by_gap).is_false()


func test_deaths_with_a_killer_without_one_and_by_a_hazard() -> void:
	var rows: Array = [Rows.key(0, {"1": {"alive": true, "position": [2, 3]}, "2": {"alive": true}}),
		{"type": "mark", "t": 1, "kind": "death", "body": 1, "cause": "COMBAT", "killer": 2},
		Rows.change(1, {"1": {"alive": false}}),
		{"type": "mark", "t": 2, "kind": "death", "body": 3, "cause": "HAZARD", "killer": null,
			"hazard_kind": "FIRE"},
		Rows.change(2, {})]
	var source: Source = Source.new(Rows.record(rows))
	var death: Death = source.value(_creature(1), "death", 2).data
	assert_int(death.killer.data).is_equal(2)
	assert_array(death.place.data).is_equal([2, 3])
	assert_bool(death.hazard.is_known()).is_false()
	var other: Death = source.value(_creature(3), "death", 2).data
	assert_bool(other.killer.is_known()).is_true()
	assert_object(other.killer.data).is_null()
	assert_str(other.hazard.data).is_equal("FIRE")
	assert_bool(other.place.is_known()).is_false()
	assert_int(source.value(_creature(2), "kills", 2).data.size()).is_equal(1)
	assert_object(source.value(_creature(2), "death", 2).data).is_null()
	assert_bool(source.value(_creature(2), "death", 2).is_known()).is_true()
	assert_int(source.value(Thing.new(Thing.WORLD, 0), "deaths", 1).data.size()).is_equal(1)


func test_none_found_across_a_gap_is_not_recorded() -> void:
	var source: Source = _source("hole.jsonl")
	var world: Thing = Thing.new(Thing.WORLD, 0)
	assert_bool(source.value(_creature(999), "kills", 20).is_known()).is_true()
	assert_bool(source.value(_creature(999), "kills", 40).is_known()).is_false()
	assert_bool(source.value(world, "alive", 30).is_known()).is_false()


func test_the_number_alive_is_the_count_of_the_key_rows() -> void:
	var source: Source = _source("frontier_living_world_42_peoples.jsonl")
	var record: RunRecord = source.record
	var keys: Array = range(record.first_tick(), record.last_tick() + 1).filter(
		func(tick: int) -> bool: return record.is_key(tick))
	for tick: int in [keys[0], keys[keys.size() / 2], keys[-1]]:
		var count: int = 0
		var of_people: Dictionary = {}
		for fields: Dictionary in record.rows_at(tick).values():
			if fields["alive"]:
				count += 1
				var people: String = str(fields["faction_id"])
				of_people[people] = of_people.get(people, 0) + 1
		assert_int(source.value(Thing.new(Thing.WORLD, 0), "alive", tick).data).is_equal(count)
		for people: String in record.peoples:
			assert_int(source.value(Thing.new(Thing.PEOPLE, people), "alive", tick).data) \
				.is_equal(of_people.get(people, 0))


func test_the_change_in_a_day_and_what_it_cannot_know() -> void:
	var run: RunRecord = Rows.record([
		Rows.key(0, {"1": {"alive": true, "faction_id": "a"}, "2": {"alive": true, "faction_id": "a"}}),
		Rows.change(1, {"2": {"alive": false}}),
		Rows.change(2, {})])
	var source: Source = Source.new(run)
	var people: Thing = Thing.new(Thing.PEOPLE, "a")
	assert_int(source.ticks_per_day).is_equal(Source.TICKS_PER_DAY)
	source.ticks_per_day = 2
	assert_int(source.value(people, "alive_change", 2).data).is_equal(-1)
	assert_object(source.value(people, "alive_change", 2).since).is_null()
	# The first day is shorter than a day: counted from the first tick, and it says so.
	assert_int(source.value(people, "alive_change", 1).since).is_equal(0)
	var old: Source = Source.new(Rows.record([Rows.key(0, {"1": {"alive": true}})]))
	assert_bool(old.value(people, "alive", 0).is_known()).is_false()


func test_every_key_of_the_list_is_a_key() -> void:
	var keys: Dictionary = KeyList.read()
	assert_int(keys.size()).is_greater(5)
	for action: String in keys:
		assert_int(keys[action]).override_failure_message(action).is_not_equal(KEY_NONE)
	assert_int(keys.values().size()).is_equal(keys.values().reduce(
		func(seen: Dictionary, key: int) -> Dictionary:
			seen[key] = true
			return seen, {}).size())
