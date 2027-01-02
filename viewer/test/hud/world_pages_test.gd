extends GdUnitTestSuite
## The world's two pages, the switch of the map on one of them and its sign beside the number alive, and the page of
## one people, on a small record with the real lists.

const Rows = preload("../core/record_rows_for_tests.gd")
const DEAD: Dictionary = {"alive": false}


func test_the_world_is_opened_on_its_peoples_and_deaths_is_the_other_page() -> void:
	var hud: Hud = _hud()
	(hud.number_panel.get_node("Line/Figure") as Button).pressed.emit()
	await _drawn(hud)
	assert_str((hud.thing_panel.get_node("Body/Title") as Label).text).is_equal("World")
	assert_array(_texts(hud)).contains(["Which peoples live where", "Alive, and the change since tick 0"])
	var rows: Array = _form(hud, 4).call(&"shown_rows")
	# The people that lost one stands first.
	assert_array(rows.map(func(row: Control) -> String:
		return (row.get_node("Top/Name") as Button).text.replace(HudTelling.JOIN, " "))) \
		.is_equal(["People a", "People b"])
	assert_object((rows[0].get_node("Top/Picture") as TextureRect).texture).is_not_null()
	hud.thing_panel.choose_page("world_deaths")
	hud.refresh()
	assert_array(_texts(hud)).contains(["What kills most", "Who kills whom", "killed"])
	# A later tick stays on the chosen page.
	hud.source.clock.jump(1)
	hud.refresh()
	assert_array(_texts(hud)).contains(["Who kills whom"])
	# The number alive leads back to the peoples, though the world is open already.
	(hud.number_panel.get_node("Line/Figure") as Button).pressed.emit()
	hud.refresh()
	assert_array(_texts(hud)).contains(["Which peoples live where"])


func test_the_switch_and_the_maps_filter_are_one_state_and_the_sign_stands_while_it_is_on() -> void:
	var hud: Hud = _hud()
	var sign_button: Button = hud.number_panel.get_node("Line/Sign")
	assert_bool(sign_button.visible).is_false()
	# With the world closed.
	hud.shared.set_filter(SharedState.PEOPLES, true)
	hud.refresh()
	assert_bool(sign_button.visible).is_true()
	sign_button.pressed.emit()
	await _drawn(hud)
	var button: CheckButton = _form(hud, 3).get_node("Shown")
	assert_bool(button.button_pressed).is_true()
	button.button_pressed = false
	assert_bool(hud.shared.filter(SharedState.PEOPLES, true)).is_false()
	hud.refresh()
	assert_bool(sign_button.visible).is_false()
	hud.shared.set_filter(SharedState.PEOPLES, true)
	hud.refresh()
	assert_bool((_form(hud, 3).get_node("Shown") as CheckButton).button_pressed).is_true()


func test_a_people_is_reached_from_its_row_and_says_who_died_and_who_is_alive() -> void:
	var hud: Hud = _hud()
	(hud.number_panel.get_node("Line/Figure") as Button).pressed.emit()
	await _drawn(hud)
	((_form(hud, 4).call(&"shown_rows") as Array)[0].get_node("Top/Name") as Button).pressed.emit()
	await _drawn(hud)
	assert_str(hud.shared.shown().kind).is_equal(Thing.PEOPLE)
	assert_str(str(hud.shared.shown().id)).is_equal("a")
	var texts: Array[String] = _texts(hud)
	assert_array(texts).contains(["Since tick 0", "Born", "Joined", "Died", "Who died", "What killed them",
		"Who is alive", "Creature 2"])
	# None born is said, not left out.
	assert_str((_form(hud, 4).get_node("Shown") as Label).text).is_equal("0")
	assert_array(texts).not_contains(["Creature 1"])
	# When nobody of the people died, who and of what are not asked.
	hud.open(Thing.new(Thing.PEOPLE, "b"))
	await _drawn(hud)
	assert_array(_texts(hud)).contains(["Died"]).not_contains(["Who died", "What killed them"])


func test_a_long_list_at_the_end_of_a_page_takes_the_height_that_is_left() -> void:
	var members: Array = []
	for id: int in range(1, 41):
		members.append([id, "a"])
	var hud: Hud = _hud_of(members)
	var view: SubViewport = hud.get_parent()
	hud.open(Thing.new(Thing.PEOPLE, "a"))
	var place: ScrollContainer = hud.thing_panel.get_parent()
	var least: int = hud.thing_panel.get_theme_constant(&"rows_least", &"name_rows")
	var shown: Array[int] = []
	for height: int in [1400, 1000, 400]:
		view.size = Vector2i(1280, height)
		await _drawn(hud)
		await _drawn(hud)
		shown.append((_form(hud, 9).call(&"shown_rows") as Array).size())
		# Only a page too high for the place scrolls as a whole.
		assert_bool(place.get_v_scroll_bar().visible).is_equal(height == 400)
	assert_int(shown[0]).is_greater(shown[1])
	assert_int(shown[1]).is_greater(least)
	assert_int(shown[2]).is_equal(least)


## The rows of a page have parts named as the screen's own.
func test_the_panels_keep_their_places_when_rows_are_on_the_page() -> void:
	var hud: Hud = _hud()
	(hud.number_panel.get_node("Line/Figure") as Button).pressed.emit()
	await _drawn(hud)
	hud.refresh()
	var column: Node = hud.get_node("Root/Margin/Column")
	assert_object(hud.time_bar.get_parent()).is_same(column.get_node("Bottom"))
	assert_object(hud.number_panel.get_parent()).is_same(column.get_node("Top"))


## People a loses body 1 to body 3 of people b at tick 2.
func _hud() -> Hud:
	return _hud_of([[1, "a"], [2, "a"], [3, "b"]])


## `members`: [id, people] of each body.
func _hud_of(members: Array) -> Hud:
	var bodies: Dictionary = {}
	for entry: Array in members:
		bodies[str(entry[0])] = {"alive": true, "faction_id": entry[1], "level": 1, "hp": 10, "max_hp": 10,
			"position": [1, 1]}
	var record: RunRecord = Rows.record([Rows.key(0, bodies), Rows.change(1, {}),
		{"type": "mark", "t": 2, "kind": "death", "body": 1, "cause": "COMBAT", "killer": 3},
		Rows.change(2, {"1": DEAD}), {"type": "footer", "t": 2}])
	var view: SubViewport = auto_free(SubViewport.new())
	view.size = Vector2i(1280, 900)
	add_child(view)
	var source: Source = Source.new(record)
	var hud: Hud = Hud.make(source, SharedState.new(source.clock), HudLists.read())
	view.add_child(hud)
	hud.sort_now()
	source.clock.jump(2)
	hud.refresh()
	return hud


func _drawn(hud: Hud) -> void:
	hud.refresh()
	await get_tree().process_frame
	await get_tree().process_frame


func _form(hud: Hud, at: int) -> HudForm:
	return hud.thing_panel.get_node("Body/Facts").get_child(at)


func _texts(hud: Hud) -> Array[String]:
	var out: Array[String] = []
	for node: Node in hud.thing_panel.find_children("*", "", true, false):
		if (node is Label or node is Button) and (node as Control).is_visible_in_tree():
			out.append(str(node.get("text")).replace(HudTelling.JOIN, " "))
	return out
