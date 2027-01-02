extends GdUnitTestSuite
## The time bar marks only what was watched, `Now` leads back to it, and the mouse over something says more.

const Rows = preload("../core/record_rows_for_tests.gd")
const WIDE: Vector2i = Vector2i(1280, 720)


func test_no_mark_stands_after_the_newest_tick_watched() -> void:
	var hud: Hud = await _hud(_record(true))
	var bar: TimeBar = hud.time_bar
	assert_array(bar.event_marks()).is_empty()
	hud.source.clock.jump(12)
	# The death of a human at 5 and the end of its people; the level up at 3 and the death of a wolf at 7 are small.
	assert_array(_told(bar)).is_equal(["5 normal", "5 big"])
	hud.source.clock.jump(30)
	assert_array(_told(bar)).is_equal(["5 normal", "5 big", "20 normal", "20 big"])
	hud.source.clock.jump(2)
	assert_int(bar.event_marks().size()).is_equal(4)
	var track: HSlider = bar.get_node("Row/Track")
	var marks: Array[Dictionary] = bar.event_marks()
	var middle: float = (marks[0]["at"] as Rect2).get_center().x
	assert_float(middle).is_between(0.0, track.size.x / 4.0)
	assert_float((marks[2]["at"] as Rect2).get_center().x).is_between(track.size.x / 4.0 * 2.0, track.size.x)


func test_now_goes_to_the_newest_tick_watched_and_in_a_growing_file_to_its_newest() -> void:
	for closed: bool in [true, false]:
		var hud: Hud = await _hud(_record(closed))
		var clock: PlayClock = hud.source.clock
		var now: Button = hud.time_bar.get_node("Row/Now")
		clock.jump(20)
		clock.jump(4)
		now.pressed.emit()
		assert_int(clock.tick).is_equal(20)
		now.pressed.emit()
		assert_int(clock.tick).is_equal(20 if closed else 30)


func test_the_mouse_over_a_fact_says_its_sentence_with_the_exact_number() -> void:
	var hud: Hud = await _hud(_record(true))
	hud.source.clock.jump(4)
	hud.open(Thing.new(Thing.CREATURE, 1))
	hud.refresh()
	var told: Dictionary = {}
	for form: HudForm in hud.thing_panel.get_node("Body/Facts").get_children():
		told[(form.get_node("Word") as Label).text] = form.tooltip_text
		assert_str((form.get_node("Shown") as Control).tooltip_text).is_equal(form.tooltip_text)
	assert_str(told["Health"]).is_equal("7 of 10 health points left")
	# A fact without a sentence says nothing, and so does one that is not known.
	assert_str(told["Gold"]).is_empty()
	assert_str(told["Wants"]).is_empty()
	assert_str((hud.number_panel.get_node("Line/Figure") as Button).tooltip_text) \
		.is_equal("4 creatures are alive at the shown tick")


func test_each_sentence_of_the_facts_takes_its_numbers() -> void:
	var lists: HudLists = HudLists.read()
	var form: HudForm = auto_free(HudForms.make("number"))
	var said: int = 0
	for fact: HudRows.Fact in lists.facts.values():
		if fact.sentence == "":
			continue
		var values: FormValues = FormValues.new()
		values.value = FactValue.known(1234.0)
		values.of = FactValue.known(2000.0)
		var text: String = form.explained(fact, values, lists.words)
		assert_str(text).is_not_empty().not_contains("{")
		said += 1
	assert_int(said).is_greater(5)


func test_the_mouse_over_a_news_row_and_a_mark_says_what_and_when() -> void:
	var hud: Hud = await _hud(_record(true))
	hud.source.clock.jump(12)
	hud.refresh()
	await get_tree().process_frame
	var row: Button = hud.news.shown_rows()[-1]
	assert_str(row.tooltip_text.replace(HudTelling.JOIN, " ")).is_equal("Creature 3 reached level 2\nDay 1, tick 3")
	for name: String in hud.lists.events:
		var listed: HudRows.Event = hud.lists.events[name]
		if listed.over != "":
			assert_str(hud.mark_text(name, 7)).contains("Day 1, tick 7").not_contains("{")
	assert_str(hud.mark_text("death", 7)).is_equal("A death here, Day 1, tick 7")
	assert_str(hud.mark_text("zorbing", 7)).is_empty()


func _told(bar: TimeBar) -> Array:
	return bar.event_marks().map(func(mark: Dictionary) -> String: return "%d %s" % [mark["tick"], mark["weight"]])


## Humans 1 and 2 of one people each, wolf 4, and 3 who reaches a level at 3. 2 dies at 5 and 1 at 20, the last of
## their peoples; the wolf dies at 7.
func _record(closed: bool) -> RunRecord:
	var body: Callable = func(people: String, extra: Dictionary) -> Dictionary:
		var out: Dictionary = {"alive": true, "faction_id": people, "position": [1, 1]}
		out.merge(extra)
		return out
	var rows: Array = [{"type": "body", "id": 1, "kind": "human"}, {"type": "body", "id": 2, "kind": "human"},
		{"type": "body", "id": 4, "kind": "wolf"},
		Rows.key(0, {"1": body.call("a", {"hp": 7, "max_hp": 10, "gold": 2, "goal": null}),
			"2": body.call("b", {}), "3": body.call("c", {"level": 1}), "4": body.call("c", {})})]
	var changes: Dictionary = {3: {"3": {"level": 2}}, 5: {"2": {"alive": false}}, 7: {"4": {"alive": false}},
		20: {"1": {"alive": false}}}
	var dies: Dictionary = {5: 2, 7: 4, 20: 1}
	for tick: int in range(1, 31):
		if dies.has(tick):
			rows.append({"type": "mark", "t": tick, "kind": "death", "body": dies[tick], "cause": "COMBAT",
				"killer": null})
		rows.append(Rows.change(tick, changes.get(tick, {})))
	if closed:
		rows.append({"type": "footer", "t": 30})
	return Rows.record(rows)


func _hud(record: RunRecord) -> Hud:
	var view: SubViewport = auto_free(SubViewport.new())
	view.size = WIDE
	add_child(view)
	var source: Source = Source.new(record)
	var hud: Hud = Hud.make(source, SharedState.new(source.clock))
	view.add_child(hud)
	await get_tree().process_frame
	await get_tree().process_frame
	return hud
