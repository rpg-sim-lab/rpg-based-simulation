class_name MapCamera
extends RefCounted
## Where the map lies on the screen: a whole zoom step and the screen pixel of map pixel (0, 0). It moves only
## when it is called; it never follows anything.

var zoom: int = 1
## Whole screen pixels.
var position: Vector2 = Vector2.ZERO

var _steps: Array[int] = []
var _world: Vector2 = Vector2.ZERO
var _screen: Vector2 = Vector2.ZERO
## So much of the world, in screen pixels, always stays in view.
var _keep: float = 128.0
var _drag_from_pixels: float = 4.0
var _pressed: bool = false
var _dragging: bool = false
var _pressed_at: Vector2 = Vector2.ZERO
var _last: Vector2 = Vector2.ZERO


## `looks` is data/map_looks.json; `world` is the size of the map in map pixels.
func _init(looks: Dictionary, world: Vector2, screen: Vector2) -> void:
	for step: Variant in looks["zoom_steps"]:
		_steps.append(int(step))
	_keep = float(looks["keep_in_view_pixels"])
	_drag_from_pixels = float(looks["drag_from_pixels"])
	_world = world
	_screen = screen
	var start: int = int(looks["start_zoom"])
	zoom = start if start in _steps else _steps[0]
	center_on(world / 2.0)


## Puts a map pixel in the middle of the screen, or at the screen pixel `at`.
func center_on(point: Vector2, at: Variant = null) -> void:
	var on: Vector2 = _screen / 2.0 if at == null else at
	position = (on - point * zoom).round()
	_hold()


func map_point(at: Vector2) -> Vector2:
	return (at - position) / zoom


## What of the map is on the screen, in map pixels.
func area() -> Rect2:
	return Rect2(-position / zoom, _screen / zoom)


func drag(by: Vector2) -> void:
	position += by.round()
	_hold()


## `by` steps of the list in (positive) or out, the map pixel under `at` staying under it.
func zoom_by(by: int, at: Vector2) -> void:
	var index: int = clampi(_steps.find(zoom) + by, 0, _steps.size() - 1)
	if _steps[index] == zoom:
		return
	var mouse: Vector2 = at.round()
	var point: Vector2 = map_point(mouse)
	zoom = _steps[index]
	# Rounded up, so that the mouse never slips onto the tile before.
	position = (mouse - point * zoom).ceil()
	_hold()


func zoom_at_middle(by: int) -> void:
	zoom_by(by, _screen / 2.0)


## The screen has another size: what was in the middle stays there.
func set_screen(screen: Vector2) -> void:
	var middle: Vector2 = map_point(_screen / 2.0)
	_screen = screen
	center_on(middle)


func press(at: Vector2) -> void:
	_pressed = true
	_dragging = false
	_pressed_at = at
	_last = at


## A press that has not gone further than a few pixels is not a drag.
func move(at: Vector2) -> void:
	if not _pressed:
		return
	if not _dragging and at.distance_to(_pressed_at) <= _drag_from_pixels:
		return
	_dragging = true
	drag(at - _last)
	_last = at


## True when what ends was a click: a press that did not become a drag.
func release() -> bool:
	var click: bool = _pressed and not _dragging
	_pressed = false
	_dragging = false
	return click


func _hold() -> void:
	var size: Vector2 = _world * zoom
	var keep: Vector2 = size.min(Vector2(_keep, _keep))
	position = position.clamp(keep - size, (_screen - keep).max(keep - size))
