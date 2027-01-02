extends GdUnitTestSuite

const LOOKS: Dictionary = {"held_back": ["icon.marker.enemy_camp"]}


func _entries(world: Dictionary) -> Array:
	var export: ExportForTests = ExportForTests.new(create_temp_dir("places"))
	export.add("icon.plate.location", ExportForTests.plain(Color.GRAY))
	export.add("icon.marker.enemy_camp", ExportForTests.plain(Color.RED, 12, 12))
	export.add("icon.marker.nest", ExportForTests.plain(Color.GREEN, 12, 12))
	export.add("icon.building.inn", ExportForTests.plain(Color.BLUE, 24, 24))
	export.named("icon.marker.enemy_camp", ["icon.marker.camp"])
	var prefixes: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(MapView.PREFIXES_PATH))
	return ObjectPlaces.new(export.write().library(), StandIn.new(), LOOKS, prefixes) \
		.of(StaticWorld.new(world))


func test_a_building_stands_with_its_bottom_centre_on_that_of_its_tile() -> void:
	var entry: Dictionary = _entries({"buildings": [{"id": 1, "kind": "inn", "position": [2, 3]}]})[0]
	assert_vector(entry["sprites"][0]["at"]).is_equal(Vector2i(2 * 16 - 4, 4 * 16 - 24))
	assert_str(entry["label"]).is_empty()


func test_an_unknown_building_and_resource_are_a_stand_in_with_their_name() -> void:
	var entries: Array = _entries({"buildings": [{"id": 1, "kind": "moon_tower", "position": [2, 3]}],
		"nodes": [{"id": 2, "kind": "glass_reed", "position": [2, 1]}]})
	assert_array(entries.map(func(entry: Dictionary) -> String: return entry["label"])) \
		.is_equal(["glass_reed", "moon_tower"])
	for entry: Dictionary in entries:
		assert_int(entry["sprites"].size()).is_equal(1)


func test_a_place_is_a_plate_with_its_marker_unless_held_back_or_unknown() -> void:
	var entries: Array = _entries({"places": [
		{"id": "a", "kind": "nest", "position": [0, 0]},
		{"id": "b", "kind": "CAMP", "position": [1, 0]},
		{"id": "c", "kind": "sky_dock", "position": [2, 0]},
	]})
	assert_int(entries[0]["sprites"].size()).is_equal(2)
	assert_vector(entries[0]["sprites"][1]["at"]).is_equal(Vector2i(2, 2))
	assert_str(entries[0]["label"]).is_empty()
	for held: Dictionary in [entries[1], entries[2]]:
		assert_int(held["sprites"].size()).is_equal(1)
	assert_str(entries[1]["label"]).is_equal("CAMP")
	assert_str(entries[2]["label"]).is_equal("sky_dock")


func test_the_squares_in_view_and_one_around_them_are_asked_for() -> void:
	var world: Vector2i = Vector2i(201, 101)
	var squares: Array[Vector2i] = MapView.squares_for(Rect2(1100, 600, 300, 200), world, 512)
	assert_array(squares).has_size(3 * 3)
	assert_array(squares).contains([Vector2i(1, 0), Vector2i(3, 2)])
	# At the edge of the world nothing outside it is asked for; 201 tiles are 7 squares, 101 are 4.
	assert_array(MapView.squares_for(Rect2(-100, -100, 10, 10), world, 512)).is_equal([Vector2i.ZERO])
	assert_array(MapView.squares_for(Rect2(0, 0, 9000, 9000), world, 512)).has_size(7 * 4)
