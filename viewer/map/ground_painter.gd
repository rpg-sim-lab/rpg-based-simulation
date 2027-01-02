class_name GroundPainter
extends RefCounted
## One picture for a square of tiles: each tile's own terrain, then the border pieces over it.
## A tile with no terrain, or outside the world, stays empty.

const SQUARE_TILES: int = 32
const PREFIX: String = "terrain."

var _world: StaticWorld = null
var _library: ArtLibrary = null
var _rules: GroundRules = null
var _stand_in: StandIn = null
## Recorded name -> resolved name (the registry's, else the normalised recorded one).
var _resolved: Dictionary = {}
## Kind of piece -> declared variants, only for kinds that have a picture.
var _masks: Dictionary = {}
## "kind|variant|turn" -> cut mask, or null.
var _cuts: Dictionary = {}


func _init(world: StaticWorld, library: ArtLibrary, rules: GroundRules, stand_in: StandIn) -> void:
	_world = world
	_library = library
	_rules = rules
	_stand_in = stand_in
	for kind: String in rules.mask_keys:
		var key: String = rules.mask_keys[kind]
		if library.has_entry(key) and not library.values(key).is_empty():
			_masks[kind] = library.values(key)


## The square (0, 0) holds the tiles 0 to 31 in both directions.
func paint(square: Vector2i) -> Image:
	var size: int = _rules.tile_pixels
	var out: Image = Image.create_empty(SQUARE_TILES * size, SQUARE_TILES * size, false, Image.FORMAT_RGBA8)
	for row: int in SQUARE_TILES:
		for column: int in SQUARE_TILES:
			var tile: Vector2i = square * SQUARE_TILES + Vector2i(column, row)
			var name: String = name_at(tile.x, tile.y)
			if name.is_empty():
				continue
			_paint_tile(out, Vector2i(column, row) * size, tile, name)
	return out


## The resolved terrain name of a tile; empty where there is none.
func name_at(x: int, y: int) -> String:
	var recorded: String = _world.terrain_at(x, y)
	if recorded.is_empty():
		return ""
	if not _resolved.has(recorded):
		var key: String = _library.key_for(PREFIX, recorded)
		_resolved[recorded] = ArtLibrary.normalized(recorded) if key.is_empty() else key.trim_prefix(PREFIX)
	return _resolved[recorded]


func _paint_tile(out: Image, at: Vector2i, tile: Vector2i, name: String) -> void:
	var whole: Rect2i = Rect2i(0, 0, _rules.tile_pixels, _rules.tile_pixels)
	var own: Image = _library.picture(PREFIX + name, tile)
	if own == null:
		_library.report_missing("terrain %s" % name)
		own = _stand_in.picture("terrain")
	out.blit_rect(own, whole, at)
	# Most tiles lie within one terrain and can have no piece.
	if _within_one_terrain(tile):
		return
	for piece: Dictionary in _rules.pieces(name_at, tile.x, tile.y, _masks):
		# The neighbour's tile in the variant picked for this cell.
		var over: Image = _library.picture(PREFIX + str(piece["neighbour"]), tile)
		var mask: Image = _cut(piece)
		if over != null and mask != null:
			out.blit_rect_mask(over, mask, whole, at)


## True when all eight neighbours are in the world and of the tile's own terrain.
func _within_one_terrain(tile: Vector2i) -> bool:
	var width: int = _world.width
	if tile.x < 1 or tile.y < 1 or tile.x >= width - 1 or tile.y >= _world.height - 1:
		return false
	var middle: int = tile.y * width + tile.x
	var own: int = _world.terrain[middle]
	for row: int in [middle - width, middle, middle + width]:
		if _world.terrain[row - 1] != own or _world.terrain[row] != own or _world.terrain[row + 1] != own:
			return false
	return true


func _cut(piece: Dictionary) -> Image:
	var slot: String = "%s|%s|%d" % [piece["kind"], piece["variant"], piece["turn"]]
	if not _cuts.has(slot):
		var mask: Image = _library.variant(_rules.mask_keys[piece["kind"]], piece["variant"])
		_cuts[slot] = null if mask == null else _rules.cut(mask, piece["kind"], piece["turn"])
	return _cuts[slot]
