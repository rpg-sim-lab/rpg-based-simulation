class_name CellTable
extends RefCounted
## Things by the square of the map their foot is in, to find those near the view without looking at all. The
## numbers put in come out in order.

## A square is so many tiles across.
const TILES: int = 8

var _pixels: float = 128.0
## Vector2i square -> the numbers in it.
var _cells: Dictionary = {}


func _init(tile_pixels: int = 16) -> void:
	_pixels = float(TILES * tile_pixels)


func clear() -> void:
	_cells.clear()


func add(foot: Vector2, number: int) -> void:
	var cell: Vector2i = Vector2i((foot / _pixels).floor())
	if not _cells.has(cell):
		_cells[cell] = []
	(_cells[cell] as Array).append(number)


## The squares that hold every foot within `margin` of `area` (map pixels); `end` is outside.
func cells_of(area: Rect2, margin: float) -> Rect2i:
	var grown: Rect2 = area.grow(margin)
	var first: Vector2i = Vector2i((grown.position / _pixels).floor())
	return Rect2i(first, Vector2i((grown.end / _pixels).floor()) + Vector2i.ONE - first)


func within(cells: Rect2i) -> Array:
	var out: Array = []
	for y: int in range(cells.position.y, cells.end.y):
		for x: int in range(cells.position.x, cells.end.x):
			out.append_array(_cells.get(Vector2i(x, y), []))
	out.sort()
	return out
