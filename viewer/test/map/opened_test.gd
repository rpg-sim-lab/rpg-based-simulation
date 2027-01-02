extends GdUnitTestSuite
## A click opens, and what is open or under the mouse is marked.

const Rows = preload("../core/record_rows_for_tests.gd")


static func _body(x: int, y: int, people: String = "goblin_warband") -> Dictionary:
	return {"position": [x, y], "faction_id": people, "lodged_in": null}


## Body 1 walks right, 2 lives in the inn, 3 stands in front of the inn, 4 dies at tick 2 and goes at tick 3,
## 5 is born at tick 2.
func _record_file() -> String:
	var header: Dictionary = Rows.header()
	header["world"] = {"terrain": {"width": 60, "height": 40, "names": [], "runs": []},
		"buildings": [{"id": 100, "kind": "inn", "position": [10, 5]}, {"id": 101, "kind": "shop",
			"position": [16, 5]}]}
	var lodged: Dictionary = _body(10, 5)
	lodged["lodged_in"] = 100
	var rows: Array = [Rows.key(0, {"1": _body(5, 5), "2": lodged, "3": _body(16, 5, "moon_cult"),
			"4": _body(8, 8)}),
		Rows.change(1, {"1": {"position": [6, 5]}}),
		Rows.mark(2, "death", 4), Rows.change(2, {"4": {"hp": 0, "alive": false}, "5": _body(12, 8)}),
		Rows.mark(3, "gone", 4), Rows.change(3, {}), {"type": "footer", "t": 3}]
	var lines: PackedStringArray = [JSON.stringify(header)]
	for index: int in rows.size():
		var row: Dictionary = (rows[index] as Dictionary).duplicate()
		row["seq"] = index + 1
		lines.append(JSON.stringify(row))
	var path: String = create_temp_dir("opened").path_join("opened.jsonl")
	FileAccess.open(path, FileAccess.WRITE).store_string("\n".join(lines) + "\n")
	return path


func _main(tick: int = 0) -> Node2D:
	var main: Node2D = (load("res://main.tscn") as PackedScene).instantiate()
	main.words = ["--record", _record_file(), "--tick", str(tick)]
	add_child(main)
	auto_free(main)
	main.set_process(false)
	main.camera.center_on(Vector2(11, 6) * 16.0, main.hud.free_area().get_center())
	main._apply()
	return main


## The screen pixel of a point given in tiles.
func _screen(main: Node2D, x: float, y: float) -> Vector2:
	return main.view.position + Vector2(x, y) * 16.0 * main.camera.zoom


func _mouse(main: Node2D, at: Vector2, pressed: bool) -> void:
	var event: InputEventMouseButton = InputEventMouseButton.new()
	event.button_index = MOUSE_BUTTON_LEFT
	event.position = at
	event.pressed = pressed
	main._unhandled_input(event)


func _click(main: Node2D, at: Vector2) -> void:
	_mouse(main, at, true)
	_mouse(main, at, false)


func _shapes(main: Node2D) -> Array:
	return main.view.objects.opened.shapes.map(func(shape: Dictionary) -> String: return shape["shape"])


func _middles(objects: ObjectLayer) -> Array:
	return objects.member_lines.lines.map(func(line: Rect2) -> Vector2: return line.get_center())


func _opened(main: Node2D) -> String:
	var thing: Thing = main.hud.shared.shown()
	return "" if thing == null else "%s %s" % [thing.kind, thing.id]


func test_a_click_opens_the_body_or_building_under_it_and_the_camera_stays() -> void:
	var main: Node2D = _main()
	var at: Vector2 = main.view.position
	for zoom: int in [1, 2, 4]:
		main.view.set_zoom(zoom)
		main.camera.zoom = zoom
		main.camera.center_on(Vector2(11, 6) * 16.0)
		main._apply()
		main.hud.shared.close()
		at = main.view.position
		_click(main, _screen(main, 5.5, 5.5))
		assert_str(_opened(main)).is_equal("creature 1")
		_click(main, _screen(main, 10.5, 5.5))
		assert_str(_opened(main)).is_equal("building 100")
		# Ground opens nothing and closes nothing.
		_click(main, _screen(main, 13.5, 3.5))
		assert_str(_opened(main)).is_equal("building 100")
		# A body before the building it stands in front of.
		_click(main, _screen(main, 16.5, 5.5))
		assert_str(_opened(main)).is_equal("creature 3")
		assert_vector(main.view.position).is_equal(at)
	assert_int(main.source.clock.tick).is_equal(0)


func test_a_drag_and_a_press_not_seen_open_nothing() -> void:
	var main: Node2D = _main()
	var from: Vector2 = _screen(main, 5.5, 5.5)
	_mouse(main, from, true)
	main.camera.move(from + Vector2(40, 0))
	main.camera.move(from)
	_mouse(main, from, false)
	assert_str(_opened(main)).is_empty()
	# The press began on a panel: only the release comes.
	_mouse(main, _screen(main, 5.5, 5.5), false)
	assert_str(_opened(main)).is_empty()


func test_the_ring_follows_the_body_and_stays_where_it_was_last() -> void:
	var main: Node2D = _main()
	var layer: OpenedLayer = main.view.objects.opened
	main.hud.shared.open(Thing.new(Thing.CREATURE, 1))
	assert_array(_shapes(main)).is_equal([OpenedLayer.RING])
	assert_float(layer.shapes[0]["center"].x).is_equal(5.5 * 16.0)
	# Half of the way between two ticks.
	main.source.clock.jump(1)
	main.view.refresh(0.5)
	assert_float(layer.shapes[0]["center"].x).is_equal(6.0 * 16.0)
	main.hud.shared.open(Thing.new(Thing.CREATURE, 2))
	assert_array(_shapes(main)).is_equal([OpenedLayer.CORNERS])
	# Dead at tick 2, gone at tick 3: the ring stays on its tile.
	main.hud.shared.open(Thing.new(Thing.CREATURE, 4))
	for tick: int in [2, 3]:
		main.source.clock.jump(tick)
		assert_array(_shapes(main)).is_equal([OpenedLayer.RING])
		assert_float(layer.shapes[0]["center"].x).is_equal(8.5 * 16.0)
	# Before its birth there is no place.
	main.hud.shared.open(Thing.new(Thing.CREATURE, 5))
	main.source.clock.jump(1)
	assert_array(_shapes(main)).is_empty()


func test_back_restores_the_thing_and_its_ring_and_closing_takes_it_away() -> void:
	var main: Node2D = _main()
	main.hud.shared.open(Thing.new(Thing.CREATURE, 1))
	main.hud.shared.open(Thing.new(Thing.BUILDING, 101))
	assert_array(_shapes(main)).is_equal([OpenedLayer.CORNERS])
	main.hud.shared.back()
	assert_array(_shapes(main)).is_equal([OpenedLayer.RING])
	main.hud.shared.close()
	assert_array(_shapes(main)).is_empty()


func test_the_opened_creature_has_an_arrow_over_its_head_at_one_size() -> void:
	var main: Node2D = _main()
	var arrow: OpenedArrow = main.view.arrow
	assert_bool(arrow.visible).is_false()
	main.hud.shared.open(Thing.new(Thing.CREATURE, 1))
	for zoom: int in [1, 2, 4]:
		main.view.set_zoom(zoom)
		assert_bool(arrow.visible).is_true()
		assert_float(arrow.scale.x * zoom).is_equal_approx(1.0, 0.001)
		assert_float(arrow.position.x).is_equal_approx(5.5 * 16.0, 1.0 / zoom)
		var head: float = BodyLooks.top_of(main.view._bodies_at[Vector2i(5, 5)], 12.0 / zoom)
		assert_float(arrow.position.y).is_less(head)
	assert_int(arrow.z_index).is_greater(MarkLayer.ABOVE)
	# The one under the mouse gets none, a lodged one and a building none.
	main.hud.shared.close()
	main.view.hover(Thing.new(Thing.CREATURE, 1))
	assert_bool(arrow.visible).is_false()
	for thing: Thing in [Thing.new(Thing.CREATURE, 2), Thing.new(Thing.BUILDING, 101)]:
		main.hud.shared.open(thing)
		assert_bool(arrow.visible).is_false()


func test_an_event_has_its_tile_marked() -> void:
	# The death of body 4 on tile (8, 8) at tick 2; before that tick nothing is known of it.
	var main: Node2D = _main()
	main.hud.shared.open(Thing.new(Thing.EVENT, "death/2/4"))
	assert_array(_shapes(main)).is_empty()
	main.source.clock.jump(2)
	assert_array(_shapes(main)).is_equal([OpenedLayer.CORNERS])
	assert_that(main.view.objects.opened.shapes[0]["rect"]).is_equal(Rect2(128, 128, 16, 16))


func test_a_people_has_a_line_at_each_member_in_view_also_at_a_building() -> void:
	var main: Node2D = _main()
	var objects: ObjectLayer = main.view.objects
	main.hud.shared.open(Thing.new(Thing.PEOPLE, "goblin_warband"))
	for zoom: int in [1, 2]:
		main.view.set_zoom(zoom)
		# Bodies 1 and 4 outside, and the inn with body 2 in it.
		assert_array(objects.member_lines.lines).has_size(3)
		assert_that(objects.member_lines.color).is_equal(Color.html("#FF8E00"))
		assert_array(_shapes(main)).is_empty()
	# A line moves with its body: half way from (5,5) to (6,5) at the next tick.
	main.source.clock.jump(1)
	var before: Array = _middles(objects)
	main.view.refresh(0.5)
	assert_array(_middles(objects)).is_not_equal(before)
	# The dead are no members; one is born.
	main.source.clock.jump(2)
	assert_array(objects.member_lines.lines).has_size(3)
	main.hud.shared.close()
	assert_array(objects.member_lines.lines).is_empty()
	assert_that(main.view.peoples.color_of("nobody_knows_them")).is_equal(Color.html("#A0A0A0"))


## The pictures of the first body entry at `tile`.
func _sprites(main: Node2D, tile: Vector2i) -> Array:
	return (main.view._bodies_at[tile] as Dictionary)["sprites"]


func _key(main: Node2D, code: Key) -> void:
	var event: InputEventKey = InputEventKey.new()
	event.keycode = code
	event.pressed = true
	main._unhandled_input(event)


func test_the_peoples_switch_gives_every_body_the_dot_of_its_people() -> void:
	var main: Node2D = _main()
	var peoples: PeoplesLooks = main.view.peoples
	var houses: Array = main.view.objects._standing_pool.get_children()
	main.view.set_zoom(1)
	assert_object(_sprites(main, Vector2i(5, 5))[0]["image"]).is_same(peoples.plain_dot())
	_key(main, KEY_P)
	assert_bool(main.hud.shared.filter(SharedState.PEOPLES, false)).is_true()
	assert_object(_sprites(main, Vector2i(5, 5))[0]["image"]).is_same(peoples.dot("goblin_warband"))
	assert_object(_sprites(main, Vector2i(16, 5))[0]["image"]).is_same(peoples.dot("moon_cult"))
	# Beside the feet from the middle step on; from zoom 3 twice as large and a little over the figure.
	for zoom: int in [2, 3, 4]:
		main.view.set_zoom(zoom)
		var sprites: Array = _sprites(main, Vector2i(5, 5))
		var dot: Dictionary = sprites[-1]
		assert_object(dot["image"]).is_same(peoples.dot("goblin_warband"))
		assert_float(dot["scale"] * zoom).is_equal_approx(2.0 if zoom >= 3 else 1.0, 0.001)
		var figure: Dictionary = sprites[0]
		var right: float = figure["at"].x + (figure["image"] as Image).get_used_rect().end.x
		assert_float((right - dot["at"].x) * zoom).is_equal_approx(6.0 if zoom >= 3 else 0.0, 0.001)
		# The goblins' diamond is 11 pixels high.
		assert_float(dot["at"].y + 11.0 * dot["scale"]).is_equal_approx(6.0 * 16.0, 0.001)
		assert_float(dot["at"].x).is_greater(5.5 * 16.0)
	# The inn shows the dot of the one inside beside its number, the empty shop none.
	var dots: Array = houses.filter(func(node: ThingNode) -> bool: return node._dot != null and node._dot.visible)
	assert_array(dots).has_size(1)
	assert_int((dots[0] as ThingNode).thing_id).is_equal(100)
	# Closing a panel leaves the switch on.
	main.hud.shared.open(Thing.new(Thing.WORLD, null))
	main.hud.shared.close()
	assert_bool(main.hud.shared.filter(SharedState.PEOPLES, false)).is_true()
	_key(main, KEY_P)
	assert_array(_sprites(main, Vector2i(5, 5))).has_size(1)
	assert_bool((dots[0] as ThingNode)._dot.visible).is_false()


func test_every_people_of_the_table_has_its_own_pair_and_an_unknown_one_is_hollow_grey() -> void:
	var peoples: PeoplesLooks = PeoplesLooks.read()
	var pairs: Dictionary = {}
	for people: String in peoples._table["peoples"]:
		pairs[[peoples.shape_name(people), peoples.color_of(people)]] = people
	assert_int(pairs.size()).is_equal(17)
	for people: String in ["", "nobody_knows_them"]:
		var dot: Image = peoples.dot(people)
		assert_float(dot.get_pixel(4, 4).a).is_equal(0.0)
		assert_that(dot.get_pixel(4, 1)).is_equal(Color.html("#A0A0A0"))
	assert_object(peoples.dot("moon_cult")).is_same(peoples.dot("moon_cult"))
	assert_vector(Vector2(peoples.dot("moon_cult").get_size())).is_equal(Vector2(11, 11))


func test_of_equal_numbers_in_a_building_the_first_people_by_id_shows() -> void:
	assert_str(BodyPlaces._most({"moon_cult": 2, "dragon_cult": 2, "": 5})).is_equal("dragon_cult")
	assert_str(BodyPlaces._most({"moon_cult": 3, "dragon_cult": 2})).is_equal("moon_cult")
	assert_str(BodyPlaces._most({"": 1})).is_equal("")


func test_the_outline_under_the_mouse_is_weaker_and_follows_the_world() -> void:
	var main: Node2D = _main()
	var layer: OpenedLayer = main.view.objects.opened
	main._mouse = _screen(main, 5.5, 5.5)
	main._look_under_mouse()
	assert_array(_shapes(main)).is_equal([OpenedLayer.RING])
	assert_float(layer.shapes[0]["strength"]).is_equal(0.5)
	# The world moves on under the still mouse: the body has left the tile.
	main.source.clock.jump(1)
	main._look_under_mouse()
	assert_array(_shapes(main)).is_empty()
	# What is open has one outline only, at full strength.
	main.hud.shared.open(Thing.new(Thing.CREATURE, 1))
	main._mouse = _screen(main, 6.5, 5.5)
	main._look_under_mouse()
	assert_array(_shapes(main)).is_equal([OpenedLayer.RING])
	assert_float(layer.shapes[0]["strength"]).is_equal(1.0)


func test_over_a_panel_nothing_is_under_the_mouse_and_a_click_stays_with_it() -> void:
	var main: Node2D = _main()
	main.hud.shared.open(Thing.new(Thing.WORLD, null))
	await get_tree().process_frame
	await get_tree().process_frame
	# Its corner: no link of the page lies there.
	var on_panel: Vector2 = main.hud.panels["opened"].get_global_rect().position + Vector2(3, 3)
	# The map lies so that a body is under the panel.
	main.camera.center_on(Vector2(5.5, 5.5) * 16.0, on_panel)
	main._apply()
	for pressed: bool in [true, false]:
		var event: InputEventMouseButton = InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.position = on_panel
		event.global_position = on_panel
		event.pressed = pressed
		get_viewport().push_input(event)
	var motion: InputEventMouseMotion = InputEventMouseMotion.new()
	motion.position = on_panel
	motion.global_position = on_panel
	get_viewport().push_input(motion)
	main._look_under_mouse()
	assert_str(_opened(main)).is_equal("world <null>")
	assert_object(main.view.hovered).is_null()
