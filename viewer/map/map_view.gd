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

var _ground: Node2D = null
var _squares: Dictionary = {}
var _square_pixels: int = 0


func setup(of: Source, state: SharedState, art_folder: String = ART_FOLDER) -> void:
	source = of
	shared = state
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var looks: Dictionary = _json(LOOKS_PATH)
	var rules: GroundRules = GroundRules.read(art_folder.path_join("ground_rules.json"))
	var library: ArtLibrary = ArtLibrary.new(art_folder, rules)
	var stand_in: StandIn = StandIn.new()
	var world: StaticWorld = source.record.static_world
	painter = GroundPainter.new(world, library, rules, stand_in)
	_square_pixels = GroundPainter.SQUARE_TILES * rules.tile_pixels
	_ground = Node2D.new()
	add_child(_ground)
	objects = ObjectLayer.new()
	objects.looks = looks
	objects.entries = ObjectPlaces.new(library, stand_in, looks, _json(PREFIXES_PATH), rules.tile_pixels).of(world)
	add_child(objects)


func set_zoom(step: int) -> void:
	scale = Vector2(step, step)
	objects.zoom = step


## Paints what of `area` (map pixels) is not painted yet; returns how many squares that were.
func show_area(area: Rect2) -> int:
	var world: StaticWorld = source.record.static_world
	var painted: int = 0
	for square: Vector2i in squares_for(area, Vector2i(world.width, world.height), _square_pixels):
		if _squares.has(square):
			continue
		var sprite: Sprite2D = Sprite2D.new()
		sprite.centered = false
		sprite.position = Vector2(square * _square_pixels)
		sprite.texture = ImageTexture.create_from_image(painter.paint(square))
		_ground.add_child(sprite)
		_squares[square] = sprite
		painted += 1
	return painted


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
