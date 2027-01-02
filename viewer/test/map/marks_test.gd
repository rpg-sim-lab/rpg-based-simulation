extends GdUnitTestSuite
## The marks on the map and at the edge of the free area, and going there.

const Rows = preload("../core/record_rows_for_tests.gd")

const FREE: Rect2 = Rect2(100, 50, 600, 400)
## A mark of 36 pixels 12 inside `FREE` reaches this far from its middle (400, 250).
const REACH: Vector2 = Vector2(270, 170)


static func _edge(screens: Array, free: Rect2 = FREE, most: int = 8) -> Array[Dictionary]:
	var places: Array[Dictionary] = []
	for index: int in screens.size():
		places.append({"screen": screens[index], "tile": Vector2i(index, 0), "kind": "fight"})
	return EdgePlaces.of(places, free, 12.0, 36.0, most)


func test_four_sides_and_four_corners_are_pointed_at() -> void:
	for way: Vector2 in [Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1), Vector2(1, 1),
			Vector2(-1, 1), Vector2(1, -1), Vector2(-1, -1)]:
		var marks: Array[Dictionary] = _edge([Vector2(400, 250) + way * REACH * 10.0])
		assert_array(marks).has_size(1)
		assert_vector(marks[0]["at"]).is_equal((Vector2(400, 250) + way * REACH).round())
		assert_vector(marks[0]["towards"]).is_equal_approx((way * REACH).normalized(), Vector2(0.001, 0.001))
	# On the line from the middle to the place, not at the nearest point of the edge.
	assert_vector(_edge([Vector2(1400, 450)])[0]["at"]).is_equal(Vector2(670, 304))


func test_a_place_just_inside_has_no_mark_and_a_narrow_area_holds_one() -> void:
	assert_array(_edge([Vector2(101, 51), Vector2(699, 449)])).is_empty()
	var narrow: Array[Dictionary] = _edge([Vector2(900, 200)], Rect2(0, 0, 40, 400))
	assert_vector(narrow[0]["at"]).is_equal(Vector2(20, 200))


func test_marks_that_would_overlap_are_joined_into_the_nearest_and_their_number_is_limited() -> void:
	var marks: Array[Dictionary] = _edge([Vector2(3000, 260), Vector2(2000, 250), Vector2(-900, 250)])
	assert_array(marks).has_size(2)
	var right: Dictionary = marks.filter(func(mark: Dictionary) -> bool: return mark["at"].x > 400.0)[0]
	assert_int(right["count"]).is_equal(2)
	assert_vector(right["tile"]).is_equal(Vector2i(1, 0))
	assert_array(_edge([Vector2(2000, 250), Vector2(-2000, 250)], FREE, 1)).has_size(1)


## A world of 120 by 90 tiles with a place, a fight far from its start and no end of it before tick 9.
func _record_file() -> String:
	var header: Dictionary = Rows.header()
	header["world"] = {"terrain": {"width": 120, "height": 90, "names": [], "runs": []},
		"places": [{"id": "camp", "kind": "CAMP", "position": [6, 6]}]}
	var rows: Array = [Rows.key(0, {"1": {"position": [5, 5]}, "2": {"position": [100, 70]}}),
		{"type": "mark", "t": 1, "kind": "fight", "attacker": 1, "victim": 2, "damage": 1}, Rows.change(1, {}),
		Rows.change(2, {}), {"type": "footer", "t": 2}]
	var lines: PackedStringArray = [JSON.stringify(header)]
	for index: int in rows.size():
		var row: Dictionary = (rows[index] as Dictionary).duplicate()
		row["seq"] = index + 1
		lines.append(JSON.stringify(row))
	var path: String = create_temp_dir("marks").path_join("fight.jsonl")
	FileAccess.open(path, FileAccess.WRITE).store_string("\n".join(lines) + "\n")
	return path


## The program at tick 1, looking at the top left corner of the world.
func _main() -> Node2D:
	var main: Node2D = (load("res://main.tscn") as PackedScene).instantiate()
	main.words = ["--record", _record_file(), "--tick", "1"]
	add_child(main)
	auto_free(main)
	main.set_process(false)
	main.camera.center_on(Vector2(80, 80), main.hud.free_area().get_center())
	main._apply()
	return main


func test_a_mark_is_as_large_on_the_screen_at_every_zoom_step() -> void:
	var main: Node2D = _main()
	var layer: MarkLayer = main.view.mark_layer
	assert_array(layer.shown()).has_size(1)
	var sprite: Sprite2D = layer.shown()[0]
	for step: Variant in main.view.looks["zoom_steps"]:
		main.view.set_zoom(int(step))
		assert_float(sprite.scale.x * main.view.scale.x).is_equal_approx(2.0, 0.001)
	assert_int((sprite.get_parent() as Node2D).z_index).is_greater(ThingNode.COUNT_ABOVE + 1)


func test_a_mark_is_in_its_tile_from_far_and_above_the_head_from_the_middle_step_on() -> void:
	var main: Node2D = _main()
	var sprite: Sprite2D = main.view.mark_layer.shown()[0]
	main.view.set_zoom(1)
	assert_vector(sprite.position).is_equal(Vector2(100.5, 70.5) * 16.0)
	main.camera.center_on(Vector2(100.5, 70.5) * 16.0, main.hud.free_area().get_center())
	main._apply()
	for zoom: int in [2, 4]:
		main.view.set_zoom(zoom)
		var head: float = INF
		for entry: Dictionary in main.view.objects.bodies:
			if entry["tile"] == Vector2i(100, 70):
				head = BodyLooks.top_of(entry, float(main.view.looks["label_pixels"]) / zoom)
		var low: float = sprite.position.y + sprite.texture.get_height() * sprite.scale.y / 2.0
		assert_float(head).is_less(71.0 * 16.0)
		assert_float(low).is_equal_approx(head - 2.0 / zoom, 0.001)
		assert_float(sprite.position.x).is_equal(100.5 * 16.0)


func test_a_death_mark_lies_on_its_tile_from_the_middle_step_on() -> void:
	var layer: MarkLayer = auto_free(MarkLayer.new())
	layer.textures[ShownMarks.DEATH] = ImageTexture.create_from_image(
		Image.create_empty(16, 16, false, Image.FORMAT_RGBA8))
	var tile: Vector2i = Vector2i(3, 4)
	# A living figure stands there: its head is no matter.
	for zoom: int in [2, 4]:
		layer.show_marks([{"kind": ShownMarks.DEATH, "tile": tile}], 16, zoom, {tile: 56.0}, 24.0, 2.0)
		var sprite: Sprite2D = layer.shown()[0]
		assert_float(sprite.position.y + (sprite.offset.y + 8.0) * sprite.scale.y).is_equal(5.0 * 16.0)


func test_a_death_mark_is_sorted_with_the_figures_by_its_foot_line_from_the_middle_step_on() -> void:
	var main: Node2D = _main()
	var layer: MarkLayer = main.view.mark_layer
	var tile: Vector2i = Vector2i(100, 70)
	var marks: Array[Dictionary] = [{"kind": ShownMarks.DEATH, "tile": tile}]
	layer.show_marks(marks, 16, 2, {})
	var sprite: Sprite2D = layer.shown()[0]
	# Under the y sorting of the figures and after them: on its own tile's foot line it is in front of a figure
	# there, and a figure one tile south, 16 pixels lower, stands over it.
	var sorted: Node2D = main.view.objects.sorted
	assert_object(sprite.get_parent()).is_same(layer.lying)
	assert_object(layer.lying.get_parent()).is_same(sorted)
	assert_int(layer.lying.get_index()).is_equal(sorted.get_child_count() - 1)
	assert_float(sprite.position.y).is_equal(71.0 * 16.0)
	assert_int(sprite.z_index).is_equal(0)
	# In the far step it is above everything, in the middle of its tile.
	layer.show_marks(marks, 16, 1)
	var far: Sprite2D = layer.shown()[0]
	assert_int((far.get_parent() as Node2D).z_index).is_equal(MarkLayer.ABOVE)
	assert_vector(far.position).is_equal(Vector2(100.5, 70.5) * 16.0)
	assert_array(layer.shown()).has_size(1)


func test_a_mark_stands_longer_at_speed_also_while_paused() -> void:
	var main: Node2D = _main()
	var clock: PlayClock = main.source.clock
	assert_int(ShownMarks.least_ticks(0.6, clock.ticks_per_second, 1)).is_equal(3)
	assert_int(ShownMarks.least_ticks(0.6, clock.ticks_per_second, 16)).is_equal(48)
	var record: RunRecord = main.source.record
	var marks: ShownMarks = ShownMarks.new(record, 1, 1)
	assert_array(marks.at(2)).is_empty()
	assert_array(marks.at(2, 2)).has_size(1)
	# One tick at speed 1.
	main.view.looks["mark_least_seconds"] = 0.2
	main.view._shown_marks = marks
	clock.jump(2)
	assert_array(main.view.marks).is_empty()
	clock.set_speed(16)
	main.view._process(0.0)
	assert_array(main.view.mark_layer.shown()).has_size(1)
	assert_array(main.edges.shown()).has_size(1)


func test_a_click_on_an_edge_mark_brings_the_place_to_the_middle_and_changes_nothing_else() -> void:
	var main: Node2D = _main()
	main.hud.shared.open(Thing.new(Thing.WORLD, null))
	await get_tree().process_frame
	await get_tree().process_frame
	var free: Rect2 = main.hud.free_area()
	assert_array(main.edges.shown()).has_size(1)
	var button: Button = main.edges.shown()[0]
	assert_bool(free.encloses(button.get_rect())).is_true()
	assert_int(button.focus_mode).is_equal(Control.FOCUS_NONE)
	var zoom: int = main.camera.zoom
	var tick: int = main.source.clock.tick
	button.pressed.emit()
	var on_screen: Vector2 = main.view.position + Vector2(100.5, 70.5) * 16.0 * zoom
	assert_vector(on_screen).is_equal_approx(main.hud.free_area().get_center(), Vector2(1, 1))
	assert_int(main.camera.zoom).is_equal(zoom)
	assert_int(main.source.clock.tick).is_equal(tick)
	assert_bool(main.source.clock.playing).is_false()
	assert_str(main.hud.shared.shown().kind).is_equal(Thing.WORLD)
	# The place is in view now: nothing at the edge.
	assert_array(main.edges.shown()).is_empty()


func test_marks_go_with_the_tick_and_a_second_record_leaves_one_set() -> void:
	var main: Node2D = _main()
	main.source.clock.jump(0)
	assert_array(main.view.mark_layer.shown()).is_empty()
	assert_array(main.edges.shown()).is_empty()
	main.source.clock.jump(2)
	assert_array(main.edges.shown()).has_size(1)
	var first: EdgeMarks = main.edges
	main.open(_record_file())
	await get_tree().process_frame
	assert_bool(is_instance_valid(first)).is_false()
	assert_array(main.edges.shown()).is_empty()


func test_the_name_of_a_place_lies_under_the_figures() -> void:
	var main: Node2D = _main()
	var names: Array = main.view.objects.drawn().filter(func(node: ThingNode) -> bool: return node._name != null)
	assert_array(names).is_not_empty()
	assert_int((names[0] as ThingNode)._name.z_index).is_equal(0)
