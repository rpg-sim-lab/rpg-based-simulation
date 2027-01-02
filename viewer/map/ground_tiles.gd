class_name GroundTiles
extends RefCounted
## The ground of a square as `TileMapLayer`s over an atlas made while the program runs: one layer for the
## terrain and one more for every border piece that lies over another on some tile. Under measurement against
## `GroundPainter`.

const ACROSS: int = 64
const DOWN: int = 32

var painter: GroundPainter = null
var _set: TileSet = null
var _atlas: Image = null
var _texture: ImageTexture = null
var _slots: Dictionary = {}
var _changed: bool = false


func _init(of: GroundPainter) -> void:
	painter = of
	var size: int = painter._rules.tile_pixels
	_atlas = Image.create_empty(ACROSS * size, DOWN * size, false, Image.FORMAT_RGBA8)
	_texture = ImageTexture.create_from_image(_atlas)
	var source: TileSetAtlasSource = TileSetAtlasSource.new()
	source.texture = _texture
	source.texture_region_size = Vector2i(size, size)
	# All places at once: a tile made later would have every layer drawn again.
	for y: int in DOWN:
		for x: int in ACROSS:
			source.create_tile(Vector2i(x, y))
	_set = TileSet.new()
	_set.tile_size = Vector2i(size, size)
	_set.add_source(source, 0)


func build(square: Vector2i) -> Node2D:
	var node: Node2D = Node2D.new()
	node.position = Vector2(square * GroundPainter.SQUARE_TILES * painter._rules.tile_pixels)
	var layers: Array[TileMapLayer] = []
	for row: int in GroundPainter.SQUARE_TILES:
		for column: int in GroundPainter.SQUARE_TILES:
			var tile: Vector2i = square * GroundPainter.SQUARE_TILES + Vector2i(column, row)
			var name: String = painter.name_at(tile.x, tile.y)
			if name.is_empty():
				continue
			var at: Vector2i = Vector2i(column, row)
			var own: Image = painter._library.picture(GroundPainter.PREFIX + name, tile)
			if own == null:
				painter._library.report_missing("terrain %s" % name)
				own = painter._stand_in.picture("terrain")
			_set_cell(node, layers, 0, at, _slot(own, null))
			if painter._within_one_terrain(tile):
				continue
			var depth: int = 1
			for piece: Dictionary in painter._rules.pieces(painter.name_at, tile.x, tile.y, painter._masks):
				var over: Image = painter._library.picture(GroundPainter.PREFIX + str(piece["neighbour"]), tile)
				var mask: Image = painter._cut(piece)
				if over != null and mask != null:
					_set_cell(node, layers, depth, at, _slot(over, mask))
					depth += 1
	if _changed:
		_changed = false
		_texture.update(_atlas)
	return node


func _set_cell(node: Node2D, layers: Array[TileMapLayer], depth: int, at: Vector2i, slot: Vector2i) -> void:
	while layers.size() <= depth:
		var layer: TileMapLayer = TileMapLayer.new()
		layer.tile_set = _set
		layer.collision_enabled = false
		layer.navigation_enabled = false
		layer.occlusion_enabled = false
		node.add_child(layer)
		layers.append(layer)
	layers[depth].set_cell(at, 0, slot)


## Where in the atlas a terrain picture lies, or the part of it a cut mask lets through.
func _slot(picture: Image, mask: Image) -> Vector2i:
	var key: Vector2i = Vector2i(picture.get_instance_id(), 0 if mask == null else mask.get_instance_id())
	if not _slots.has(key):
		var count: int = _slots.size()
		assert(count < ACROSS * DOWN, "the atlas of the ground is full")
		var slot: Vector2i = Vector2i(count % ACROSS, count / ACROSS)
		var size: int = painter._rules.tile_pixels
		var whole: Rect2i = Rect2i(0, 0, size, size)
		if mask == null:
			_atlas.blit_rect(picture, whole, slot * size)
		else:
			_atlas.blit_rect_mask(picture, mask, whole, slot * size)
		_slots[key] = slot
		_changed = true
	return _slots[key]


func tile_count() -> int:
	return _slots.size()
