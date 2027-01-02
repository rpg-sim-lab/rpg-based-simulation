extends GdUnitTestSuite
## The events worked out from a record, the tally behind them, their weight and what led to them.

const Rows = preload("record_rows_for_tests.gd")
## A record of a nightly run; looked at only where this host has it.
const NIGHTLY: String = "/data/vboxuser/tmp/viewer-trial/nightly/frontier_living_world__s43.review_record.jsonl.gz"


func _hit(tick: int, attacker: int, victim: int, damage: int = 1) -> Dictionary:
	return {"type": "mark", "t": tick, "kind": "fight", "attacker": attacker, "victim": victim, "damage": damage}


func _death(tick: int, body: int, killer: Variant = null) -> Dictionary:
	return {"type": "mark", "t": tick, "kind": "death", "body": body, "cause": "COMBAT", "killer": killer}


func _body(people: String = "a", level: int = 1) -> Dictionary:
	return {"alive": true, "faction_id": people, "level": level, "position": [1, 1]}


const DEAD: Dictionary = {"alive": false}


## A key of `bodies` at tick 0, then every tick up to `last`: its marks, then its changes from `changes`.
func _run(bodies: Dictionary, last: int, marks: Array = [], changes: Dictionary = {},
		facts: Array = []) -> Array:
	var rows: Array = facts.duplicate()
	rows.append(Rows.key(0, bodies))
	for tick: int in range(1, last + 1):
		rows.append_array(marks.filter(func(mark: Dictionary) -> bool: return mark["t"] == tick))
		rows.append(Rows.change(tick, changes.get(tick, {})))
	return rows


func _events(rows: Array) -> Events:
	return Events.new(Rows.record(rows))


static func _ids(list: Array[WorldEvent]) -> Array:
	return list.map(func(event: WorldEvent) -> String: return event.id)


static func _lines(list: Array[WorldEvent]) -> Array:
	return list.map(func(event: WorldEvent) -> String: return "%s %d %s %s %s %s" % [
		event.id, event.known_to, event.who, event.whom, event.blows.size(), event.damage])


## The number alive of the tally at `ticks` against counting the picture there.
func _assert_counted(record: RunRecord, ticks: Array) -> void:
	var builder: PictureBuilder = PictureBuilder.new(record)
	var peoples: Array = [""]
	peoples.append_array(record.peoples.keys() if not record.peoples.is_empty() else ["a", "b"])
	for tick: int in ticks:
		var picture: WorldPicture = builder.picture(tick)
		for people: String in peoples:
			var told: FactValue = record.tally.alive(record, tick, people)
			var counted: FactValue = Changes.alive(picture, people)
			assert_array([tick, people, told.status, told.data]) \
				.is_equal([tick, people, counted.status, counted.data])


func _tenths(record: RunRecord) -> Array:
	return range(record.first_tick(), record.last_tick() + 1, 10)


func test_a_fight_is_a_row_until_its_death_is_reached_and_many_blows_are_one() -> void:
	var events: Events = _events(_run({"1": _body(), "2": _body()}, 5,
		[_hit(1, 1, 2, 5), _hit(2, 2, 1, 2), _hit(4, 1, 2, 4), _death(4, 2, 1)], {4: {"2": DEAD}}))
	var before: Array[WorldEvent] = events.at(3)
	assert_array(_ids(before)).is_equal(["fight/1/1-2"])
	assert_array([before[0].who, before[0].whom, before[0].blows.size(), before[0].known_to]).is_equal([1, 2, 2, 2])
	assert_dict(before[0].damage).is_equal({1: 5, 2: 2})
	var after: Array[WorldEvent] = events.at(5)
	assert_array(_ids(after)).is_equal(["death/4/2"])
	assert_array([after[0].who, after[0].whom, after[0].blows.size(), after[0].fight_id]) \
		.is_equal([1, 2, 3, "fight/1/1-2"])
	assert_dict(after[0].damage).is_equal({1: 9, 2: 2})
	assert_str(events.find("fight/1/1-2", 5).id).is_equal("death/4/2")
	assert_array(_ids(events.at(0))).is_empty()


func test_both_die_a_third_one_kills_and_a_death_without_a_killer() -> void:
	var three: Dictionary = {"1": _body(), "2": _body(), "3": _body()}
	var both: Events = _events(_run(three, 3, [_hit(1, 1, 2), _hit(2, 2, 1), _death(2, 1, 2), _death(2, 2, 1)]))
	assert_array(_ids(both.at(3))).is_equal(["death/2/1", "death/2/2"])
	var third: Events = _events(_run(three, 4, [_hit(1, 1, 2), _hit(3, 3, 2), _death(3, 2, 3)]))
	assert_array(_ids(third.at(4))).is_equal(["fight/1/1-2", "death/3/2"])
	var none: Events = _events(_run(three, 3, [_hit(1, 1, 2), _death(2, 2)]))
	assert_array(_ids(none.at(3))).is_equal(["fight/1/1-2", "death/2/2"])
	assert_bool(none.at(3)[1].who_recorded).is_true()
	assert_object(none.at(3)[1].who).is_null()


func test_births_and_level_ups_and_a_change_across_a_gap_is_no_event() -> void:
	var born: Dictionary = {"type": "mark", "t": 1, "kind": "arrival", "body": 2,
		"how": {"kind": "BIRTH", "parents": [1]}}
	var rows: Array = [Rows.key(0, {"1": _body()}), born, Rows.change(1, {"1": {"level": 2}, "2": _body()}),
		Rows.change(2, {"1": {"level": 3}}),
		# Tick 3 is missing.
		Rows.key(4, {"1": _body("a", 5)}), Rows.change(5, {"1": {"level": 6}})]
	var events: Events = _events(rows)
	assert_array(_ids(events.at(5))).is_equal(["birth/1/2", "level_up/1/1", "level_up/2/1", "level_up/5/1"])
	assert_int(events.at(5)[-1].level).is_equal(6)


func test_who_rose_from_the_dead_and_who_came_another_way() -> void:
	var arrival: Callable = func(body: int, how: Variant) -> Dictionary:
		return {"type": "mark", "t": 2, "kind": "arrival", "body": body, "how": how}
	var events: Events = _events(_run({"1": _body(), "9": _body()}, 3, [
		_death(1, 1),
		arrival.call(2, {"kind": "RISEN", "source_corpse": 5, "original_body": 1}),
		arrival.call(3, {"kind": "AUTHORED_ARRIVAL", "rule_kind": "a", "rule_id": "b"}),
		arrival.call(4, "unknown"),
	]))
	var list: Array[WorldEvent] = events.at(3)
	assert_array(_ids(list)).is_equal(["death/1/1", "risen/2/2", "arrived/2/3", "arrived/2/4"])
	assert_array([list[1].who, list[1].whom, list[1].bodies]).is_equal([2, 1, [2, 1]])
	assert_object(list[2].whom).is_null()
	assert_array(_ids(events.led_to(list[1], 3, 100))).is_equal(["death/1/1"])
	assert_array(_ids(events.of_body(1, 3))).is_equal(["death/1/1", "risen/2/2"])


func test_a_fight_that_is_over_at_the_asked_tick_is_not_copied() -> void:
	var events: Events = _events(_run({"1": _body(), "2": _body()}, 6, [_hit(1, 1, 2, 3), _hit(3, 2, 1, 4)]))
	var going: WorldEvent = events.at(2)[0]
	var over: WorldEvent = events.at(3)[0]
	assert_array([going.blows.size(), going.known_to, going.placed_by]).is_equal([1, 1, 2])
	assert_array([over.blows.size(), over.known_to, over.placed_by, over.damage]).is_equal([2, 3, 1, {1: 3, 2: 4}])
	assert_bool(events.at(6)[0] == over).is_true()
	assert_bool(events.at(2)[0] == over).is_false()


func test_the_last_of_a_people_dies_also_when_it_has_a_new_member_later() -> void:
	var events: Events = _events(_run({"1": _body("a"), "2": _body("a"), "3": _body("b")}, 6,
		[_death(1, 1), _death(2, 2), _death(5, 4)],
		{1: {"1": DEAD}, 2: {"2": DEAD}, 4: {"4": _body("a")}, 5: {"4": DEAD}}))
	assert_array(_ids(events.at(6))).is_equal(
		["death/1/1", "death/2/2", "people_gone/2/2", "death/5/4", "people_gone/5/4"])
	assert_str(events.at(6)[2].who).is_equal("a")
	# A member that only changes its people ends none.
	var moved: Events = _events(_run({"1": _body("a")}, 2, [], {1: {"1": {"faction_id": "b"}}}))
	assert_array(moved.at(2)).is_empty()


func test_a_death_and_the_people_it_ends_and_their_links_through_the_source() -> void:
	var facts: Array = [{"type": "body", "id": 1, "kind": "wolf"}, {"type": "body", "id": 2, "kind": "human"}]
	var source: Source = Source.new(Rows.record(_run({"1": _body("b"), "2": _body("a")}, 3,
		[_hit(1, 1, 2, 7), _death(2, 2, 1)], {2: {"2": DEAD}}, facts)))
	var world: Thing = Thing.new(Thing.WORLD, null)
	var list: Array = source.value(world, "events", 3).data
	assert_array(list.map(func(thing: Thing) -> String: return thing.id)).is_equal(["death/2/2", "people_gone/2/2"])
	var death: Thing = list[0]
	assert_str(source.value(death, "event_kind", 3).data).is_equal("death")
	assert_int((source.value(death, "who", 3).data as Thing).id).is_equal(1)
	assert_int((source.value(death, "whom", 3).data as Thing).id).is_equal(2)
	assert_array(source.value(death, "place", 3).data).is_equal([1, 1])
	assert_int((source.value(death, "began", 3).data as DayTick).tick).is_equal(2)
	assert_str(source.value(death, "cause", 3).data).is_equal("COMBAT")
	assert_int(source.value(death, "blows", 3).data).is_equal(1)
	assert_dict(source.value(death, "damage", 3).data).is_equal({1: 7})
	assert_str(source.value(death, "weight", 3).data).is_equal("normal")
	var gone: Thing = list[1]
	assert_bool((source.value(gone, "who", 3).data as Thing).equals(Thing.new(Thing.PEOPLE, "a"))).is_true()
	assert_bool((source.value(gone, "led_to", 3).data[0] as Thing).equals(death)).is_true()
	assert_bool(source.value(death, "who", 1).is_known()).is_false()
	assert_array(source.value(Thing.new(Thing.CREATURE, 1), "events", 3).data).has_size(1)
	assert_bool(source.event_beside(death, 1, null, 3).equals(gone)).is_true()
	assert_object(source.event_beside(death, -1, null, 3)).is_null()
	# The killer takes no part in the people's end: of the killer there is no next one.
	assert_object(source.event_beside(death, 1, 1, 3)).is_null()
	assert_bool(source.event_beside(death, 1, 9, 3).equals(gone)).is_true()


func test_the_weight_by_the_kinds_of_the_two() -> void:
	var facts: Array = []
	var kinds: Array = ["human", "human", "wolf", "wolf"]
	for index: int in kinds.size():
		facts.append({"type": "body", "id": index + 1, "kind": kinds[index]})
	var record: RunRecord = Rows.record(facts + [Rows.key(0, {})])
	var rules: Dictionary = {"fight": {"weight": "small", "normal_kinds": ["human"]},
		"people_gone": {"weight": "big"}}
	for case: Array in [[[1, 2], "normal"], [[1, 3], "normal"], [[3, 1], "normal"], [[3, 4], "small"]]:
		var about: Array[int] = []
		about.assign(case[0])
		var event: WorldEvent = WorldEvent.make(WorldEvent.FIGHT, 1, about)
		assert_str(Events.weight(record, event, rules)).is_equal(case[1])
		assert_str(Events.weight(record, event, {})).is_equal("normal")
	var gone: WorldEvent = WorldEvent.make(WorldEvent.PEOPLE_GONE, 1, [3])
	assert_str(Events.weight(record, gone, rules)).is_equal("big")


func test_what_led_to_an_event_the_same_two_first_in_order_of_time_and_within_a_day() -> void:
	var bodies: Dictionary = {}
	for id: int in range(1, 7):
		bodies[str(id)] = _body()
	# The pair 1-2, then of the one it happens to (2), then of the one who does it (1), and one of neither.
	var marks: Array = [_hit(1, 1, 2), _hit(5, 3, 2), _hit(9, 1, 4), _hit(13, 5, 6), _hit(17, 6, 2),
		_hit(21, 2, 5), _death(30, 2, 1)]
	var events: Events = _events(_run(bodies, 30, marks))
	var death: WorldEvent = events.find("death/30/2", 30)
	assert_array(_ids(events.led_to(death, 30, 100))).is_equal(["fight/1/1-2", "fight/17/2-6", "fight/21/2-5"])
	# A day's edge: the pair's fight began exactly a day before, then one tick more.
	assert_array(_ids(events.led_to(death, 30, 29))).contains(["fight/1/1-2"])
	assert_array(_ids(events.led_to(death, 30, 28))).is_equal(["fight/5/2-3", "fight/17/2-6", "fight/21/2-5"])
	# Of the one who does it, when the other has no more than two.
	assert_array(_ids(events.led_to(death, 30, 13))).is_equal(["fight/17/2-6", "fight/21/2-5"])
	assert_array(events.led_to(events.find("fight/1/1-2", 30), 30, 100)).is_empty()
	var by_killer: Events = _events(_run(bodies, 12, [_hit(1, 1, 4), _death(12, 2, 1)]))
	assert_array(_ids(by_killer.led_to(by_killer.find("death/12/2", 12), 12, 100))).is_equal(["fight/1/1-4"])


func test_the_newest_tick_shown_stays_when_the_clock_goes_back() -> void:
	var clock: PlayClock = PlayClock.new(Rows.record(_run({}, 9)))
	assert_int(clock.watched_until).is_equal(0)
	clock.jump(7)
	clock.jump(2)
	assert_int(clock.watched_until).is_equal(7)


func test_the_tally_counts_as_the_picture_does_also_in_and_after_a_gap() -> void:
	var rows: Array = [Rows.key(0, {"1": _body("a"), "2": _body("b"), "3": _body("b")}),
		Rows.change(1, {"2": DEAD}), Rows.mark(2, "gone", 3), Rows.change(2, {}),
		# Tick 3 is missing, so tick 4 cannot be trusted either.
		Rows.change(4, {"1": DEAD}),
		Rows.key(5, {"1": _body("a"), "4": {"alive": true}}), Rows.change(6, {"4": {"faction_id": "b"}}),
		# A row written again replaces its tick.
		Rows.key(6, {"1": _body("a"), "5": _body("a")}), Rows.change(7, {"5": DEAD})]
	var record: RunRecord = Rows.record(rows)
	_assert_counted(record, range(0, 8))
	# A damaged line is a gap as well.
	var text: String = Rows.bytes(_run({"1": _body()}, 6, [], {2: {"9": _body()}})).get_string_from_utf8()
	var lines: PackedStringArray = text.split("\n")
	lines[3] = lines[3].substr(0, 9)
	var damaged: RunRecord = RecordReader.read_bytes("\n".join(lines).to_utf8_buffer()).record
	assert_array(damaged.gaps()).is_not_empty()
	_assert_counted(damaged, range(0, 7))
	# A `gone` mark that arrives after the row of its tick.
	var late: RunRecord = Rows.record([Rows.key(0, {"1": _body(), "2": _body()}), Rows.change(1, {}),
		Rows.mark(1, "gone", 2)])
	assert_int(late.tally.alive(late, 1).data).is_equal(1)


func test_the_tally_counts_as_the_picture_does_in_the_shared_records() -> void:
	for file: String in ["frontier_living_world_42.jsonl", "frontier_living_world_42_peoples.jsonl", "hole.jsonl"]:
		var record: RunRecord = RecordReader.read_file(Rows.fixture_path(file)).record
		var ticks: Array = _tenths(record)
		for gap: Vector2i in record.gaps():
			ticks.append_array([gap.x, gap.y, gap.y + 1])
		_assert_counted(record, ticks)


func test_a_nightly_record_gives_its_deaths_fights_births_and_levels() -> void:
	if not FileAccess.file_exists(NIGHTLY):
		return
	var record: RunRecord = RecordReader.read_file(NIGHTLY).record
	var last: int = record.last_tick()
	var list: Array[WorldEvent] = Events.new(record).at(last)
	var of: Dictionary = {}
	for event: WorldEvent in list:
		of.get_or_add(event.kind, []).append(event)
	var deaths: Array = Deaths.of(record, last).map(
		func(death: Death) -> Array: return [death.tick, death.body, death.killer.data])
	var told: Array = of.get("death", []).map(
		func(event: WorldEvent) -> Array: return [event.tick, event.whom, event.who])
	deaths.sort()
	told.sort()
	assert_array(told).is_equal(deaths)
	var absorbed: Dictionary = {}
	for event: WorldEvent in of.get("death", []):
		if not event.fight_id.is_empty():
			absorbed[event.fight_id] = true
	var rest: Array = Fights.of(record, last).map(func(fight: Fight) -> String:
		return "fight/%d/%d-%d" % [fight.first, fight.pair[0], fight.pair[1]]).filter(
		func(id: String) -> bool: return not absorbed.has(id))
	rest.sort()
	var fights: Array = of.get("fight", []).map(func(event: WorldEvent) -> String: return event.id)
	fights.sort()
	assert_array(fights).is_equal(rest)
	assert_int(of.get("birth", []).size()).is_equal(13)
	assert_int(of.get("risen", []).size()).is_equal(1)
	assert_int(record.tally.level_changes.size()).is_equal(25)
	print("nightly: %d events; deaths %d (%d ended a fight), fights %d, births %d, risen %d, arrived %d, "
		% [list.size(), told.size(), absorbed.size(), fights.size(), of.get("birth", []).size(),
			of.get("risen", []).size(), of.get("arrived", []).size()]
		+ "level ups %d, peoples gone %d" % [of.get("level_up", []).size(), of.get("people_gone", []).size()])
	_assert_counted(record, _tenths(record))


func test_a_growing_file_gives_the_events_of_the_finished_one() -> void:
	var files: Array = [Rows.fixture_path("frontier_living_world_42.jsonl"), Rows.fixture_path("hole.jsonl")]
	if FileAccess.file_exists(NIGHTLY):
		files.append(NIGHTLY)
	for path: String in files:
		var data: PackedByteArray = FileAccess.get_file_as_bytes(path)
		if path.ends_with(".gz"):
			data = data.decompress_dynamic(RecordReader.MAX_PLAIN_BYTES, FileAccess.COMPRESSION_GZIP)
		var whole: Events = Events.new(RecordReader.read_bytes(data).record)
		var feed: RecordFeed = RecordFeed.new()
		var grown: Events = null
		var step: int = data.size() / 97 + 1
		for start: int in range(0, data.size(), step):
			feed.append(data.slice(start, start + step))
			if feed.record == null:
				continue
			if grown == null:
				grown = Events.new(feed.record)
			var tick: int = feed.record.last_tick() / 10 * 10
			assert_array(_lines(grown.at(tick))).is_equal(_lines(whole.at(tick)))
		feed.finish()
		for tick: int in _tenths(feed.record):
			assert_array(_lines(grown.at(tick))).is_equal(_lines(whole.at(tick)))
