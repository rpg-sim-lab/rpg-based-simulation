extends GdUnitTestSuite
## The forms of lists, bars, lines and switches alone, with invented values and words.

const Invented: GDScript = preload("res://test/hud/invented_for_tests.gd")
const THEME: Theme = preload("res://hud/hud_theme.tres")

var _opened: Array = []
var _switched: Array = []


func test_comparison_bars_none_one_and_equal_numbers() -> void:
	var row: HudRows.Fact = _fact({"label": "ate"})
	var words: HudWords = _words({"ate": "{eater} ate {food}", "plum": "A plum"})
	var form: HudForm = _form("compare")
	form.show_value(row, _values([]), words)
	assert_int(form.state).is_equal(HudForm.State.EMPTY)
	form.show_value(row, _values([{"eater": Invented.zorb(1), "food": "plum", "count": 3}]), words)
	assert_array(_bars(form)).is_equal([["Zorb 1|ate|A plum", 3.0, 3.0, "3"]])
	# Equal numbers have equal bars, a value nobody knows says so, and a longer list before leaves no row behind.
	form.show_value(row, _values([{"eater": null, "food": "plum", "count": 2},
		{"eater": Invented.zorb(2), "food": null, "count": 2}]), words)
	assert_array(_bars(form)).is_equal(
		[["not recorded|ate|A plum", 2.0, 2.0, "2"], ["Zorb 2|ate|not recorded", 2.0, 2.0, "2"]])
	form.show_value(row, _values([{"eater": Invented.zorb(1), "food": "plum", "count": 1}]), words)
	assert_array(_bars(form)).has_size(1)
	form.open_asked.connect(func(thing: Thing) -> void: _opened.append(thing.id))
	for part: Button in form.get_node("Shown").get_child(0).get_node("Label").get_children():
		if not part.disabled:
			part.pressed.emit()
	assert_array(_opened).is_equal([1])


func test_comparison_bars_stop_at_the_themes_number_and_say_how_many_more() -> void:
	var row: HudRows.Fact = _fact({"label": "ate"})
	var words: HudWords = _words({"ate": "{food}", HudWords.MORE: "and {count} more"})
	var form: HudForm = _form("compare")
	var most: int = form.get_theme_constant(&"entries", &"words_line")
	var entries: Array = []
	for index: int in most + 3:
		entries.append({"food": "plum", "count": 100 - index})
	form.show_value(row, _values(entries), words)
	assert_array(_bars(form)).has_size(most)
	assert_bool((form.get_node("More") as Label).visible).is_true()
	assert_str((form.get_node("More") as Label).text).is_equal("and 3 more")
	form.show_value(row, _values(entries.slice(0, most)), words)
	assert_bool((form.get_node("More") as Label).visible).is_false()
	form.show_value(row, FormValues.new(), words)
	assert_bool((form.get_node("More") as Label).visible).is_false()


func test_a_line_has_steps_leaves_gaps_open_and_keeps_its_scale() -> void:
	var line: NumberLine = NumberLine.new()
	line.from = 0
	line.to = 40
	line.ticks = [0, 10, 30]
	line.values = [2, 4, 1]
	line.gaps = [Vector2i(15, 19)]
	var form: HudForm = _form("line")
	var graph: LineGraph = form.get_node("Shown")
	# The theme's height is 56.
	graph.size = Vector2(106, 56)
	var values: FormValues = _values(line)
	values.until = 100
	form.show_value(_fact(), values, _words())
	var runs: Array[PackedVector2Array] = graph.runs()
	assert_int(runs.size()).is_equal(2)
	# 100 across for ticks 0 to 100 and 50 down for 4 to 0, inside a margin of 3.
	assert_array(Array(runs[0])).is_equal([Vector2(3, 28), Vector2(13, 28), Vector2(13, 3), Vector2(18, 3)])
	assert_array(Array(runs[1])).is_equal([Vector2(23, 3), Vector2(33, 3), Vector2(33, 40.5), Vector2(43, 40.5)])
	var one: NumberLine = NumberLine.new()
	one.ticks = [0]
	one.values = [0]
	graph.show_line(one, 100)
	assert_array(Array(graph.runs()[0])).is_equal([Vector2(3, 53), Vector2(3, 53)])
	form.show_value(_fact(), FormValues.new(), _words())
	assert_int(form.state).is_equal(HudForm.State.NOT_RECORDED)


func test_500_rows_make_only_the_seen_ones_and_every_row_can_be_reached() -> void:
	var things: Array = []
	for id: int in 500:
		things.append(Invented.zorb(id))
	var form: HudForm = _form("rows")
	var values: FormValues = _values(things)
	values.value_of = func(thing: Thing, name: String) -> FactValue:
		return FactValue.known(thing.id) if name == "heft" else FactValue.not_recorded()
	form.show_value(_fact({"row_number": "heft"}), values, _words())
	await get_tree().process_frame
	await get_tree().process_frame
	var seen: int = form.get_theme_constant(&"rows_shown", &"list_rows")
	assert_int(form.call(&"made_rows")).is_equal(seen)
	assert_array(_names(form)).contains(["Zorb 0"])
	(form.get_node("Shown/Scroll") as VScrollBar).value = 500.0
	assert_str(_names(form)[-1]).is_equal("Zorb 499")
	assert_int(form.call(&"made_rows")).is_equal(seen)
	var last: Control = (form.call(&"shown_rows") as Array)[-1]
	assert_float((last.get_node("Bottom/Bar") as ProgressBar).value).is_equal(499.0)
	assert_float((last.get_node("Bottom/Bar") as ProgressBar).max_value).is_equal(499.0)
	form.open_asked.connect(func(thing: Thing) -> void: _opened.append(thing.id))
	_opened.clear()
	(last.get_node("Top/Name") as Button).pressed.emit()
	assert_array(_opened).is_equal([499])


func test_a_switch_shows_what_it_is_given_and_asks_to_be_changed() -> void:
	var form: HudForm = _form("switch")
	var button: CheckButton = form.get_node("Shown")
	form.switched.connect(func(on: bool) -> void: _switched.append(on))
	form.show_value(_fact({"label": "lamp"}), _values(true), _words({"lamp": "Lamp"}))
	assert_bool(button.button_pressed).is_true()
	assert_str(button.text).is_equal("Lamp")
	assert_array(_switched).is_empty()
	button.button_pressed = false
	assert_array(_switched).is_equal([false])


func test_a_value_counted_from_a_tick_says_since_when_and_none_is_quiet() -> void:
	var row: HudRows.Fact = _fact({"word": "in_a_day", "word_since": "from_tick"})
	var words: HudWords = _words({"in_a_day": "In a day", "from_tick": "Since tick {tick}"})
	var form: HudForm = _form("number")
	var values: FormValues = _values(0)
	form.show_value(row, values, words)
	assert_str((form.get_node("Word") as Label).text).is_equal("In a day")
	assert_str(str((form.get_node("Shown") as Label).theme_type_variation)).is_equal("quiet")
	values.value.since = 7
	form.show_value(row, values, words)
	assert_str((form.get_node("Word") as Label).text).is_equal("Since tick 7")


func _form(name: String) -> HudForm:
	var form: HudForm = auto_free(HudForms.make(name))
	form.theme = THEME
	add_child(form)
	form.size.x = 320
	return form


func _fact(fields: Dictionary = {}) -> HudRows.Fact:
	var out: HudRows.Fact = HudRows.Fact.new()
	for field: String in fields:
		out.set(field, fields[field])
	return out


func _words(more: Dictionary = {}) -> HudWords:
	var out: HudWords = HudWords.new()
	out.add(HudWords.NOT_RECORDED, "not recorded")
	out.add(HudWords.EMPTY, "none")
	for key: String in more:
		out.add(key, more[key])
	return out


func _values(data: Variant) -> FormValues:
	var out: FormValues = FormValues.new()
	out.value = FactValue.known(data)
	out.name_of = func(thing: Thing) -> String: return "Zorb %d" % thing.id
	return out


## [the words, the bar's value, its full length, the number] of each entry shown.
func _bars(form: HudForm) -> Array:
	var out: Array = []
	for row: Control in form.get_node("Shown").get_children():
		if not row.visible:
			continue
		var parts: Array = row.get_node("Label").get_children().filter(func(part: Button) -> bool: return part.visible)
		var bar: ProgressBar = row.get_node("Amount/Bar")
		out.append(["|".join(parts.map(func(part: Button) -> String: return part.text)), bar.value, bar.max_value,
			(row.get_node("Amount/Number") as Label).text])
	return out


func _names(form: HudForm) -> Array:
	return (form.call(&"shown_rows") as Array).map(
		func(row: Control) -> String: return (row.get_node("Top/Name") as Button).text)
