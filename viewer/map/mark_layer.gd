class_name MarkLayer
extends Node2D
## The fight and death marks, above everything else on the map and as large on the screen at every zoom step. In
## the far step a mark is in the middle of its tile, from the middle step on above the head of the figure there.

## Above the names and numbers of `ThingNode`.
const ABOVE: int = 4

## kind of `ShownMarks` -> its picture.
var textures: Dictionary = {}
## Screen pixels for a pixel of the picture.
var screen_scale: float = 2.0


func _init() -> void:
	z_index = ABOVE


## `marks` as `ShownMarks.at` gives them. `heads` is empty in the far step; else tile -> the top of what stands
## there, and `bare` is how far above its tile's foot a mark's lower end is where nothing stands. `gap` is the
## screen pixels between that and the mark.
func show_marks(marks: Array[Dictionary], tile_pixels: int, zoom: int, heads: Variant = null,
		bare: float = 0.0, gap: float = 0.0) -> void:
	for index: int in marks.size():
		if index == get_child_count():
			add_child(Sprite2D.new())
		var sprite: Sprite2D = get_child(index)
		sprite.texture = textures[marks[index]["kind"]]
		var tile: Vector2i = marks[index]["tile"]
		sprite.scale = Vector2.ONE * screen_scale / zoom
		sprite.position = (Vector2(tile) + Vector2(0.5, 0.5)) * tile_pixels
		if heads != null:
			var head: float = (heads as Dictionary).get(tile, (tile.y + 1) * tile_pixels - bare)
			sprite.position.y = head - gap / zoom - sprite.texture.get_height() * sprite.scale.y / 2.0
		sprite.show()
	for index: int in range(marks.size(), get_child_count()):
		(get_child(index) as Sprite2D).hide()


## The shown sprites.
func shown() -> Array:
	return get_children().filter(func(node: Node) -> bool: return (node as Sprite2D).visible)
