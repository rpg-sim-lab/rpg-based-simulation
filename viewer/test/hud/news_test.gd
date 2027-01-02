extends GdUnitTestSuite
## The news: only the rows one sees, larger by their weight, still while one reads, told as watched.

const Rows = preload("../core/record_rows_for_tests.gd")
const WIDE: Vector2i = Vector2i(1280, 720)
const INVENTED: String = "zorbing"


## A source that has one event of a kind only the lists of a test know.
class OneInvented:
	extends PanelSource
	var happened: Array[WorldEvent] = []

	func events() -> Array[WorldEvent]:
		return happened

	func value(thing: Thing, name: String) -> FactValue:
		return FactValue.known(INVENTED) if name == "event_kind" else super(thing, name)


## Proof 3 of the design: an invented event and another weight are rows of the lists alone.
func test_an_invented_event_takes_its_sentence_and_weight_from_the_lists() -> void:
	var heights: Array = []
	for weight: String in ["big", "small"]:
		var lists: HudLists = _lists_with(weight)
		var source: Source = Source.new(_levels(3))
		source.event_rules = lists.event_rules()
		var asks: OneInvented = OneInvented.new(source)
		asks.happened.append(WorldEvent.make(INVENTED, 0, [1]))
		var panel: NewsPanel = await _panel(asks, lists)
		var row: Button = panel.shown_rows()[0]
		assert_str(str(row.theme_type_variation)).is_equal("news_" + weight)
		assert_str((row.get_node("Margin/Line/Words/Sentence") as Label).text).is_equal("A zorb zorbed")
		assert_bool((row.get_node("Margin/Line/Picture") as Control).visible).is_false()
		heights.append(row.size.y)
	assert_float(heights[0]).is_greater(heights[1])
	assert_float(heights[0]).is_less_equal(heights[1] * 1.5)


## A row holds two lines of its sentence and the time, and hardly anything more.
func test_a_row_is_as_high_as_two_lines_and_the_time_need() -> void:
	for weight: String in ["big", "normal", "small"]:
		var lists: HudLists = _lists_with(weight)
		lists.words.add("ev_zorbing", "A zorb zorbed and zorbed and zorbed and zorbed on")
		var source: Source = Source.new(_levels(3))
		source.event_rules = lists.event_rules()
		var asks: OneInvented = OneInvented.new(source)
		asks.happened.append(WorldEvent.make(INVENTED, 0, [1]))
		var panel: NewsPanel = await _panel(asks, lists)
		var row: Button = panel.shown_rows()[0]
		var sentence: Label = row.get_node("Margin/Line/Words/Sentence")
		assert_int(sentence.get_line_count()).is_greater(1)
		var needed: float = (row.get_node("Margin") as Control).get_combined_minimum_size().y
		print("news row %s: %d high, needs %d, one line %d" % [weight, row.size.y, needed, sentence.get_line_height()])
		assert_float(needed).is_less_equal(row.size.y)
		if weight != "big":
			assert_float(row.size.y - needed).is_less(sentence.get_line_height() / 2.0)


func test_nothing_happened_says_so() -> void:
	var hud: Hud = await _hud(_levels(3))
	assert_bool((hud.news.get_node("Body/Empty") as Label).visible).is_true()
	assert_str((hud.news.get_node("Body/Empty") as Label).text).is_equal("Nothing yet")
	assert_array(hud.news.shown_rows()).is_empty()


func test_of_5000_events_only_the_seen_rows_exist_and_the_newest_is_on_top() -> void:
	var hud: Hud = await _hud(_levels(5001))
	await _go(hud, 5000)
	assert_int(hud.news.made_rows()).is_between(3, 12)
	assert_str(_text(hud.news.shown_rows()[0])).contains("level 5001")
	# A row of this size takes five units.
	hud.news.scroll_to(20000)
	assert_str(_text(hud.news.shown_rows()[0])).contains("level 1001")
	hud.news.scroll_to(100000)
	assert_str(_text(hud.news.shown_rows()[-1])).contains("level 2")
	assert_int(hud.news.made_rows()).is_between(3, 12)


func test_a_scrolled_list_stays_where_it_is_and_at_the_top_the_newest_comes_in() -> void:
	var hud: Hud = await _hud(_levels(100))
	await _go(hud, 40)
	assert_str(_text(hud.news.shown_rows()[0])).contains("level 41")
	await _go(hud, 45)
	assert_str(_text(hud.news.shown_rows()[0])).contains("level 46")
	hud.news.scroll_to(10)
	var read: Array = _places(hud)
	await _go(hud, 60)
	assert_array(_places(hud)).is_equal(read)
	# Fifteen newer rows of five units above it.
	assert_int(hud.news.scrolled()).is_equal(85)


func test_a_fight_that_becomes_a_death_moves_no_row_below_it() -> void:
	var rows: Array = [Rows.key(0, {"1": {"alive": true}, "2": {"alive": true}, "3": {"level": 1}})]
	for tick: int in range(1, 31):
		if tick == 20:
			rows.append({"type": "mark", "t": tick, "kind": "fight", "attacker": 1, "victim": 2, "damage": 1})
		if tick == 22:
			rows.append({"type": "mark", "t": tick, "kind": "death", "body": 2, "cause": "COMBAT", "killer": 1})
		rows.append(Rows.change(tick, {"3": {"level": tick + 1}}))
	var hud: Hud = await _hud(Rows.record(rows))
	await _go(hud, 21)
	# The newest first: levels 22 and 21, then the fight of tick 20 below the level of that tick.
	hud.news.scroll_to(10)
	assert_str(_text(hud.news.shown_rows()[0])).contains("fight")
	var below: Array = _places(hud).slice(1, 4)
	await _go(hud, 22)
	# The fight's row is gone; what stood below it has not moved, and a newer row filled the gap.
	assert_array(_places(hud).slice(1, 4)).is_equal(below)
	assert_str(_text(hud.news.shown_rows()[0])).contains("level 21")


func test_what_happened_after_the_shown_tick_stays_and_is_fainter() -> void:
	var hud: Hud = await _hud(_levels(20))
	await _go(hud, 10)
	await _go(hud, 8)
	var rows: Array[Button] = hud.news.shown_rows()
	assert_str(_text(rows[0])).contains("level 11")
	assert_float(rows[0].modulate.a).is_less(1.0)
	assert_float(rows[1].modulate.a).is_less(1.0)
	assert_float(rows[2].modulate.a).is_equal(1.0)


func test_the_wheel_over_the_news_moves_the_list_and_not_the_map() -> void:
	var hud: Hud = await _hud(_levels(100))
	await _go(hud, 50)
	var view: SubViewport = hud.get_parent()
	var heard: Array[InputEvent] = []
	var listener: Node = auto_free(preload("res://test/hud/heard_for_tests.gd").new())
	listener.set("events", heard)
	view.add_child(listener)
	assert_bool(hud.free_area().intersects(hud.news.get_global_rect())).is_false()
	for at: Vector2 in [hud.news.shown_rows()[1].get_global_rect().get_center(),
			(hud.news.get_node("Body/Title") as Control).get_global_rect().get_center()]:
		var event: InputEventMouseButton = InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_WHEEL_DOWN
		event.position = at
		event.global_position = at
		event.pressed = true
		view.push_input(event)
	# Two turns of the wheel, a row each.
	assert_int(hud.news.scrolled()).is_equal(10)
	assert_array(heard).is_empty()


func test_a_press_on_a_row_opens_the_event_at_its_moment() -> void:
	var hud: Hud = await _hud(_levels(20))
	await _go(hud, 10)
	hud.news.shown_rows()[3].pressed.emit()
	assert_str(str(hud.shared.shown().id)).is_equal("level_up/7/1")
	assert_int(hud.source.clock.tick).is_equal(7)
	hud.refresh()
	assert_str((hud.thing_panel.get_node("Body/Title") as Label).text).is_equal("Creature\u00a01 reached level 8")
	hud.shared.back()
	assert_object(hud.shared.shown()).is_null()
	assert_int(hud.source.clock.tick).is_equal(10)


func _lists_with(weight: String) -> HudLists:
	var texts: Dictionary = {}
	for list: String in HudLists.FILES:
		texts[list] = FileAccess.get_file_as_string(HudLists.FOLDER.path_join(list + ".json"))
	var events: Array = JSON.parse_string(texts["events"])
	events.append({"name": INVENTED, "sentence": "ev_zorbing", "weight": weight})
	texts["events"] = JSON.stringify(events)
	var words: Array = JSON.parse_string(texts["words"])
	words.append({"name": "ev_zorbing", "text": "A zorb zorbed"})
	texts["words"] = JSON.stringify(words)
	var out: HudLists = HudLists.from_texts(texts)
	assert_array(out.errors).is_empty()
	return out


## Creature 1 reaches one level more at every tick.
func _levels(ticks: int) -> RunRecord:
	var rows: Array = [Rows.key(0, {"1": {"alive": true, "level": 1}})]
	for tick: int in range(1, ticks):
		rows.append(Rows.change(tick, {"1": {"level": tick + 1}} if ticks != 3 else {}))
	return Rows.record(rows)


func _view() -> SubViewport:
	var view: SubViewport = auto_free(SubViewport.new())
	view.size = WIDE
	add_child(view)
	return view


func _panel(asks: PanelSource, lists: HudLists) -> NewsPanel:
	var panel: NewsPanel = (load("res://hud/news_panel.tscn") as PackedScene).instantiate()
	panel.setup(asks, lists)
	_view().add_child(panel)
	panel.size.y = WIDE.y
	await get_tree().process_frame
	panel.sync()
	await get_tree().process_frame
	return panel


func _hud(record: RunRecord) -> Hud:
	var source: Source = Source.new(record)
	var hud: Hud = Hud.make(source, SharedState.new(source.clock))
	_view().add_child(hud)
	await get_tree().process_frame
	await get_tree().process_frame
	return hud


func _go(hud: Hud, tick: int) -> void:
	hud.source.clock.jump(tick)
	hud.refresh()
	await get_tree().process_frame
	await get_tree().process_frame


func _text(row: Button) -> String:
	return (row.get_node("Margin/Line/Words/Sentence") as Label).text.replace(HudTelling.JOIN, " ")


## [sentence, height in the list] of each row one sees.
func _places(hud: Hud) -> Array:
	return hud.news.shown_rows().map(func(row: Button) -> Array: return [_text(row), row.position.y])
