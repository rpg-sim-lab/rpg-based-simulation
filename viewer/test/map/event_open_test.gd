extends GdUnitTestSuite
## An opened event takes clock and map to it; links, back, previous and next lead on and back.

const Rows = preload("../core/record_rows_for_tests.gd")
const DEATH: String = "death/3/2"


## Bodies 1 and 2 are human. 1 reaches a level at tick 1 and kills 2 at tick 3; 3 reaches one at tick 4.
func _record_file() -> String:
	var header: Dictionary = Rows.header()
	header["world"] = {"terrain": {"width": 200, "height": 150, "names": [], "runs": []}, "buildings": []}
	var rows: Array = [{"type": "body", "id": 1, "kind": "human"}, {"type": "body", "id": 2, "kind": "human"},
		Rows.key(0, {"1": {"position": [50, 50], "level": 1, "alive": true},
			"2": {"position": [90, 70], "alive": true},
			"3": {"position": [120, 100], "level": 1, "alive": true}}),
		Rows.change(1, {"1": {"level": 2}}), Rows.change(2, {}),
		{"type": "mark", "t": 3, "kind": "death", "body": 2, "cause": "COMBAT", "killer": 1},
		Rows.change(3, {"2": {"alive": false}}), Rows.change(4, {"3": {"level": 2}}), Rows.change(5, {}),
		{"type": "footer", "t": 5}]
	var lines: PackedStringArray = [JSON.stringify(header)]
	for index: int in rows.size():
		var row: Dictionary = (rows[index] as Dictionary).duplicate()
		row["seq"] = index + 1
		lines.append(JSON.stringify(row))
	var path: String = create_temp_dir("event_open").path_join("event_open.jsonl")
	FileAccess.open(path, FileAccess.WRITE).store_string("\n".join(lines) + "\n")
	return path


## Watched to tick 5, shown at tick 5, at zoom 4 where the map can move.
func _main() -> Node2D:
	var main: Node2D = (load("res://main.tscn") as PackedScene).instantiate()
	main.words = ["--record", _record_file(), "--tick", "5"]
	add_child(main)
	auto_free(main)
	main.set_process(false)
	main.camera.zoom = 4
	main.camera.center_on(Vector2(70, 60) * 16.0, main.hud.free_area().get_center())
	main._apply()
	await _frames(main)
	return main


func _frames(main: Node2D) -> void:
	main.hud.settle()
	await get_tree().process_frame
	await get_tree().process_frame


## The tile in the middle of what no panel covers.
func _middle(main: Node2D) -> Vector2i:
	return Vector2i(main._map_middle().floor())


func _open_row(main: Node2D, id: String) -> void:
	for row: Button in main.hud.news.shown_rows():
		if row.get_meta(NewsPanel.EVENT_ID) == id:
			row.pressed.emit()
			await _frames(main)
			return
	fail("no row of %s" % id)


func _press(main: Node2D, move: String) -> void:
	var button: Button = _move(main, move)
	assert_bool(button.visible and not button.disabled).is_true()
	button.pressed.emit()
	await _frames(main)


func _move(main: Node2D, move: String) -> Button:
	for button: Button in main.hud.thing_panel.get_node("Body/Head").get_children():
		if button.get_meta(&"move") == move:
			return button
	return null


func _link(main: Node2D, text: String) -> void:
	for node: Node in main.hud.thing_panel.find_children("*", "Button", true, false):
		if _spaced((node as Button).text) == text and (node as Button).is_visible_in_tree():
			(node as Button).pressed.emit()
			await _frames(main)
			return
	fail("no link %s" % text)


func _shown(main: Node2D) -> String:
	var thing: Thing = main.hud.shared.shown()
	return "" if thing == null else "%s %s" % [thing.kind, thing.id]


func _title(main: Node2D) -> String:
	return _spaced((main.hud.thing_panel.get_node("Body/Title") as Label).text)


## The space between a kind and its number does not break; read here as a plain one.
static func _spaced(text: String) -> String:
	return text.replace(HudTelling.JOIN, " ")


func test_an_opened_event_pauses_goes_to_its_tick_and_place_and_keeps_the_zoom() -> void:
	var main: Node2D = await _main()
	var before: Vector2 = main.view.position
	main.source.clock.jump(3)
	main.source.clock.jump(5)
	await _open_row(main, DEATH)
	assert_str(_shown(main)).is_equal("event " + DEATH)
	assert_bool(main.source.clock.playing).is_false()
	assert_int(main.source.clock.tick).is_equal(3)
	assert_int(main.camera.zoom).is_equal(4)
	assert_that(_middle(main)).is_equal(Vector2i(90, 70))
	assert_str(_title(main)).is_equal("Human 1 killed Human 2")
	# Back to nothing open: the tick and the middle of the map from before.
	main.hud.shared.back()
	await _frames(main)
	assert_str(_shown(main)).is_empty()
	assert_int(main.source.clock.tick).is_equal(5)
	assert_vector(main.view.position).is_equal_approx(before, Vector2.ONE * 4.0)


func test_from_the_killer_to_the_victim_and_back_gives_the_same_thing_page_and_tick() -> void:
	var main: Node2D = await _main()
	await _open_row(main, DEATH)
	var at: Vector2 = main.view.position
	# Opening anything else moves neither the clock nor the map.
	await _link(main, "Human 1")
	assert_str(_shown(main)).is_equal("creature 1")
	assert_int(main.source.clock.tick).is_equal(3)
	assert_vector(main.view.position).is_equal(at)
	var page: String = main.hud.thing_panel.page()
	main.source.clock.jump(4)
	await _frames(main)
	main.hud.open(Thing.new(Thing.CREATURE, 2))
	await _frames(main)
	await _press(main, "back")
	assert_str(_shown(main)).is_equal("creature 1")
	assert_str(main.hud.thing_panel.page()).is_equal(page)
	assert_int(main.source.clock.tick).is_equal(4)
	await _press(main, "back")
	assert_str(_shown(main)).is_equal("event " + DEATH)
	assert_int(main.source.clock.tick).is_equal(3)


func test_previous_and_next_are_of_the_creature_opened_last_when_it_takes_part() -> void:
	var main: Node2D = await _main()
	await _open_row(main, DEATH)
	# No creature was opened: the world's events, to both ends.
	await _press(main, "next")
	assert_str(_shown(main)).is_equal("event level_up/4/3")
	assert_bool(_move(main, "next").disabled).is_true()
	await _press(main, "previous")
	await _press(main, "previous")
	assert_str(_shown(main)).is_equal("event level_up/1/1")
	assert_bool(_move(main, "previous").disabled).is_true()
	# Creature 1 was opened: from its level up the next of its events is the death.
	main.hud.open(Thing.new(Thing.CREATURE, 1))
	main.hud.open(Thing.new(Thing.EVENT, "level_up/1/1"))
	await _frames(main)
	await _press(main, "next")
	assert_str(_shown(main)).is_equal("event " + DEATH)
	assert_bool(_move(main, "next").disabled).is_true()


func test_go_to_moves_only_the_map() -> void:
	var main: Node2D = await _main()
	main.hud.open(Thing.new(Thing.CREATURE, 3))
	await _frames(main)
	assert_object(_move(main, "previous")).is_null()
	await _press(main, "go_to")
	assert_that(_middle(main)).is_equal(Vector2i(120, 100))
	assert_int(main.source.clock.tick).is_equal(5)
	assert_str(_shown(main)).is_equal("creature 3")


func test_the_opened_event_tells_its_lines_and_what_led_to_it() -> void:
	var main: Node2D = await _main()
	await _open_row(main, DEATH)
	var seen: Array = []
	for node: Node in main.hud.thing_panel.find_children("*", "", true, false):
		if (node is Label or node is Button) and (node as Control).is_visible_in_tree():
			seen.append(_spaced(str(node.get("text"))))
	assert_array(seen).contains(["Who", "Human 1", "Whom", "Human 2", "Cause", "A fight", "When",
		"Day 1, tick 3", "What led to it", "Human 1 reached level 2"])
	assert_array(seen).not_contains(["Blows", "not recorded"])
	await _link(main, "Human 1 reached level 2")
	assert_str(_shown(main)).is_equal("event level_up/1/1")
	assert_int(main.source.clock.tick).is_equal(1)
