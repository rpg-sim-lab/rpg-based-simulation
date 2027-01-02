extends GdUnitTestSuite
## The shared test values (visual_assets/ground/ground_test_values.json), all of them.

var _values: Dictionary = {}
var _rules: GroundRules = null


func before() -> void:
	_values = JSON.parse_string(FileAccess.get_file_as_string(ExportForTests.ground_file("ground_test_values.json")))
	_rules = ExportForTests.rules()


func test_every_pick_and_every_fringe_tile_is_the_shared_value() -> void:
	var all: Array = _values["picks"] + _values["fringe_tiles"]
	assert_int(all.size()).is_greater(0)
	for row: Dictionary in all:
		assert_str(_rules.pick(row["key"], int(row["x"]), int(row["y"]), row["values"])) \
			.override_failure_message("pick %s" % row).is_equal(row["result"])


func test_every_map_has_the_shared_pieces() -> void:
	assert_int(_values["maps"].size()).is_greater(0)
	for map: Dictionary in _values["maps"]:
		var masks: Dictionary = {}
		for kind: String in _rules.mask_keys:
			if map["masks"].has(_rules.mask_keys[kind]):
				masks[kind] = map["masks"][_rules.mask_keys[kind]]
		var rows: Array = map["rows"]
		var name_at: Callable = func(x: int, y: int) -> String:
			if y < 0 or y >= rows.size() or x < 0 or x >= rows[y].size():
				return ""
			return _values["aliases"].get(rows[y][x], rows[y][x])
		for cell: Dictionary in map["cells"]:
			var expected: Array = cell["pieces"].map(func(piece: Dictionary) -> Dictionary:
				return {"neighbour": piece["neighbour"], "kind": piece["kind"], "turn": int(piece["turn"]),
					"variant": piece["variant"]})
			assert_array(_rules.pieces(name_at, int(cell["x"]), int(cell["y"]), masks)) \
				.override_failure_message("%s, cell %d %d" % [map["map"], cell["x"], cell["y"]]) \
				.is_equal(expected)


func test_a_mask_is_capped_to_the_edge_and_turned_clockwise() -> void:
	var full: Image = ExportForTests.plain(Color.WHITE)
	var east: Image = _rules.cut(full, GroundRules.EDGE, 90)
	assert_int(east.get_pixel(15, 8).a8).is_equal(255)
	assert_int(east.get_pixel(12, 0).a8).is_equal(255)
	assert_int(east.get_pixel(11, 8).a8).is_equal(0)
	var south_east: Image = _rules.cut(full, GroundRules.OUTER, 90)
	assert_int(south_east.get_pixel(15, 15).a8).is_equal(255)
	assert_int(south_east.get_pixel(15, 11).a8).is_equal(0)
	assert_int(_rules.cut(full, GroundRules.INNER, 0).get_pixel(8, 8).a8).is_equal(0)
