extends SceneTree
## Measures one way of showing the ground, alone on the screen.
## Words: `own` or `tiles`, then `big` (a made-up world of 640x400 tiles in patches) or a record, and if wanted the
## start of the paths of two pictures to save. Squares are made one a frame as they come near and the furthest are
## let go above KEPT.

const ART: String = "res://art/export"
const KEPT: int = 48
## Screen pixels the drag moves in one frame.
const DRAG: float = 40.0
const DRAG_FRAMES: int = 400
const NAMES: Array = ["water", "shallow_water", "grassland", "forest", "mountain", "swamp", "desert", "road", "ruins"]

var _ground: Node2D = null
var _squares: Dictionary = {}
var _make: Callable
var _world: StaticWorld = null
var _square_pixels: int = 0
var _made: int = 0
var _making: int = 0
var _longest_making: int = 0


func _initialize() -> void:
	var words: PackedStringArray = OS.get_cmdline_user_args()
	if words.size() < 2:
		print("words: own|tiles big|<record> [<png start>]")
		quit(1)
		return
	DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED)
	await process_frame
	_world = _big() if words[1] == "big" else RecordReader.read_file(words[1]).record.static_world
	var rules: GroundRules = GroundRules.read(ART.path_join("ground_rules.json"))
	var library: ArtLibrary = ArtLibrary.new(ART, rules)
	_square_pixels = GroundPainter.SQUARE_TILES * rules.tile_pixels
	_ground = Node2D.new()
	_ground.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	root.add_child(_ground)
	var size: Vector2 = Vector2(_world.width, _world.height) * rules.tile_pixels
	var screen: Vector2 = root.get_visible_rect().size
	await RenderingServer.frame_post_draw

	var start: int = Time.get_ticks_usec()
	var painter: GroundPainter = GroundPainter.new(_world, library, rules, StandIn.new())
	var tiles: GroundTiles = null
	if words[0] == "tiles":
		tiles = GroundTiles.new(painter)
		_make = tiles.build
	else:
		_make = func(square: Vector2i) -> Node2D:
			var sprite: Sprite2D = Sprite2D.new()
			sprite.centered = false
			sprite.position = Vector2(square * _square_pixels)
			sprite.texture = ImageTexture.create_from_image(painter.paint(square))
			return sprite
	_show(1, size / 2.0, screen, 1000)
	await RenderingServer.frame_post_draw
	print("%s: first whole picture %.0f ms" % [words[0], (Time.get_ticks_usec() - start) / 1000.0])
	if words.size() > 2:
		for zoom: int in [1, 3]:
			_show(zoom, size / 2.0, screen, 1000)
			await process_frame
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("%s_%s_%d.png" % [words[2], words[0], zoom])
	for zoom: int in [1, 2]:
		await _still(zoom, size / 2.0, screen)
		await _drag(zoom, size, screen)
	print("after crossing: %.0f MB, video %.0f MB, %d nodes, %d squares made, %.1f ms a square, longest %.1f ms%s" % [
		Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0,
		Performance.get_monitor(Performance.RENDER_VIDEO_MEM_USED) / 1048576.0,
		int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)), _made, _making / 1000.0 / maxi(1, _made),
		_longest_making / 1000.0, "" if tiles == null else ", %d tiles in the atlas" % tiles.tile_count()])
	quit(0)


## Puts the middle of the view on `middle` and makes up to `most` of the missing squares in view.
func _show(zoom: int, middle: Vector2, screen: Vector2, most: int) -> void:
	_ground.scale = Vector2(zoom, zoom)
	_ground.position = (screen / 2.0 - middle * zoom).round()
	var area: Rect2 = Rect2(-_ground.position / zoom, screen / zoom)
	var left: int = most
	for square: Vector2i in MapView.squares_for(area, Vector2i(_world.width, _world.height), _square_pixels):
		if left == 0:
			break
		if _squares.has(square) or not area.intersects(
				Rect2(Vector2(square * _square_pixels), Vector2(_square_pixels, _square_pixels))):
			continue
		var start: int = Time.get_ticks_usec()
		var node: Node2D = _make.call(square)
		_ground.add_child(node)
		var spent: int = Time.get_ticks_usec() - start
		_made += 1
		_making += spent
		_longest_making = maxi(_longest_making, spent)
		_squares[square] = node
		left -= 1
	while _squares.size() > KEPT:
		var furthest: Vector2i = _squares.keys()[0]
		var distance: float = -1.0
		for square: Vector2i in _squares:
			var away: float = ((Vector2(square) + Vector2(0.5, 0.5)) * _square_pixels).distance_squared_to(middle)
			if away > distance:
				distance = away
				furthest = square
		(_squares[furthest] as Node2D).queue_free()
		_squares.erase(furthest)


func _still(zoom: int, middle: Vector2, screen: Vector2) -> void:
	_show(zoom, middle, screen, 1000)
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
	_show(zoom, middle, screen, 1000)
	await process_frame
	var times: Array[int] = []
	var last: int = Time.get_ticks_usec()
	for frame: int in DRAG_FRAMES:
		middle += way
		if middle.x > size.x - screen.x / zoom / 2.0 or middle.x < screen.x / zoom / 2.0:
			way.x = -way.x
		if middle.y > size.y - screen.y / zoom / 2.0 or middle.y < screen.y / zoom / 2.0:
			way.y = -way.y
		_show(zoom, middle, screen, 1)
		await process_frame
		var now: int = Time.get_ticks_usec()
		times.append(now - last)
		last = now
	times.sort()
	var over: int = times.filter(func(time: int) -> bool: return time > 16000).size()
	print("zoom %d dragging: middle frame %.1f ms, 99 of 100 under %.1f ms, longest %.0f ms, %d over 16 ms" % [
		zoom, times[times.size() / 2] / 1000.0, times[times.size() * 99 / 100] / 1000.0, times[-1] / 1000.0, over])


static func _big() -> StaticWorld:
	var noise: FastNoiseLite = FastNoiseLite.new()
	noise.seed = 3
	noise.frequency = 0.03
	var runs: Array = []
	for y: int in 400:
		for x: int in 640:
			var at: int = clampi(int((noise.get_noise_2d(x, y) + 0.6) / 1.2 * NAMES.size()), 0, NAMES.size() - 1)
			runs.append_array([at, 1])
	return StaticWorld.new({"terrain": {"width": 640, "height": 400, "names": NAMES, "runs": runs}})
