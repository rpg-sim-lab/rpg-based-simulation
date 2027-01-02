extends GdUnitTestSuite
## The sentences of events and the weights the real lists give them.

const Rows = preload("../core/record_rows_for_tests.gd")
const Invented: GDScript = preload("res://test/hud/invented_for_tests.gd")
## A record of a nightly run; looked at only where this host has it.
const NIGHTLY: String = "/data/vboxuser/tmp/viewer-trial/nightly/frontier_living_world__s43.review_record.jsonl.gz"


## Bodies 1 human, 2 and 3 wolves; one of them is all that its people has.
func _source() -> Source:
	var facts: Array = [{"type": "body", "id": 1, "kind": "human"}, {"type": "body", "id": 2, "kind": "wolf"},
		{"type": "body", "id": 3, "kind": "wolf"}, {"type": "body", "id": 4, "kind": "undead"},
		{"type": "body", "id": 5, "kind": "undead"}]
	var rows: Array = facts + [
		Rows.key(0, {"1": {"alive": true, "level": 1}, "2": {"alive": true}, "3": {"alive": true}}),
		{"type": "mark", "t": 1, "kind": "fight", "attacker": 2, "victim": 3, "damage": 1},
		{"type": "mark", "t": 1, "kind": "arrival", "body": 4, "how": {"kind": "RISEN", "original_body": 2}},
		{"type": "mark", "t": 1, "kind": "arrival", "body": 5, "how": {"kind": "RISEN", "original_body": null}},
		Rows.change(1, {"1": {"level": 2}}),
		{"type": "mark", "t": 2, "kind": "death", "body": 3, "cause": "COMBAT", "killer": 2},
		{"type": "mark", "t": 2, "kind": "death", "body": 2, "cause": "HAZARD", "hazard_kind": "TOXIC_GAS",
			"killer": null},
		{"type": "mark", "t": 2, "kind": "death", "body": 1, "cause": "STARVATION", "killer": 1},
		Rows.change(2, {})]
	var out: Source = Source.new(Rows.record(rows))
	out.clock.jump(2)
	return out


## The space between a kind and its number does not break; read here as a plain one.
static func _spaced(text: String) -> String:
	return text.replace(HudTelling.JOIN, " ")


func _events(source: Source) -> Array:
	return source.value(Thing.new(Thing.WORLD, null), "events", source.clock.tick).data


func test_each_event_is_told_by_its_row_and_alone_when_nobody_did_it() -> void:
	var source: Source = _source()
	var lists: HudLists = HudLists.read()
	var asks: PanelSource = PanelSource.new(source)
	var told: Array = _events(source).map(func(event: Thing) -> String:
		return _spaced(HudTelling.text_of(HudTelling.sentence(event, asks, lists))))
	assert_array(told).contains_exactly_in_any_order([
		"Undead 4 rose from the dead, once Wolf 2",
		"Undead 5 rose from the dead",
		"Human 1 reached level 2",
		"Wolf 2 killed Wolf 3",
		"Wolf 2 died: Poison gas",
		"Human 1 died: Hunger",
	])


func test_the_names_in_a_sentence_are_things_to_open() -> void:
	var source: Source = _source()
	var parts: Array[HudTelling.Part] = HudTelling.sentence(
		Thing.new(Thing.EVENT, "death/2/3"), PanelSource.new(source), HudLists.read())
	assert_array(parts.map(func(part: HudTelling.Part) -> String: return part.text)) \
		.is_equal(["Wolf\u00a02", " killed ", "Wolf\u00a03"])
	assert_bool(parts[0].thing.equals(Thing.new(Thing.CREATURE, 2))).is_true()
	assert_object(parts[1].thing).is_null()
	assert_bool(parts[2].thing.equals(Thing.new(Thing.CREATURE, 3))).is_true()


func test_a_kind_of_event_without_a_row_is_told_by_its_name_and_bodies() -> void:
	var source: Source = _source()
	var lists: HudLists = Invented.lists(Invented.rows())
	var parts: Array[HudTelling.Part] = HudTelling.sentence(
		Thing.new(Thing.EVENT, "death/2/3"), PanelSource.new(source), lists)
	assert_str(_spaced(HudTelling.text_of(parts))).is_equal("Death: Creature 3, Creature 2")
	assert_array(HudTelling.sentence(Thing.new(Thing.EVENT, "no/1/1"), PanelSource.new(source), lists)).is_empty()


func test_the_weights_of_the_lists_reach_the_source() -> void:
	var source: Source = _source()
	var hud: Hud = auto_free(Hud.make(source, SharedState.new(source.clock)))
	var weight: Callable = func(id: String) -> String:
		return hud.source.value(Thing.new(Thing.EVENT, id), "weight", 2).data
	assert_str(weight.call("death/2/3")).is_equal("small")
	assert_str(weight.call("death/2/1")).is_equal("normal")
	assert_str(weight.call("level_up/1/1")).is_equal("small")


func test_each_event_of_a_nightly_record_is_told_without_a_raw_name() -> void:
	if not FileAccess.file_exists(NIGHTLY):
		return
	var source: Source = Source.new(RecordReader.read_file(NIGHTLY).record)
	source.clock.jump(source.record.last_tick())
	var lists: HudLists = HudLists.read()
	var asks: PanelSource = PanelSource.new(source)
	var faults: Array[String] = []
	var events: Array = _events(source)
	for event: Thing in events:
		var text: String = HudTelling.text_of(HudTelling.sentence(event, asks, lists))
		if text.is_empty() or "{" in text or "_" in text or lists.words.text(HudWords.NOT_RECORDED) in text:
			faults.append("%s: %s" % [event.id, text])
		var cause: FactValue = asks.value(event, "cause")
		if cause.is_known() and not lists.words.has(str(cause.data)):
			faults.append("%s: no word for %s" % [event.id, cause.data])
		for body: Thing in asks.value(event, "bodies").data:
			var kind: Variant = source.record.body_facts(body.id).get("kind")
			if not lists.words.has(str(kind)):
				faults.append("%s: no word for %s" % [event.id, kind])
	assert_array(faults).is_empty()
	assert_int(events.size()).is_greater(100)
	for index: int in range(0, events.size(), 20):
		print(HudTelling.text_of(HudTelling.sentence(events[index], asks, lists)))
