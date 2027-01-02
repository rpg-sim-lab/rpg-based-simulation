class_name MarkLayer
extends Node2D
## The fight and death marks on their tiles, above everything else on the map and as large on the screen at every
## zoom step.

## Above the names and numbers of `ThingNode`.
const ABOVE: int = 4

## kind of `ShownMarks` -> its picture.
var textures: Dictionary = {}
## Screen pixels for a pixel of the picture.
var screen_scale: float = 2.0


func _init() -> void:
	z_index = ABOVE


## `marks` as `ShownMarks.at` gives them.
func show_marks(marks: Array[Dictionary], tile_pixels: int, zoom: int) -> void:
	for index: int in marks.size():
		if index == get_child_count():
			add_child(Sprite2D.new())
		var sprite: Sprite2D = get_child(index)
		sprite.texture = textures[marks[index]["kind"]]
		sprite.position = (Vector2(marks[index]["tile"] as Vector2i) + Vector2(0.5, 0.5)) * tile_pixels
		sprite.scale = Vector2.ONE * screen_scale / zoom
		sprite.show()
	for index: int in range(marks.size(), get_child_count()):
		(get_child(index) as Sprite2D).hide()


## The shown sprites.
func shown() -> Array:
	return get_children().filter(func(node: Node) -> bool: return (node as Sprite2D).visible)
