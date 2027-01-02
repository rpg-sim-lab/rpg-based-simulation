extends GdUnitTestSuite

const Invented: GDScript = preload("res://test/hud/invented_for_tests.gd")
const PANEL: PackedScene = preload("res://hud/thing_panel.tscn")

var _opened: Array = []


func test_every_form_draws_a_known_value() -> void:
	var panel: ThingPanel = _panel(Invented.rows(), Invented.source(), 1)
	assert_str((panel.get_node("Body/Title") as Label).text).is_equal("Brall 1")
	assert_array(_texts(panel)).contains_exactly([
		"Glim: sniffing about", "Quon: 7", "Vim: 12 / 20", "Pal: Brall 2", "Crew: Brall 2, Zorb 3"])


func test_every_form_draws_a_known_empty_value() -> void:
	var panel: ThingPanel = _panel(Invented.rows(), Invented.source(), 2)
	assert_array(_texts(panel)).contains_exactly(
		["Glim: none", "Quon: none", "Vim: none", "Pal: none", "Crew: none"])
	assert_str(_status(panel, 0).theme_type_variation).is_equal("quiet")


func test_every_form_draws_a_value_that_is_not_recorded() -> void:
	var panel: ThingPanel = _panel(Invented.rows(), Invented.source(), 3)
	assert_str((panel.get_node("Body/Title") as Label).text).is_equal("Zorb\u00a03")
	assert_array(_texts(panel)).contains_exactly([
		"Glim: not recorded", "Quon: not recorded", "Vim: not recorded", "Pal: not recorded", "Crew: not recorded"])
	assert_str(_status(panel, 0).theme_type_variation).is_equal("missing")


func test_every_form_is_left_out_as_its_row_says() -> void:
	for case: Array in [["missing", 3, 2], ["null", 2, 3]]:
		var data: Dictionary = Invented.rows()
		for fact: Dictionary in data["facts"]:
			fact["leave_out"] = case[0]
		assert_array(_texts(_panel(data, Invented.source(), case[1]))).is_empty()
		assert_int(_texts(_panel(data, Invented.source(), case[2])).size()).is_equal(5)


func test_a_row_left_out_for_both_shows_only_a_known_value() -> void:
	var data: Dictionary = Invented.rows()
	for fact: Dictionary in data["facts"]:
		fact["leave_out"] = "both"
	assert_array(_texts(_panel(data, Invented.source(), 2))).is_empty()
	assert_array(_texts(_panel(data, Invented.source(), 3))).is_empty()
	assert_int(_texts(_panel(data, Invented.source(), 1)).size()).is_equal(5)


func test_a_fact_is_added_and_taken_away_by_the_lists_alone() -> void:
	var data: Dictionary = Invented.rows()
	(data["facts"] as Array).append({"name": "zest", "value": "quon_v", "form": "number"})
	(data["pages"][0]["facts"] as Array).append("zest")
	var panel: ThingPanel = _panel(data, Invented.source(), 1)
	assert_array(_texts(panel)).contains(["7"])
	(data["pages"][0]["facts"] as Array).erase("zest")
	panel.show_thing(panel.thing, Invented.source(), Invented.lists(data))
	assert_int(_texts(panel).size()).is_equal(5)
	assert_array(_texts(panel)).not_contains(["7"])


func test_facts_are_swapped_and_moved_to_another_page_by_the_lists_alone() -> void:
	var data: Dictionary = Invented.rows()
	data["pages"][0]["facts"] = ["quon", "glim"]
	data["pages"][1]["facts"] = ["murk", "vim"]
	var panel: ThingPanel = _panel(data, Invented.source(), 1)
	assert_array(_texts(panel)).contains_exactly(["Quon: 7", "Glim: sniffing about"])
	panel.choose_page("deep")
	assert_array(_texts(panel)).contains_exactly(["Murk: Deep thing", "Vim: 12 / 20"])


func test_only_the_values_of_the_shown_page_are_asked() -> void:
	var source: Invented.Invented = Invented.source()
	var panel: ThingPanel = _panel(Invented.rows(), source, 1)
	assert_array(source.asked).not_contains(["murk_v"])
	source.asked.clear()
	panel.choose_page("deep")
	assert_array(source.asked).contains_exactly(["label_v", "murk_v"])


func test_the_chosen_page_stays_for_the_next_thing() -> void:
	var source: Invented.Invented = Invented.source()
	var panel: ThingPanel = _panel(Invented.rows(), source, 1)
	panel.choose_page("deep")
	panel.show_thing(Invented.zorb(2), source, Invented.lists(Invented.rows()))
	assert_str(panel.page()).is_equal("deep")


func test_updating_makes_no_new_nodes() -> void:
	var source: Invented.Invented = Invented.source()
	var lists: HudLists = Invented.lists(Invented.rows())
	var panel: ThingPanel = _panel(Invented.rows(), source, 1)
	panel.show_thing(Invented.zorb(1), source, lists)
	var before: Array = panel.find_children("*", "", true, false)
	for turn: int in 100:
		source.put(Invented.zorb(1), "quon_v", float(turn))
		panel.show_thing(Invented.zorb(1 + turn % 3), source, lists)
	panel.show_thing(Invented.zorb(1), source, lists)
	assert_array(panel.find_children("*", "", true, false)).contains_same_exactly(before)
	assert_array(_texts(panel)).contains(["Quon: 99"])


func test_two_panels_stand_with_two_things_and_with_two_sources() -> void:
	var source: Invented.Invented = Invented.source()
	var other: Invented.Invented = Invented.source()
	other.put(Invented.zorb(1), "quon_v", 8.0)
	var first: ThingPanel = _panel(Invented.rows(), source, 1)
	var second: ThingPanel = _panel(Invented.rows(), source, 2)
	var third: ThingPanel = _panel(Invented.rows(), other, 1)
	assert_array(_texts(first)).contains(["Quon: 7"])
	assert_array(_texts(second)).contains(["Quon: none"])
	assert_array(_texts(third)).contains(["Quon: 8"])


func test_a_press_on_a_name_asks_to_open_it() -> void:
	var panel: ThingPanel = _panel(Invented.rows(), Invented.source(), 1)
	_opened.clear()
	panel.open_asked.connect(func(thing: Thing) -> void: _opened.append(thing.id))
	(panel.get_node("Body/Facts").get_child(3).get_node("Shown") as Button).pressed.emit()
	(panel.get_node("Body/Facts").get_child(4).get_node("Shown/Rows").get_child(1) as Button).pressed.emit()
	assert_array(_opened).contains_exactly([2, 3])


func test_an_invented_kind_is_opened_left_by_a_link_and_come_back_to() -> void:
	var source: Invented.Invented = Invented.source()
	var shared: SharedState = SharedState.new(PlayClock.new(RecordRowsForTests.record([])))
	var panel: ThingPanel = _panel(Invented.rows(), source, 1)
	var shows: Callable = func() -> void: panel.show_thing(shared.shown(), source, Invented.lists(Invented.rows()))
	panel.open_asked.connect(shared.open)
	panel.back_asked.connect(shared.back)
	shared.open(Invented.zorb(1))
	(panel.get_node("Body/Facts").get_child(3).get_node("Shown") as Button).pressed.emit()
	shows.call()
	assert_str((panel.get_node("Body/Title") as Label).text).is_equal("Brall 2")
	assert_bool(shared.can_go_back()).is_true()
	panel.back_asked.emit()
	shows.call()
	assert_str((panel.get_node("Body/Title") as Label).text).is_equal("Brall 1")


func test_a_list_of_500_names_makes_only_the_visible_rows() -> void:
	var source: Invented.Invented = Invented.source()
	var crew: Array = []
	for id: int in 500:
		crew.append(Invented.zorb(100 + id))
	source.put(Invented.zorb(1), "crew_v", crew)
	var panel: ThingPanel = _panel(Invented.rows(), source, 1)
	var form: Node = panel.get_node("Body/Facts").get_child(4)
	var rows: Node = form.get_node("Shown/Rows")
	var seen: int = panel.get_theme_constant(&"rows_shown", &"link")
	assert_int(rows.get_child_count()).is_equal(seen)
	assert_int(source.asked.count("label_v")).is_less(seen + 5)
	(form.get_node("Shown/Scroll") as VScrollBar).value = 500.0
	assert_str((rows.get_child(seen - 1) as Button).text).is_equal("Zorb\u00a0599")
	assert_int(rows.get_child_count()).is_equal(seen)


func test_a_kind_that_no_list_has_is_shown_by_its_plain_name() -> void:
	var panel: ThingPanel = _panel(Invented.rows(), Invented.source(), 1)
	panel.show_thing(Thing.new("odd_one", 4), Invented.source(), Invented.lists(Invented.rows()))
	assert_str((panel.get_node("Body/Title") as Label).text).is_equal("Odd one\u00a04")
	assert_array(_texts(panel)).is_empty()


func test_another_theme_changes_every_panel() -> void:
	var first: ThingPanel = _panel(Invented.rows(), Invented.source(), 1)
	var second: ThingPanel = _panel(Invented.rows(), Invented.source(), 3)
	var other: Theme = (first.theme.duplicate(true)) as Theme
	other.set_color(&"font_color", &"value", other.get_color(&"font_color", &"value").inverted())
	other.set_constant(&"width", &"panel", other.get_constant(&"width", &"panel") + 40)
	for panel: ThingPanel in [first, second]:
		var title: Label = panel.get_node("Body/Facts").get_child(0).get_node("Shown")
		var colour: Color = title.get_theme_color(&"font_color")
		var width: float = panel.custom_minimum_size.x
		panel.theme = other
		assert_bool(title.get_theme_color(&"font_color") != colour).is_true()
		assert_float(panel.custom_minimum_size.x).is_equal(width + 40.0)


func _panel(data: Dictionary, source: PanelSource, id: int) -> ThingPanel:
	var panel: ThingPanel = auto_free(PANEL.instantiate())
	add_child(panel)
	panel.show_thing(Invented.zorb(id), source, Invented.lists(data))
	return panel


func _status(panel: ThingPanel, index: int) -> Label:
	return panel.get_node("Body/Facts").get_child(index).get_node("Status")


## "Word: what is drawn" of each row that is not left out.
func _texts(panel: ThingPanel) -> Array[String]:
	var out: Array[String] = []
	for form: HudForm in panel.get_node("Body/Facts").get_children():
		if not form.visible:
			continue
		var drawn: PackedStringArray = []
		var shown: Control = form.get_node("Shown")
		if (form.get_node("Status") as Label).visible:
			drawn.append((form.get_node("Status") as Label).text)
		elif shown is Label or shown is Button:
			drawn.append(shown.get("text"))
		elif shown.has_node("Amount"):
			drawn.append((shown.get_node("Amount") as Label).text)
		else:
			for row: Button in shown.get_node("Rows").get_children():
				if row.visible:
					drawn.append(row.text)
		var word: Label = form.get_node("Word")
		var line: String = ("%s: " % word.text if word.visible else "") + ", ".join(drawn)
		out.append(line.replace(HudTelling.JOIN, " "))
	return out
