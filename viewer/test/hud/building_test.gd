extends GdUnitTestSuite
## The opened building, and that a finished and a growing file give the same panels at the same watched tick.

const Rows = preload("../core/record_rows_for_tests.gd")
const WIDE: Vector2i = Vector2i(1280, 720)


func test_an_opened_building_says_its_kind_and_who_is_inside() -> void:
	var hud: Hud = await _hud(_record(true))
	hud.source.clock.jump(2)
	hud.open(Thing.new(Thing.BUILDING, 100))
	await _drawn(hud)
	assert_str((hud.thing_panel.get_node("Body/Title") as Label).text).is_equal("Inn")
	# The living who lodge there, each a link; the one of them who dies at 3 is not inside from then on.
	assert_array(_rows(hud)).is_equal(["Human 1", "Human 2", "Human 3"])
	hud.source.clock.jump(3)
	await _drawn(hud)
	assert_array(_rows(hud)).is_equal(["Human 1", "Human 2"])
	var first: Button = (_form(hud).call(&"shown_rows") as Array)[0].get_node("Top/Name")
	first.pressed.emit()
	assert_str(hud.shared.shown().kind).is_equal(Thing.CREATURE)
	hud.shared.back()
	hud.source.clock.jump(4)
	hud.refresh()
	assert_array(_rows(hud)).is_empty()
	assert_str((_form(hud).get_node("Status") as Label).text).is_equal("none")
	assert_str((_form(hud).get_node("Status") as Label).theme_type_variation).is_equal("quiet")


func test_a_kind_of_building_without_a_word_is_shown_by_its_plain_name() -> void:
	var hud: Hud = await _hud(_record(true))
	hud.open(Thing.new(Thing.BUILDING, 101))
	hud.refresh()
	assert_str((hud.thing_panel.get_node("Body/Title") as Label).text).is_equal("Moon well")


func test_a_finished_and_a_growing_file_give_the_same_panels_at_the_same_watched_tick() -> void:
	var seen: Array = []
	for closed: bool in [true, false]:
		var hud: Hud = await _hud(_record(closed))
		hud.source.clock.jump(3)
		hud.source.clock.jump(2)
		hud.open(Thing.new(Thing.BUILDING, 100))
		await _drawn(hud)
		var news: Array = hud.news.shown_rows().map(func(row: Button) -> String: return row.tooltip_text)
		var marks: Array = hud.time_bar.event_marks().map(
			func(mark: Dictionary) -> String: return "%d %s" % [mark["tick"], mark["weight"]])
		seen.append([news, marks, _rows(hud), (hud.number_panel.get_node("Line/Figure") as Button).text])
	assert_array(seen[0][0]).is_not_empty()
	assert_array(seen[0][1]).is_not_empty()
	assert_array(seen[1]).is_equal(seen[0])


func _form(hud: Hud) -> HudForm:
	return hud.thing_panel.get_node("Body/Facts").get_child(0)


func _rows(hud: Hud) -> Array:
	if not (_form(hud).get_node("Shown") as Control).visible:
		return []
	return (_form(hud).call(&"shown_rows") as Array).map(func(row: Control) -> String:
		return (row.get_node("Top/Name") as Button).text.replace(HudTelling.JOIN, " "))


func _drawn(hud: Hud) -> void:
	hud.refresh()
	await get_tree().process_frame
	await get_tree().process_frame


## Bodies 1, 2 and 3 lodge in the inn; 3 dies at 3 while there, 1 and 2 leave at 4. Ticks 0 to 6.
func _record(closed: bool) -> RunRecord:
	var header: Dictionary = Rows.header()
	header["world"] = {"buildings": [{"id": 100, "kind": "inn", "position": [10, 5]},
		{"id": 101, "kind": "moon_well", "position": [16, 5]}]}
	var lodged: Dictionary = {"alive": true, "faction_id": "a", "position": [10, 5], "lodged_in": 100}
	var rows: Array = [{"type": "body", "id": 1, "kind": "human"}, {"type": "body", "id": 2, "kind": "human"},
		{"type": "body", "id": 3, "kind": "human"},
		Rows.key(0, {"1": lodged, "2": lodged, "3": lodged}), Rows.change(1, {}), Rows.change(2, {}),
		{"type": "mark", "t": 3, "kind": "death", "body": 3, "cause": "COMBAT", "killer": null},
		Rows.change(3, {"3": {"alive": false}}),
		Rows.change(4, {"1": {"lodged_in": null}, "2": {"lodged_in": null}}), Rows.change(5, {}), Rows.change(6, {})]
	if closed:
		rows.append({"type": "footer", "t": 6})
	var lines: PackedStringArray = [JSON.stringify(header)]
	for index: int in rows.size():
		var row: Dictionary = (rows[index] as Dictionary).duplicate()
		row["seq"] = index + 1
		lines.append(JSON.stringify(row))
	return RecordReader.read_bytes("\n".join(lines).to_utf8_buffer()).record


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
