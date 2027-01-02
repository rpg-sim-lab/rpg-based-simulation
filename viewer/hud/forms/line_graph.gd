class_name LineGraph
extends Control
## The course of a number as a line of steps, from its first tick at the left to `until` at the right, 0 at the
## bottom and the largest number shown at the top. Gaps are left open and the last value is marked. Sizes and
## colours are the theme's.

var _line: NumberLine = null
var _until: int = 0


func _notification(what: int) -> void:
	if what == NOTIFICATION_THEME_CHANGED:
		custom_minimum_size.y = get_theme_constant(&"height", theme_type_variation)
	elif what == NOTIFICATION_RESIZED:
		queue_redraw()


func show_line(line: NumberLine, until: int) -> void:
	if line == _line and until == _until:
		return
	_line = line
	_until = maxi(until, 0 if line == null else line.to)
	queue_redraw()


## The stretches between the gaps as points in this control, each a line of steps.
func runs() -> Array[PackedVector2Array]:
	var out: Array[PackedVector2Array] = []
	if _line == null or _line.ticks.is_empty():
		return out
	var start: int = _line.from
	for gap: Vector2i in _line.gaps:
		_add_run(out, start, gap.x)
		start = gap.y + 1
	_add_run(out, start, _line.to)
	return out


func _add_run(into: Array[PackedVector2Array], from: int, to: int) -> void:
	if from > to:
		return
	var index: int = maxi(0, _line.ticks.bsearch(from, false) - 1)
	var held: int = _line.values[index]
	var points: PackedVector2Array = [_point(from, held)]
	index += 1
	while index < _line.ticks.size() and _line.ticks[index] <= to:
		points.append(_point(_line.ticks[index], held))
		held = _line.values[index]
		points.append(_point(_line.ticks[index], held))
		index += 1
	points.append(_point(to, held))
	into.append(points)


## The mark of the last value stays inside the control.
func _point(tick: int, value: int) -> Vector2:
	var edge: float = get_theme_constant(&"mark", theme_type_variation)
	var top: int = 1
	for held: int in _line.values:
		top = maxi(top, held)
	var across: float = float(tick - _line.from) / maxi(1, _until - _line.from)
	var down: float = 1.0 - float(value) / top
	return Vector2.RIGHT * (edge + across * (size.x - 2.0 * edge)) + Vector2.DOWN * (edge + down * (size.y - 2.0 * edge))


func _draw() -> void:
	var drawn: Array[PackedVector2Array] = runs()
	if drawn.is_empty():
		return
	var edge: float = get_theme_constant(&"mark", theme_type_variation)
	var floor_at: float = size.y - edge
	draw_line(Vector2.DOWN * floor_at, Vector2.DOWN * floor_at + Vector2.RIGHT * size.x,
		get_theme_color(&"floor", theme_type_variation))
	var color: Color = get_theme_color(&"line", theme_type_variation)
	for points: PackedVector2Array in drawn:
		draw_polyline(points, color, get_theme_constant(&"stroke", theme_type_variation))
	# No value is held inside a gap, so a line that ends in one has no mark.
	if _line.gaps.is_empty() or _line.gaps[-1].y < _line.to:
		draw_circle(drawn[-1][-1], edge, color)
