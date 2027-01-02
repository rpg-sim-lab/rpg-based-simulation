extends GdUnitTestSuite
## What a body looks like in each zoom step, and for what nobody knows.

const SPECIES: Array[String] = [
	"human", "goblin", "wolf", "spider", "undead", "small_plant_eater", "orc", "elf", "spirit", "unknown",
]


func _looks(export: ExportForTests) -> BodyLooks:
	var looks: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(MapView.LOOKS_PATH))
	var prefixes: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(MapView.PREFIXES_PATH))
	return BodyLooks.new(export.write().library(), looks, prefixes)


func _export() -> ExportForTests:
	return ExportForTests.new(create_temp_dir("bodies"))


func _body(species: String, job: String = "", id: int = 1, foot: Vector2 = Vector2(40, 64)) -> Dictionary:
	var tile: Vector2i = Vector2i(((foot - Vector2(8, 16)) / 16.0).floor())
	return {"id": id, "tile": tile, "foot": foot, "mirrored": false, "count": 1, "species": species, "job": job}


func test_a_body_below_another_gets_no_job_mark_in_the_near_step() -> void:
	var export: ExportForTests = _export()
	export.add("icon.entity.smith", ExportForTests.plain(Color.RED, 12, 12))
	var looks: BodyLooks = _looks(export)
	for above: float in [16.0, 32.0, 48.0]:
		var entries: Array = looks.entries(
			[_body("human", "smith", 1, Vector2(40, 64)), _body("human", "smith", 2, Vector2(40, 64 - above))], 3)
		var lower: Dictionary = entries[1]
		assert_array(lower["sprites"]).has_size(2 if above > 32.0 else 1)
		assert_array(entries[0]["sprites"]).has_size(2)
	var beside: Array = looks.entries(
		[_body("human", "smith", 1, Vector2(40, 64)), _body("human", "smith", 2, Vector2(56, 48))], 3)
	assert_array(beside[1]["sprites"]).has_size(2)


func test_far_is_a_dot_middle_a_figure_and_near_has_the_job_mark_above_the_head() -> void:
	var export: ExportForTests = _export()
	export.add("icon.entity.smith", ExportForTests.plain(Color.RED, 12, 12))
	var looks: BodyLooks = _looks(export)
	var far: Dictionary = looks.entries([_body("human", "smith")], 1)[0]
	assert_vector(Vector2(far["sprites"][0]["image"].get_size())).is_equal(Vector2(9, 9))
	var middle: Dictionary = looks.entries([_body("human", "smith")], 2)[0]
	assert_array(middle["sprites"]).has_size(1)
	assert_vector(middle["sprites"][0]["at"]).is_equal(Vector2(32, 40))
	var near: Dictionary = looks.entries([_body("human", "smith")], 3)[0]
	assert_array(near["sprites"]).has_size(2)
	assert_vector(near["sprites"][1]["at"]).is_equal(Vector2(34, 28))
	assert_array(looks.entries([_body("human")], 4)[0]["sprites"]).has_size(1)


func test_a_species_and_a_job_that_nobody_knows_are_still_seen() -> void:
	var looks: BodyLooks = _looks(_export())
	var entry: Dictionary = looks.entries([_body("sky_whale", "cloud_herder")], 3)[0]
	assert_object(entry["sprites"][0]["image"]).is_same(looks.figure("unknown"))
	assert_str(entry["letters"]).is_equal("cl")


func test_a_species_with_a_figure_picture_uses_it_without_any_code() -> void:
	var export: ExportForTests = _export()
	export.add("figure.sky_whale", ExportForTests.plain(Color.BLUE, 16, 24))
	assert_that(_looks(export).figure("Sky Whale").get_pixel(0, 0)).is_equal(Color.BLUE)


func test_bodies_are_drawn_from_back_to_front_and_before_what_stands_on_their_line() -> void:
	var looks: BodyLooks = _looks(_export())
	var bodies: Array = looks.entries([_body("orc", "", 9, Vector2(8, 48)), _body("elf", "", 5, Vector2(8, 32)),
		_body("elf", "", 2, Vector2(40, 48))], 2)
	var standing: Array = [_stands(4, Vector2i(8, 48)), _stands(1, Vector2i(8, 64))]
	var layer: ObjectLayer = auto_free(ObjectLayer.new())
	layer.looks = JSON.parse_string(FileAccess.get_file_as_string(MapView.LOOKS_PATH))
	layer.entries = standing
	layer.bodies = bodies
	assert_array(layer.drawn().map(func(node: ThingNode) -> int: return node.thing_id)).is_equal([5, 4, 2, 9, 1])


static func _stands(id: int, foot: Vector2i) -> Dictionary:
	return {"id": id, "foot": foot, "sprites": [], "label": "", "under": false}


func test_every_stand_in_figure_is_16_by_24_and_no_two_have_one_outline() -> void:
	var shapes: StandIn = StandIn.new(BodyLooks.SHAPES_PATH)
	var outlines: Dictionary = {}
	for species: String in SPECIES:
		var image: Image = shapes.picture(species)
		assert_vector(Vector2(image.get_size())).is_equal(Vector2(16, 24))
		var outline: String = ""
		for y: int in 24:
			for x: int in 16:
				outline += "#" if image.get_pixel(x, y).a > 0.0 else "."
		outlines[outline] = species
	assert_int(outlines.size()).is_equal(SPECIES.size())
