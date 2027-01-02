extends GdUnitTestSuite
## The ground painted beside the frames is the ground painted at once; squares far from the view are let go, up to
## the number in the settings; nothing of a closed world arrives.

const NAMES: Array = ["water", "forest"]
const WIDTH: int = 640
const HEIGHT: int = 128
const SQUARE: int = 512


## A world of 20 by 4 squares with water and forest in patches, and pictures for both and for the borders.
func _view() -> MapView:
	var folder: String = create_temp_dir("ground_keeping")
	var export: ExportForTests = ExportForTests.new(folder)
	export.add("terrain.water", ExportForTests.plain(Color(0, 0, 1)))
	export.add("terrain.forest", ExportForTests.plain(Color(0, 1, 0)))
	for kind: String in ["edge", "outer_corner", "inner_corner"]:
		export.add("border.%s" % kind, ExportForTests.plain(Color.WHITE), "v1")
	export.write()
	DirAccess.copy_absolute(ExportForTests.ground_file("ground_rules.json"), folder.path_join("ground_rules.json"))
	var runs: Array = []
	for y: int in HEIGHT:
		for x: int in WIDTH:
			runs.append_array([(x / 5 + y / 3) % NAMES.size(), 1])
	var record: RunRecord = RunRecord.new({"type": "header", "schema": 1, "run_id": "test", "seq": 0,
		"world": {"terrain": {"width": WIDTH, "height": HEIGHT, "names": NAMES, "runs": runs}}})
	record.add_row({"type": "key", "t": 0, "bodies": {}, "seq": 1})
	var source: Source = Source.new(record)
	var view: MapView = MapView.new()
	view.setup(source, SharedState.new(source.clock), folder)
	add_child(view)
	view.set_process(false)
	return view


static func _bytes(view: MapView, square: Vector2i) -> PackedByteArray:
	return view.picture_of(square).get_data()


## Runs the program's steps until every waiting square is there.
func _paint_beside(view: MapView, area: Rect2) -> void:
	view.look_at_area(area)
	for step: int in 2000:
		view.paint_along()
		if view.missing_in_view().is_empty():
			return
		await get_tree().process_frame


func test_a_square_painted_beside_the_frames_is_the_square_painted_at_once() -> void:
	var view: MapView = auto_free(_view())
	var area: Rect2 = Rect2(100, 100, 900, 500)
	await _paint_beside(view, area)
	assert_array(view.missing_in_view()).is_empty()
	for square: Vector2i in [Vector2i(0, 0), Vector2i(1, 0)]:
		assert_bool(_bytes(view, square) == view.painter.paint(square).get_data()).is_true()


func test_far_squares_are_let_go_up_to_the_number_and_come_back_the_same() -> void:
	var view: MapView = auto_free(_view())
	view.looks["ground_squares_kept"] = 24
	var start: Rect2 = Rect2(0, 0, 640, 360)
	view.show_area(start)
	var first: PackedByteArray = _bytes(view, Vector2i.ZERO)
	for step: int in 20:
		view.show_area(Rect2(step * SQUARE, 0, 640, 360))
		assert_int(view.painted_squares().size()).is_less_equal(24)
	assert_array(view.painted_squares()).not_contains([Vector2i.ZERO])
	view.show_area(start)
	assert_bool(_bytes(view, Vector2i.ZERO) == first).is_true()


func test_one_screen_back_paints_nothing_again() -> void:
	var view: MapView = auto_free(_view())
	# A screen of 1920 by 1080 at zoom 1.
	var here: Rect2 = Rect2(4000, 500, 1920, 1080)
	view.show_area(here)
	view.show_area(Rect2(here.position + Vector2(1920, 0), here.size))
	assert_int(view.show_area(here)).is_equal(0)


func test_the_squares_in_and_around_the_view_stay_above_the_number() -> void:
	var view: MapView = auto_free(_view())
	view.looks["ground_squares_kept"] = 2
	var area: Rect2 = Rect2(1000, 500, 1280, 720)
	view.show_area(area)
	for square: Vector2i in MapView.squares_for(area, Vector2i(WIDTH, HEIGHT), SQUARE):
		assert_array(view.painted_squares()).contains([square])


func test_what_was_being_painted_for_a_closed_world_is_thrown_away() -> void:
	var view: MapView = _view()
	view.look_at_area(Rect2(0, 0, 640, 360))
	view.paint_along()
	var painting: GroundPainting = view.painting
	assert_bool(painting.busy()).is_true()
	view.free()
	assert_bool(painting.busy()).is_false()
	assert_object(painting.take()).is_null()
	var next: MapView = auto_free(_view())
	assert_array(next.painted_squares()).is_empty()
