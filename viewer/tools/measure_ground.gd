extends SceneTree
## Measures the ground of the map, alone on the screen, painted beside the frames as in the program.
## Words: `big` (a made-up world of 640x400 tiles with nine terrains in patches) or a record.

const NAMES: Array = ["water", "shallow_water", "grassland", "forest", "mountain", "swamp", "desert", "road", "ruins"]
## Screen pixels the drag moves in one frame.
const DRAG: float = 40.0
const DRAG_FRAMES: int = 400
const SAMPLES: int = 12

var _view: MapView = null


func _initialize() -> void:
	var words: PackedStringArray = OS.get_cmdline_user_args()
	if words.size() != 1:
		print("words: big|<record>")
		quit(1)
		return
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	await process_frame
	var record: RunRecord = _big() if words[0] == "big" else RecordReader.read_file(words[0]).record
	var source: Source = Source.new(record)
	var world: StaticWorld = record.static_world
	var screen: Vector2 = root.get_visible_rect().size
	await RenderingServer.frame_post_draw

	var start: int = Time.get_ticks_usec()
	_view = MapView.new()
	_view.setup(source, SharedState.new(source.clock))
	root.add_child(_view)
	var size: Vector2 = Vector2(world.width, world.height) * _view.tile_pixels
	_look(1, size / 2.0, screen)
	_view.paint_view(Rect2(size / 2.0 - screen / 2.0, screen))
	await RenderingServer.frame_post_draw
	print("first whole picture %.0f ms" % [(Time.get_ticks_usec() - start) / 1000.0])
	_time_parts(world)
	for zoom: int in [1, 2]:
		await _still(zoom, size / 2.0, screen)
		await _drag(zoom, size, screen)
	# The same way again: at zoom 2 its squares are still kept, so a slow frame here is not from painting.
	await _drag(2, size, screen)
	print("after crossing: %.0f MB, video %.0f MB, %d nodes, %d squares kept" % [
		Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0,
		Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0,
		int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)), _view.painted_squares().size()])
	_view.free()
	quit(0)


## Where the time of one square goes: means over squares across the world.
func _time_parts(world: StaticWorld) -> void:
	var painter: GroundPainter = _view.painter
	var whole: Vector2i = Vector2i(world.width, world.height) / GroundPainter.SQUARE_TILES
	var spent: Array[int] = [0, 0, 0, 0]
	var borders: int = 0
	for sample: int in SAMPLES:
		var square: Vector2i = Vector2i(sample * 7 % maxi(1, whole.x), sample * 5 % maxi(1, whole.y))
		var tiles: Array[Vector2i] = []
		for index: int in GroundPainter.SQUARE_TILES * GroundPainter.SQUARE_TILES:
			tiles.append(square * GroundPainter.SQUARE_TILES
				+ Vector2i(index % GroundPainter.SQUARE_TILES, index / GroundPainter.SQUARE_TILES))
		var start: int = Time.get_ticks_usec()
		for tile: Vector2i in tiles:
			painter.name_at(tile.x, tile.y)
		spent[0] += Time.get_ticks_usec() - start
		start = Time.get_ticks_usec()
		for tile: Vector2i in tiles:
			painter._library.picture(GroundPainter.PREFIX + painter.name_at(tile.x, tile.y), tile)
		spent[1] += Time.get_ticks_usec() - start
		start = Time.get_ticks_usec()
		for tile: Vector2i in tiles:
			if not painter._within_one_terrain(tile):
				borders += 1
				painter._rules.pieces(painter.name_at, tile.x, tile.y, painter._masks)
		spent[2] += Time.get_ticks_usec() - start
		start = Time.get_ticks_usec()
		var image: Image = painter.paint(square)
		spent[3] += Time.get_ticks_usec() - start
		ImageTexture.create_from_image(image)
	print("a square: %.1f ms whole; names %.1f, picking the pictures %.1f, border pieces %.1f ms (%d tiles of %d)" % [
		spent[3] / 1000.0 / SAMPLES, spent[0] / 1000.0 / SAMPLES, spent[1] / 1000.0 / SAMPLES,
		spent[2] / 1000.0 / SAMPLES, borders / SAMPLES, GroundPainter.SQUARE_TILES * GroundPainter.SQUARE_TILES])


## Puts the middle of the view on `middle`.
func _look(zoom: int, middle: Vector2, screen: Vector2) -> void:
	if _view.objects.zoom != zoom:
		_view.set_zoom(zoom)
	_view.position = (screen / 2.0 - middle * zoom).round()
	_view.look_at_area(Rect2(-_view.position / zoom, screen / zoom))


func _still(zoom: int, middle: Vector2, screen: Vector2) -> void:
	_look(zoom, middle, screen)
	_view.show_area(Rect2(-_view.position / zoom, screen / zoom))
	await process_frame
	var start: int = Time.get_ticks_usec()
	var frames: int = 0
	while Time.get_ticks_usec() - start < 2000000:
		await process_frame
		frames += 1
	print("zoom %d still: %.0f pictures a second" % [zoom, frames / ((Time.get_ticks_usec() - start) / 1000000.0)])


## Across the world and back on a slant, so that new squares come in all the time.
func _drag(zoom: int, size: Vector2, screen: Vector2) -> void:
	var middle: Vector2 = screen / zoom / 2.0
	var way: Vector2 = Vector2(1.0, 0.35) * DRAG / zoom
	_look(zoom, middle, screen)
	_view.show_area(Rect2(-_view.position / zoom, screen / zoom))
	await process_frame
	var times: Array[int] = []
	var empty: int = 0
	var last: int = Time.get_ticks_usec()
	for frame: int in DRAG_FRAMES:
		middle += way
		if middle.x > size.x - screen.x / zoom / 2.0 or middle.x < screen.x / zoom / 2.0:
			way.x = -way.x
		if middle.y > size.y - screen.y / zoom / 2.0 or middle.y < screen.y / zoom / 2.0:
			way.y = -way.y
		_look(zoom, middle, screen)
		await process_frame
		var now: int = Time.get_ticks_usec()
		times.append(now - last)
		last = now
		if not _view.missing_in_view().is_empty():
			empty += 1
	times.sort()
	var over: int = times.filter(func(time: int) -> bool: return time > 16000).size()
	print("zoom %d dragging: middle frame %.1f ms, 99 of 100 under %.1f ms, longest %.0f ms, %d over 16 ms, %d with ground missing" % [
		zoom, times[times.size() / 2] / 1000.0, times[times.size() * 99 / 100] / 1000.0, times[-1] / 1000.0, over, empty])


static func _big() -> RunRecord:
	var noise: FastNoiseLite = FastNoiseLite.new()
	noise.seed = 3
	noise.frequency = 0.03
	var runs: Array = []
	for y: int in 400:
		for x: int in 640:
			var at: int = clampi(int((noise.get_noise_2d(x, y) + 0.6) / 1.2 * NAMES.size()), 0, NAMES.size() - 1)
			runs.append_array([at, 1])
	var record: RunRecord = RunRecord.new({"type": "header", "schema": 1, "run_id": "made-up", "seq": 0,
		"world": {"terrain": {"width": 640, "height": 400, "names": NAMES, "runs": runs}}})
	record.add_row({"type": "key", "t": 0, "bodies": {}, "seq": 1})
	return record
