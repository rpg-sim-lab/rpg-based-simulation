class_name MapView
extends Node2D
## The map of one source: the ground, painted in squares as it comes into view, and what stands on it.
## It is given its source and the shared state and knows no other panel. Its own pixels are the map's:
## tile (x, y) starts at (x, y) times the tile size.

const ART_FOLDER: String = "res://art/export"
const LOOKS_PATH: String = "res://data/map_looks.json"
const PREFIXES_PATH: String = "res://data/key_prefixes.json"

var source: Source = null
var shared: SharedState = null
var objects: ObjectLayer = null
var painter: GroundPainter = null
## The pictures of this view.
var library: ArtLibrary = null
var tile_pixels: int = 16
## data/map_looks.json, read once in `setup`.
var looks: Dictionary = {}
## Why there are no pictures; empty when there are.
var art_problem: String = ""
## Squares still to paint, the ones in view first; one a frame.
var _waiting: Array[Vector2i] = []
var _area: Rect2 = Rect2()

var _places: BodyPlaces = null
var _body_looks: BodyLooks = null
## Everything that stands, as `ObjectPlaces` worked it out, and where in the list what lies near a square is.
var _standing: Array = []
var _standing_cells: CellTable = null
## The squares near the view; empty before the view was told what is on the screen: then nothing is left out.
var _near: Rect2i = Rect2i()
## The picture and record revision the bodies were taken from; between two ticks only their places move.
var _taken: WorldPicture = null
var _taken_revision: int = -1
## The part of the tick the bodies were last placed with.
var _drawn_part: float = 1.0
var _ground: Node2D = null
var _squares: Dictionary = {}
var _square_pixels: int = 0


func setup(of: Source, state: SharedState, art_folder: String = ART_FOLDER) -> void:
	source = of
	shared = state
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	looks = _json(LOOKS_PATH)
	var rules: GroundRules = GroundRules.read(art_folder.path_join("ground_rules.json"))
	library = ArtLibrary.new(art_folder, rules)
	var stand_in: StandIn = StandIn.new()
	var world: StaticWorld = source.record.static_world
	tile_pixels = rules.tile_pixels
	art_problem = library.problem
	painter = GroundPainter.new(world, library, rules, stand_in)
	_square_pixels = GroundPainter.SQUARE_TILES * rules.tile_pixels
	_ground = Node2D.new()
	add_child(_ground)
	objects = ObjectLayer.new()
	objects.looks = looks
	var prefixes: Dictionary = _json(PREFIXES_PATH)
	_standing = ObjectPlaces.new(library, stand_in, looks, prefixes, rules.tile_pixels).of(world)
	_standing_cells = CellTable.new(rules.tile_pixels)
	for index: int in _standing.size():
		_standing_cells.add(Vector2(_standing[index]["foot"]), index)
	objects.entries = _standing
	objects.gap_at = Vector2(world.width, world.height) * rules.tile_pixels / 2.0
	add_child(objects)
	_places = BodyPlaces.new(source.record, rules.tile_pixels)
	_body_looks = BodyLooks.new(library, looks, prefixes, rules.tile_pixels)
	source.picture_changed.connect(refresh)
	refresh()


func set_zoom(step: int) -> void:
	scale = Vector2(step, step)
	objects.zoom = step
	# What a body looks like depends on the zoom.
	_taken = null
	refresh()


## Places the bodies of the shown tick; `part` below 0 takes it from the clock. While the picture stays, they
## only move.
func refresh(part: float = -1.0) -> void:
	_drawn_part = _clock_part() if part < 0.0 else part
	var picture: WorldPicture = source.picture()
	if picture != _taken or source.record.revision != _taken_revision:
		_taken = picture
		_taken_revision = source.record.revision
		# Asked of every body: read from the picture itself. `Source.value` answers for one that is not in it.
		var earlier: WorldPicture = source.picture_before()
		var before: Callable = func(id: int, name: String) -> FactValue:
			if earlier.has_body(id):
				return FactValue.known(earlier.fields(id).get(name))
			return source.value(Thing.new(Thing.CREATURE, id), name, picture.tick - 1)
		_places.take(picture, before)
		objects.inside = _places.inside
		objects.gap_line = _gap_line(picture)
		_place()
	else:
		objects.move(_way())


## Puts into the layer what is near the view; with no view told yet, everything.
func _place() -> void:
	var near: Rect2i = _near if _near.has_area() else Rect2i(-1, -1,
		source.record.static_world.width / CellTable.TILES + 3, source.record.static_world.height / CellTable.TILES + 3)
	objects.bodies = _body_looks.entries(_places.within(near, 1.0), objects.zoom, _places.taken)
	objects.move(_way())


## How much of the way from the tick before is shown.
func _way() -> float:
	return clampf(_drawn_part, 0.0, 1.0) if looks["smoothing"] else 1.0


## The squares near the view changed: other things stand in the layer.
func _come_near(near: Rect2i) -> void:
	if near == _near:
		return
	_near = near
	objects.entries = _standing_cells.within(near).map(func(index: int) -> Dictionary: return _standing[index])
	_place()


func _process(_delta: float) -> void:
	if source != null and _clock_part() != _drawn_part:
		refresh()
	paint_next()


## Paused, every body is on its recorded tile.
func _clock_part() -> float:
	return source.clock.part() if source.clock.playing else 1.0


func _gap_line(picture: WorldPicture) -> String:
	if not picture.is_gap:
		return ""
	for gap: Vector2i in source.record.gaps():
		if picture.tick >= gap.x and picture.tick <= gap.y:
			return RunRecord.gap_line(gap)
	return ""


## Paints at once all of `area` (map pixels) and around it that is not painted yet; returns how many squares
## that were.
func show_area(area: Rect2) -> int:
	look_at_area(area)
	var painted: int = 0
	while paint_next():
		painted += 1
	return painted


## Notes what is on the screen now; the missing squares are painted one a frame.
func look_at_area(area: Rect2) -> void:
	if area == _area:
		return
	_area = area
	_come_near(_standing_cells.cells_of(area, float(looks["view_margin_pixels"])))
	var world: StaticWorld = source.record.static_world
	var around: Array[Vector2i] = []
	_waiting = []
	for square: Vector2i in squares_for(area, Vector2i(world.width, world.height), _square_pixels):
		if _squares.has(square):
			continue
		if _in_view(square):
			_waiting.append(square)
		else:
			around.append(square)
	_waiting.append_array(around)


## For the start: what is on the screen, at once.
func paint_view(area: Rect2) -> void:
	look_at_area(area)
	while not _waiting.is_empty() and _in_view(_waiting[0]):
		paint_next()


## Paints one waiting square; false when none waits.
func paint_next() -> bool:
	if _waiting.is_empty():
		return false
	var square: Vector2i = _waiting.pop_front()
	var sprite: Sprite2D = Sprite2D.new()
	sprite.centered = false
	sprite.position = Vector2(square * _square_pixels)
	sprite.texture = ImageTexture.create_from_image(painter.paint(square))
	_ground.add_child(sprite)
	_squares[square] = sprite
	return true


func painted_squares() -> Array:
	return _squares.keys()


func _in_view(square: Vector2i) -> bool:
	return _area.intersects(Rect2(Vector2(square * _square_pixels), Vector2(_square_pixels, _square_pixels)))


## The squares in view and one around them, inside a world of `world_tiles`.
static func squares_for(area: Rect2, world_tiles: Vector2i, square_pixels: int) -> Array[Vector2i]:
	var out: Array[Vector2i] = []
	var last_of_world: Vector2i = Vector2i((Vector2(world_tiles) / GroundPainter.SQUARE_TILES).ceil()) - Vector2i.ONE
	var first: Vector2i = Vector2i((area.position / square_pixels).floor()) - Vector2i.ONE
	var last: Vector2i = Vector2i((area.end / square_pixels).ceil())
	for y: int in range(maxi(first.y, 0), mini(last.y, last_of_world.y) + 1):
		for x: int in range(maxi(first.x, 0), mini(last.x, last_of_world.x) + 1):
			out.append(Vector2i(x, y))
	return out


static func _json(path: String) -> Dictionary:
	return JSON.parse_string(FileAccess.get_file_as_string(path))
