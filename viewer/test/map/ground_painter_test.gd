extends GdUnitTestSuite

const WATER: Color = Color(0, 0, 1)
const FOREST: Color = Color(0, 1, 0)


## A world of `width` tiles a row; `tiles` are name indexes, -1 for none.
func _painter(names: Array, tiles: Array, width: int) -> GroundPainter:
	var runs: Array = []
	for index: int in tiles:
		runs.append_array([index, 1])
	var world: StaticWorld = StaticWorld.new({"terrain": {"width": width,
		"height": tiles.size() / width, "names": names, "runs": runs}})
	var export: ExportForTests = ExportForTests.new(create_temp_dir("painter"))
	export.add("terrain.water", ExportForTests.plain(WATER))
	export.add("terrain.forest", ExportForTests.plain(FOREST))
	for kind: String in ["edge", "outer_corner", "inner_corner"]:
		export.add("border.%s" % kind, ExportForTests.plain(Color.WHITE), "v1")
	export.write()
	return GroundPainter.new(world, export.library(), ExportForTests.rules(), StandIn.new())


func test_the_higher_neighbour_lies_over_the_edge_and_the_centre_stays() -> void:
	var image: Image = _painter(["water", "forest"], [0, 1], 2).paint(Vector2i.ZERO)
	assert_that(image.get_pixel(15, 8)).is_equal(FOREST)
	assert_that(image.get_pixel(12, 8)).is_equal(FOREST)
	assert_that(image.get_pixel(11, 8)).is_equal(WATER)
	assert_that(image.get_pixel(8, 8)).is_equal(WATER)
	assert_that(image.get_pixel(16, 8)).is_equal(FOREST)


func test_a_diagonal_neighbour_lies_over_the_corner_only() -> void:
	var image: Image = _painter(["water", "forest"], [0, 0, 0, 1], 2).paint(Vector2i.ZERO)
	assert_that(image.get_pixel(15, 15)).is_equal(FOREST)
	assert_that(image.get_pixel(15, 8)).is_equal(WATER)
	assert_that(image.get_pixel(8, 15)).is_equal(WATER)


func test_past_the_world_and_without_terrain_nothing_is_painted() -> void:
	var image: Image = _painter(["water"], [0, -1], 2).paint(Vector2i.ZERO)
	assert_vector(image.get_size()).is_equal(Vector2i(512, 512))
	assert_int(image.get_pixel(8, 8).a8).is_equal(255)
	assert_int(image.get_pixel(24, 8).a8).is_equal(0)
	assert_int(image.get_pixel(40, 8).a8).is_equal(0)
	assert_int(image.get_pixel(8, 20).a8).is_equal(0)


func test_an_unknown_terrain_is_the_stand_in_and_gives_no_border() -> void:
	var image: Image = _painter(["water", "Obsidian Flats"], [0, 1], 2).paint(Vector2i.ZERO)
	assert_that(image.get_pixel(15, 8)).is_equal(WATER)
	assert_that(image.get_pixel(16, 0)).is_equal(StandIn.new().picture("terrain").get_pixel(0, 0))
	assert_int(image.get_pixel(16, 0).a8).is_equal(255)
