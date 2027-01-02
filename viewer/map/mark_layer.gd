class_name MarkLayer
extends Node2D
## The fight and death marks, above everything else on the map and as large on the screen at every zoom step. In
## the far step a mark is in the middle of its tile. From the middle step on a fight mark is above the head of the
## figure there, and a death mark lies on its tile: above a living figure it would read as that one's death.

## Above the names and numbers of `ThingNode`.
const ABOVE: int = 4

## kind of `ShownMarks` -> its picture.
var textures: Dictionary = {}
## Screen pixels for a pixel of the picture.
var screen_scale: float = 2.0


func _init() -> void:
	z_index = ABOVE


## `marks` as `ShownMarks.at` gives them. `heads` is empty in the far step; else tile -> the top of what stands
## there, and `bare` is how far above its tile's foot a fight mark's lower end is where nothing stands. `gap` is
## the screen pixels between that and the mark.
func show_marks(marks: Array[Dictionary], tile_pixels: int, zoom: int, heads: Variant = null,
		bare: float = 0.0, gap: float = 0.0) -> void:
	for index: int in marks.size():
		if index == get_child_count():
			add_child(Sprite2D.new())
		var sprite: Sprite2D = get_child(index)
		sprite.texture = textures[marks[index]["kind"]]
		var tile: Vector2i = marks[index]["tile"]
		sprite.set_meta("tile", tile)
		sprite.scale = Vector2.ONE * screen_scale / zoom
		sprite.position = (Vector2(tile) + Vector2(0.5, 0.5)) * tile_pixels
		if heads != null:
			var low: float = (tile.y + 1) * tile_pixels
			if marks[index]["kind"] != ShownMarks.DEATH:
				low = (heads as Dictionary).get(tile, low - bare) - gap / zoom
			sprite.position.y = low - _tall(sprite) / 2.0
		sprite.show()
	for index: int in range(marks.size(), get_child_count()):
		(get_child(index) as Sprite2D).hide()


## The upper end of the mark shown on `tile`, in map pixels; INF when there is none.
func top_of(tile: Vector2i) -> float:
	var out: float = INF
	for sprite: Sprite2D in shown():
		if sprite.get_meta("tile") == tile:
			out = sprite.position.y - _tall(sprite) / 2.0
	return out


static func _tall(sprite: Sprite2D) -> float:
	return sprite.texture.get_height() * sprite.scale.y


## The shown sprites.
func shown() -> Array:
	return get_children().filter(func(node: Node) -> bool: return (node as Sprite2D).visible)
