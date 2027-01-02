class_name MarkLayer
extends Node2D
## The fight and death marks, as large on the screen at every zoom step. In the far step a mark is in the middle of
## its tile, above everything else on the map. From the middle step on a fight mark is above the head of the figure
## there, and a death mark lies on its tile: above a living figure it would read as that one's death. A lying mark
## is sorted with the figures by its foot line (`lie_among`), so that a living figure further south stands over it.

## Above the names and numbers of `ThingNode`.
const ABOVE: int = 4

## kind of `ShownMarks` -> its picture.
var textures: Dictionary = {}
## Screen pixels for a pixel of the picture.
var screen_scale: float = 2.0
## The death marks lying on their tiles, y-sorted; a lying sprite's position is its foot line.
var lying: Node2D = Node2D.new()

var _above: Node2D = Node2D.new()


func _init() -> void:
	_above.z_index = ABOVE
	add_child(_above)
	lying.y_sort_enabled = true
	add_child(lying)


## Puts the lying marks into `sorted`, the y-sorted node of the figures: after them, so that on one foot line a
## mark is in front.
func lie_among(sorted: Node2D) -> void:
	lying.reparent(sorted, false)


## `marks` as `ShownMarks.at` gives them. `heads` is empty in the far step; else tile -> the top of what stands
## there, and `bare` is how far above its tile's foot a fight mark's lower end is where nothing stands. `gap` is
## the screen pixels between that and the mark.
func show_marks(marks: Array[Dictionary], tile_pixels: int, zoom: int, heads: Variant = null,
		bare: float = 0.0, gap: float = 0.0) -> void:
	var used_above: int = 0
	var used_lying: int = 0
	for mark: Dictionary in marks:
		var lies: bool = heads != null and mark["kind"] == ShownMarks.DEATH
		var pool: Node2D = lying if lies else _above
		var index: int = used_lying if lies else used_above
		if index == pool.get_child_count():
			pool.add_child(Sprite2D.new())
		var sprite: Sprite2D = pool.get_child(index)
		sprite.texture = textures[mark["kind"]]
		var tile: Vector2i = mark["tile"]
		sprite.set_meta("tile", tile)
		sprite.scale = Vector2.ONE * screen_scale / zoom
		sprite.position = (Vector2(tile) + Vector2(0.5, 0.5)) * tile_pixels
		sprite.offset = Vector2.ZERO
		if lies:
			used_lying += 1
			sprite.position.y = (tile.y + 1) * tile_pixels
			sprite.offset.y = -sprite.texture.get_height() / 2.0
		else:
			used_above += 1
			if heads != null:
				var low: float = (heads as Dictionary).get(tile, (tile.y + 1) * tile_pixels - bare) - gap / zoom
				sprite.position.y = low - _tall(sprite) / 2.0
		sprite.show()
	_hide_from(_above, used_above)
	_hide_from(lying, used_lying)


## The upper end of the mark shown on `tile`, in map pixels; INF when there is none.
func top_of(tile: Vector2i) -> float:
	var out: float = INF
	for sprite: Sprite2D in shown():
		if sprite.get_meta("tile") == tile:
			out = minf(out, sprite.position.y + sprite.offset.y * sprite.scale.y - _tall(sprite) / 2.0)
	return out


static func _tall(sprite: Sprite2D) -> float:
	return sprite.texture.get_height() * sprite.scale.y


static func _hide_from(pool: Node2D, first: int) -> void:
	for index: int in range(first, pool.get_child_count()):
		(pool.get_child(index) as Sprite2D).hide()


## The shown sprites: those above everything, then the lying ones.
func shown() -> Array:
	return (_above.get_children() + lying.get_children()).filter(
		func(node: Node) -> bool: return (node as Sprite2D).visible)
