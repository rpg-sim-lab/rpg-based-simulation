extends GdUnitTestSuite


func test_a_name_is_found_by_key_then_alias_and_else_not_at_all() -> void:
	var export: ExportForTests = ExportForTests.new(create_temp_dir("names"))
	export.named("terrain.grassland", ["terrain.plain"])
	export.named("terrain.dungeon_entrance")
	var library: ArtLibrary = export.write().library()
	assert_str(library.key_for("terrain.", "GRASSLAND")).is_equal("terrain.grassland")
	assert_str(library.key_for("terrain.", "Dungeon Entrance")).is_equal("terrain.dungeon_entrance")
	assert_str(library.key_for("terrain.", "dungeon-entrance")).is_equal("terrain.dungeon_entrance")
	assert_str(library.key_for("terrain.", "PLAIN")).is_equal("terrain.grassland")
	assert_str(library.key_for("terrain.", "grassy")).is_empty()


func test_a_picture_follows_the_pick_and_falls_back_to_the_default() -> void:
	var export: ExportForTests = ExportForTests.new(create_temp_dir("variants"))
	export.add("terrain.forest", ExportForTests.plain(Color.RED), "plain")
	export.add("terrain.forest", ExportForTests.plain(Color.GREEN), "bush")
	var library: ArtLibrary = export.write().library()
	var rules: GroundRules = ExportForTests.rules()
	for x: int in 20:
		var picked: String = rules.pick("terrain.forest", x, 0, ["plain", "bush"])
		assert_object(library.picture("terrain.forest", Vector2i(x, 0))) \
			.is_same(library.variant("terrain.forest", picked))
	assert_object(library.picture("terrain.lava")).is_null()


func test_a_missing_and_a_damaged_file_give_no_picture_and_are_named_once() -> void:
	var export: ExportForTests = ExportForTests.new(create_temp_dir("broken"))
	export.add_broken("icon.node.wood_node")
	export.add_broken("icon.node.iron_vein", "not a picture")
	var library: ArtLibrary = export.write().library()
	for round_of: int in 2:
		assert_object(library.picture("icon.node.wood_node")).is_null()
		assert_object(library.picture("icon.node.iron_vein")).is_null()
	assert_int(library.missing.size()).is_equal(2)


func test_a_manifest_of_an_unknown_version_is_refused_with_a_message() -> void:
	var export: ExportForTests = ExportForTests.new(create_temp_dir("version"))
	export.add("terrain.forest", ExportForTests.plain(Color.RED))
	var library: ArtLibrary = export.write(2).library()
	assert_str(library.problem).contains("version 2")
	assert_object(library.picture("terrain.forest")).is_null()


func test_every_stand_in_can_be_seen() -> void:
	var stand_in: StandIn = StandIn.new()
	for shape: String in ["terrain", "building", "resource", "plate"]:
		assert_bool(stand_in.picture(shape).is_invisible()).is_false()
	assert_vector(stand_in.picture("terrain").get_size()).is_equal(Vector2i(16, 16))
	assert_vector(stand_in.picture("building").get_size()).is_equal(Vector2i(24, 24))
