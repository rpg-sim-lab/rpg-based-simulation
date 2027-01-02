extends GdUnitTestSuite
## Dragging and zooming, steered by calls.

const SCREEN: Vector2 = Vector2(1280, 720)
const WORLD: Vector2 = Vector2(3216, 1616)


func _camera() -> MapCamera:
	var looks: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(MapView.LOOKS_PATH))
	return MapCamera.new(looks, WORLD, SCREEN)


func _tile(camera: MapCamera, at: Vector2) -> Vector2i:
	return Vector2i((camera.map_point(at) / 16.0).floor())


func test_zoom_keeps_the_tile_under_the_mouse_in_all_steps_and_stays_on_whole_pixels() -> void:
	for at: Vector2 in [Vector2(640, 360), Vector2(13, 701), Vector2(1201, 47)]:
		var camera: MapCamera = _camera()
		camera.drag(Vector2(-7, 5))
		for by: int in [-1, 1, 1, 1, 1, -1, -1, -1, -1]:
			var before: Vector2i = _tile(camera, at)
			camera.zoom_by(by, at)
			assert_vector(_tile(camera, at)).is_equal(before)
			assert_vector(camera.position).is_equal(camera.position.round())


func test_the_zoom_stays_in_the_list_of_steps() -> void:
	var camera: MapCamera = _camera()
	assert_int(camera.zoom).is_equal(2)
	camera.zoom_at_middle(99)
	assert_int(camera.zoom).is_equal(6)
	camera.zoom_at_middle(-99)
	assert_int(camera.zoom).is_equal(1)


func test_the_world_cannot_be_lost() -> void:
	var camera: MapCamera = _camera()
	for by: Vector2 in [Vector2(99999, 99999), Vector2(-99999, -99999), Vector2(99999, -99999)]:
		camera.drag(by)
		var seen: Rect2 = camera.area().intersection(Rect2(Vector2.ZERO, WORLD))
		assert_float(seen.size.x * camera.zoom).is_greater_equal(128.0)
		assert_float(seen.size.y * camera.zoom).is_greater_equal(128.0)


func test_only_more_than_four_pixels_is_a_drag() -> void:
	var camera: MapCamera = _camera()
	var start: Vector2 = camera.position
	camera.press(Vector2(100, 100))
	camera.move(Vector2(103, 102))
	camera.release()
	camera.move(Vector2(200, 200))
	assert_vector(camera.position).is_equal(start)
	camera.press(Vector2(100, 100))
	camera.move(Vector2(110, 100))
	camera.move(Vector2(111, 101))
	camera.release()
	assert_vector(camera.position).is_equal(start + Vector2(11, 1))


func test_another_screen_size_keeps_the_middle() -> void:
	var camera: MapCamera = _camera()
	var middle: Vector2 = camera.map_point(SCREEN / 2.0)
	camera.set_screen(Vector2(800, 600))
	assert_vector(camera.map_point(Vector2(400, 300))).is_equal_approx(middle, Vector2.ONE)
	assert_int(camera.zoom).is_equal(2)
