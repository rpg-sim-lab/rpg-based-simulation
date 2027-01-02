extends GdUnitTestSuite
## How the world and its peoples do: the order of the peoples, the day of one people, causes, who kills whom, the
## members and the line, on small records and against a count made straight from a nightly record.

const Rows = preload("record_rows_for_tests.gd")
## A record of a nightly run; looked at only where this host has it.
const NIGHTLY: String = "/data/vboxuser/tmp/viewer-trial/nightly/frontier_living_world__s43.review_record.jsonl.gz"
const DEAD: Dictionary = {"alive": false}


func _body(people: Variant = "a", level: int = 1, hp: int = 10) -> Dictionary:
	return {"alive": true, "faction_id": people, "level": level, "hp": hp, "max_hp": 10, "position": [1, 1]}


func _death(tick: int, body: int, killer: Variant = null, cause: String = "COMBAT") -> Dictionary:
	return {"type": "mark", "t": tick, "kind": "death", "body": body, "cause": cause, "killer": killer}


func _arrival(tick: int, body: int, way: String) -> Dictionary:
	return {"type": "mark", "t": tick, "kind": "arrival", "body": body, "how": {"kind": way}}


func _facts(kinds: Array) -> Array:
	var out: Array = []
	for index: int in kinds.size():
		out.append({"type": "body", "id": index + 1, "kind": kinds[index]})
	return out


## A key of `bodies` at tick 0, then every tick up to `last`: its marks, then its changes from `changes`.
func _source(bodies: Dictionary, last: int, marks: Array = [], changes: Dictionary = {},
		facts: Array = [], day: int = 10) -> Source:
	var rows: Array = facts.duplicate()
	rows.append(Rows.key(0, bodies))
	for tick: int in range(1, last + 1):
		rows.append_array(marks.filter(func(mark: Dictionary) -> bool: return mark["t"] == tick))
		rows.append(Rows.change(tick, changes.get(tick, {})))
	var source: Source = Source.new(Rows.record(rows))
	source.ticks_per_day = day
	return source


func _of(source: Source, people: String, name: String, tick: int) -> FactValue:
	return source.value(Thing.new(Thing.PEOPLE, people), name, tick)


func _world(source: Source, name: String, tick: int) -> FactValue:
	return source.value(Thing.new(Thing.WORLD, null), name, tick)


static func _ids(value: FactValue) -> Array:
	return (value.data as Array).map(func(thing: Thing) -> Variant: return thing.id)


static func _sides(value: FactValue) -> Array:
	var side: Callable = func(held: Variant) -> Variant: return "people " + held.id if held is Thing else held
	return (value.data as Array).map(
		func(row: Dictionary) -> Array: return [side.call(row["killer"]), side.call(row["victim"]), row["count"]])


## Peoples a (loses one), b (two, larger than c), c, d and e (one each), and e dies out early.
func _five() -> Source:
	var bodies: Dictionary = {"1": _body("a"), "2": _body("b"), "3": _body("b"), "4": _body("c"),
		"5": _body("d"), "6": _body("e")}
	return _source(bodies, 30, [_death(2, 6), _death(20, 1)], {2: {"6": DEAD}, 20: {"1": DEAD}})


func test_the_peoples_by_loss_then_size_then_id_and_the_long_gone_last() -> void:
	var source: Source = _five()
	assert_bool(_of(source, "e", "long_gone", 12).data).is_false()
	assert_bool(_of(source, "e", "long_gone", 13).data).is_true()
	assert_array(_ids(_world(source, "peoples", 1))).is_equal(["b", "a", "c", "d", "e"])
	assert_array(_ids(_world(source, "peoples", 2))).is_equal(["e", "b", "a", "c", "d"])
	# Tick 12 is a day after it died out and not yet longer.
	assert_array(_ids(_world(source, "peoples", 12))).is_equal(["b", "a", "c", "d", "e"])
	assert_array(_ids(_world(source, "peoples", 20))).is_equal(["a", "b", "c", "d", "e"])
	assert_array(_ids(_world(source, "peoples", 30))).is_equal(["b", "c", "d", "a", "e"])
	# A tick before a death, asked after a later one.
	assert_array(_ids(_world(source, "peoples", 19))).is_equal(["b", "a", "c", "d", "e"])
	assert_object(_world(source, "peoples", 19).data).is_same(_world(source, "peoples", 19).data)


## a loses two and gains two in the day, b loses one: the change orders them, not the deaths.
func test_the_peoples_stand_in_the_order_of_the_change_shown_beside_them() -> void:
	var source: Source = _source({"1": _body("a"), "2": _body("a"), "3": _body("b"), "4": _body("b")}, 12,
		[_death(2, 1), _death(2, 2), _arrival(3, 5, "BIRTH"), _arrival(3, 6, "BIRTH"), _death(4, 3)],
		{2: {"1": DEAD, "2": DEAD}, 3: {"5": _body("a"), "6": _body("a")}, 4: {"3": DEAD}})
	var peoples: FactValue = _world(source, "peoples", 9)
	assert_array(_ids(peoples)).is_equal(["b", "a"])
	assert_int(peoples.since).is_equal(0)
	assert_int(_of(source, "b", "alive_change", 9).data).is_equal(-1)
	assert_int(_of(source, "b", "alive_change", 9).since).is_equal(0)
	assert_object(_world(source, "peoples", 11).since).is_null()


func test_born_joined_and_died_within_a_day_and_since_when_it_counts() -> void:
	var source: Source = _source({"1": _body()}, 30,
		[_arrival(3, 2, "BIRTH"), _arrival(5, 3, "RISEN"), _arrival(6, 4, "AUTHORED_ARRIVAL"), _death(7, 1),
			_death(9, 2)],
		{3: {"2": _body()}, 5: {"3": _body()}, 6: {"4": _body()}, 7: {"1": DEAD}, 9: {"2": DEAD}})
	var told: Callable = func(tick: int) -> Array:
		return ["born", "joined", "died", "alive"].map(
			func(name: String) -> Variant: return _of(source, "a", name, tick).data)
	assert_array(told.call(9)).is_equal([1, 2, 2, 2])
	assert_int(_of(source, "a", "born", 9).since).is_equal(0)
	assert_object(_of(source, "a", "born", 10).since).is_null()
	assert_array(_ids(_of(source, "a", "lately", 9))).is_equal(["death/9/2", "death/7/1"])
	# The day of tick 13 begins after tick 3, that of tick 17 after tick 7.
	assert_array(told.call(13)).is_equal([0, 2, 2, 2])
	assert_array(told.call(17)).is_equal([0, 0, 1, 2])
	assert_array(_ids(_of(source, "a", "lately", 17))).is_equal(["death/9/2"])


func test_what_is_marked_on_the_first_tick_is_not_counted() -> void:
	var source: Source = Source.new(Rows.record(
		[_arrival(0, 1, "BIRTH"), Rows.key(0, {"1": _body()}), Rows.change(1, {})]))
	assert_int(_of(source, "a", "born", 1).data).is_equal(0)


func test_causes_and_who_kills_whom_with_kinds_for_bodies_without_a_people() -> void:
	var bodies: Dictionary = {"1": _body("a"), "2": _body("a"), "3": _body(""), "4": _body("b"),
		"5": _body("b"), "6": _body(null)}
	var source: Source = _source(bodies, 9,
		[_death(1, 1, 3), _death(2, 2, 3), _death(3, 4, null, "COLD"), _death(4, 5, 6), _death(5, 3, 6)],
		{1: {"1": DEAD}, 2: {"2": DEAD}, 3: {"4": DEAD}, 4: {"5": DEAD}, 5: {"3": DEAD}},
		_facts(["human", "human", "wolf", "human", "human"]))
	assert_array(_world(source, "death_causes", 9).data).is_equal(
		[{"cause": "COMBAT", "count": 4}, {"cause": "COLD", "count": 1}])
	assert_array(_sides(_world(source, "killers", 9))).is_equal(
		[["wolf", "people a", 2], [null, "people b", 1], [null, "wolf", 1]])
	assert_array(_sides(_world(source, "killers", 1))).is_equal([["wolf", "people a", 1]])
	assert_array(_of(source, "b", "death_causes", 9).data).is_equal(
		[{"cause": "COLD", "count": 1}, {"cause": "COMBAT", "count": 1}])


func test_a_body_that_changed_its_people_is_of_the_one_it_had_at_the_event() -> void:
	var source: Source = _source({"1": _body("a"), "2": _body("b")}, 9, [_death(3, 2, 1), _death(7, 1, 2)],
		{3: {"2": DEAD}, 5: {"1": {"faction_id": "c"}}, 7: {"1": DEAD}})
	assert_array(_sides(_world(source, "killers", 9))).is_equal(
		[["people a", "people b", 1], ["people b", "people c", 1]])
	assert_int(_of(source, "c", "died", 9).data).is_equal(1)
	assert_int(_of(source, "a", "died", 9).data).is_equal(0)
	# The tick before the change, after the later ones were noted.
	assert_str(source.record.tally.people_of(1, 4)).is_equal("a")
	assert_str(source.record.tally.people_of(1, 5)).is_equal("c")


func test_a_row_written_again_takes_the_people_of_a_body_back() -> void:
	var record: RunRecord = Rows.record([Rows.key(0, {"1": _body("a")}), Rows.change(1, {"1": {"faction_id": "b"}}),
		Rows.key(1, {"1": _body("a")}), Rows.change(2, {})])
	assert_str(record.tally.people_of(1, 2)).is_equal("a")


func test_the_members_highest_level_first_then_most_full_health_then_id() -> void:
	var source: Source = _source({"1": _body("a", 1, 10), "2": _body("a", 3, 2), "3": _body("a", 3, 9),
		"4": _body("a", 1, 10), "5": {"alive": true, "faction_id": "a"}, "6": _body("b", 9)}, 2, [_death(1, 4)],
		{1: {"4": DEAD}})
	assert_array(_ids(_of(source, "a", "members", 0))).is_equal([3, 2, 1, 4, 5])
	assert_array(_ids(_of(source, "a", "members", 2))).is_equal([3, 2, 1, 5])
	assert_object(_of(source, "a", "members", 2).data).is_same(_of(source, "a", "members", 2).data)


func test_the_line_holds_the_changes_and_the_gaps_up_to_the_tick() -> void:
	var source: Source = Source.new(Rows.record([Rows.key(0, {"1": _body("a")}), Rows.change(1, {"2": _body("b")}),
		Rows.change(2, {}),
		# Tick 3 is missing, so tick 4 cannot be trusted either.
		Rows.change(4, {}), Rows.key(5, {"1": _body("a"), "2": _body("b"), "3": _body("a")}),
		Rows.change(6, {"1": DEAD})]))
	source.ticks_per_day = 2
	var line: NumberLine = _of(source, "b", "alive_line", 6).data
	assert_array([line.from, line.to, Array(line.ticks), Array(line.values), line.gaps]) \
		.is_equal([0, 6, [0, 1], [0, 1], [Vector2i(3, 4)]])
	var all: NumberLine = _world(source, "alive_line", 5).data
	assert_array([all.to, Array(all.ticks), Array(all.values)]).is_equal([5, [0, 1, 5], [1, 2, 3]])
	var early: NumberLine = _world(source, "alive_line", 0).data
	assert_array([Array(early.ticks), Array(early.values), early.gaps]).is_equal([[0], [1], []])
	# In the gap the day is not known; after it a count of none may have missed one.
	assert_bool(_of(source, "a", "died", 3).is_known()).is_false()
	assert_bool(_of(source, "a", "born", 5).is_known()).is_false()
	# The day of tick 6 begins after the gap.
	assert_int(_of(source, "a", "born", 6).data).is_equal(0)
	assert_bool(_of(source, "a", "members", 4).is_known()).is_false()


func test_a_record_without_peoples_records_none() -> void:
	var source: Source = _source({"1": {"alive": true}}, 2)
	for name: String in ["born", "died", "members", "alive_line", "alive"]:
		assert_bool(_of(source, "a", name, 2).is_known()).is_false()
	assert_bool(_world(source, "peoples", 2).is_known()).is_false()
	assert_array(_world(source, "death_causes", 2).data).is_empty()
	assert_array(_world(source, "killers", 2).data).is_empty()


## The rows of the file, read here and not by the core: at each of `ticks` people -> [alive], and of the day that
## ends there people -> [born, joined, died]; and cause -> deaths up to it.
static func _counted_from_the_file(ticks: Array, day: int) -> Dictionary:
	var data: PackedByteArray = FileAccess.get_file_as_bytes(NIGHTLY)
	data = data.decompress_dynamic(RecordReader.MAX_PLAIN_BYTES, FileAccess.COMPRESSION_GZIP)
	var bodies: Dictionary = {}
	var arrivals: Array = []
	var deaths: Array = []
	var out: Dictionary = {}
	for line: String in data.get_string_from_utf8().split("\n", false):
		var row: Dictionary = JSON.parse_string(line)
		var tick: int = int(row.get("t", 0))
		if row["type"] == "mark":
			if row["kind"] == "arrival":
				arrivals.append([tick, str(int(row["body"])), row["how"]["kind"]])
			elif row["kind"] == "death":
				var hazard: Variant = row.get("hazard_kind")
				deaths.append([tick, str(int(row["body"])), hazard if hazard else row["cause"]])
			elif row["kind"] == "gone":
				bodies.erase(str(int(row["body"])))
			continue
		if row["type"] != "key" and row["type"] != "tick":
			continue
		if row["type"] == "key":
			# Who is not in a key is not there; the people of the dead is still asked for.
			for id: String in bodies:
				bodies[id]["there"] = row["bodies"].has(id)
		for id: String in row["bodies"]:
			var body: Dictionary = bodies.get_or_add(id, {"alive": true, "people": {}, "now": ""})
			var fields: Dictionary = row["bodies"][id]
			body["there"] = true
			body["alive"] = fields.get("alive", body["alive"])
			if fields.has("faction_id"):
				body["now"] = str(fields["faction_id"]) if fields["faction_id"] is String else ""
		for id: String in bodies:
			bodies[id]["people"][tick] = bodies[id]["now"]
		if not tick in ticks:
			continue
		var peoples: Dictionary = {}
		for body: Dictionary in bodies.values():
			if body["there"] and body["alive"] and not (body["now"] as String).is_empty():
				peoples.get_or_add(body["now"], [0, 0, 0, 0])[0] += 1
		for arrival: Array in arrivals:
			if arrival[0] > maxi(0, tick - day):
				var of: String = bodies[arrival[1]]["people"][arrival[0]]
				if not of.is_empty():
					peoples.get_or_add(of, [0, 0, 0, 0])[1 if arrival[2] == "BIRTH" else 2] += 1
		var causes: Dictionary = {}
		for death: Array in deaths:
			causes[death[2]] = causes.get(death[2], 0) + 1
			if death[0] > maxi(0, tick - day):
				var of: String = bodies[death[1]]["people"][death[0]]
				if not of.is_empty():
					peoples.get_or_add(of, [0, 0, 0, 0])[3] += 1
		out[tick] = {"peoples": peoples, "causes": causes}
	return out


func test_a_nightly_record_gives_the_numbers_counted_straight_from_its_rows() -> void:
	if not FileAccess.file_exists(NIGHTLY):
		return
	var source: Source = Source.new(RecordReader.read_file(NIGHTLY).record)
	var last: int = source.record.last_tick()
	var ticks: Array = [1000, 3000, last]
	var counted: Dictionary = _counted_from_the_file(ticks, source.ticks_per_day)
	for tick: int in ticks:
		var expected: Dictionary = counted[tick]["peoples"]
		var told: Array = _ids(_world(source, "peoples", tick))
		for people: String in expected:
			assert_array(told).contains([people])
		var lines: PackedStringArray = []
		for people: String in told:
			var numbers: Array = ["alive", "born", "joined", "died"].map(
				func(name: String) -> Variant: return _of(source, people, name, tick).data)
			assert_array([tick, people] + numbers).is_equal([tick, people] + expected.get(people, [0, 0, 0, 0]))
			var start: int = _of(source, people, "alive", maxi(0, tick - source.ticks_per_day)).data
			var line: NumberLine = _of(source, people, "alive_line", tick).data
			assert_int(line.values[-1]).is_equal(numbers[0])
			assert_array(_ids(_of(source, people, "members", tick))).has_size(numbers[0])
			lines.append("%s alive %d born %d joined %d died %d before %d unexplained %d changes %d" % ([people] + numbers
				+ [start, numbers[0] - start - numbers[1] - numbers[2] + numbers[3], line.ticks.size()]))
		print("tick %d\n%s" % [tick, "\n".join(lines)])
		var causes: Dictionary = {}
		for row: Dictionary in _world(source, "death_causes", tick).data:
			causes[row["cause"]] = row["count"]
		assert_dict(causes).is_equal(counted[tick]["causes"])
	print("causes %s" % str(_world(source, "death_causes", last).data))
	print("killers %s" % str(_sides(_world(source, "killers", last))))
	var all: Dictionary = counted[last]["causes"]
	assert_int(all.values().reduce(func(sum: int, count: int) -> int: return sum + count, 0)).is_equal(41)
	assert_int(all["COMBAT"]).is_equal(25)
