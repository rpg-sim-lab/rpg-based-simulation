class_name OpenedArrow
extends Node2D
## A small white arrow with a dark edge that points down at the opened creature, above everything else on the map:
## in a crowd the ring at the feet does not tell whose it is. Its place is its tip; it is drawn in screen pixels, so
## it is as large at every zoom step.

## Above the marks of `MarkLayer`.
const ABOVE: int = MarkLayer.ABOVE + 1

var outline: Color = Color.BLACK
## Its width and height in screen pixels, and the width of its edge.
var size_pixels: float = 14.0
var edge_pixels: float = 1.0


func _init() -> void:
	z_index = ABOVE
	hide()


## Shows it with its tip at `tip`, in map pixels, on a whole screen pixel.
func point_at(tip: Vector2, zoom: int) -> void:
	position = (tip * zoom).round() / zoom
	scale = Vector2.ONE / zoom
	show()


## The tip is at (0, 0).
func corners() -> PackedVector2Array:
	var half: float = size_pixels / 2.0
	var stem: float = size_pixels / 5.0
	return PackedVector2Array([Vector2.ZERO, Vector2(-half, -half), Vector2(-stem, -half),
		Vector2(-stem, -size_pixels), Vector2(stem, -size_pixels), Vector2(stem, -half), Vector2(half, -half)])


func _draw() -> void:
	var shape: PackedVector2Array = corners()
	var closed: PackedVector2Array = shape.duplicate()
	closed.append(shape[0])
	# The inner half of the edge is covered by the white.
	draw_polyline(closed, outline, 2.0 * edge_pixels)
	draw_colored_polygon(shape, Color.WHITE)
