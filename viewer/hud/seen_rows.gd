class_name SeenRows
extends RefCounted
## Keeps only the rows one can see of a long list: makes them as they are needed, places them in the area by how far
## the scroll bar is and has them filled. Rows are counted in units of one height: a larger one takes more of them.

var _area: Control = null
var _bar: VScrollBar = null
## () -> Control: one more row, not yet in the tree.
var _make: Callable = Callable()
## (row, place in the list) -> puts that entry into the row.
var _show: Callable = Callable()
var _rows: Array[Control] = []
## Units above each entry, and all of them at the end.
var _tops: PackedInt32Array = PackedInt32Array([0])
var _unit: int = 1


func _init(area: Control, bar: VScrollBar, make: Callable, show: Callable) -> void:
	_area = area
	_bar = bar
	_make = make
	_show = show


## The units of the entries and the height of one unit; the rows are filled with the next `fill`.
func lay(tops: PackedInt32Array, unit: int) -> void:
	_tops = tops
	_unit = maxi(1, unit)
	fit()


## The scroll bar for the size the area has now.
func fit() -> void:
	var seen: int = maxi(1, int(_area.size.y / _unit))
	_bar.max_value = _tops[-1]
	_bar.page = seen
	_bar.visible = _tops[-1] > seen


func fill() -> void:
	var from: int = int(_bar.value)
	var at: int = maxi(0, _tops.bsearch(from, false) - 1)
	var slot: int = 0
	while at < _tops.size() - 1 and (_tops[at] - from) * _unit < _area.size.y:
		var row: Control = _row(slot)
		_show.call(row, at)
		row.position.y = (_tops[at] - from) * _unit
		row.size.x = _area.size.x
		row.size.y = (_tops[at + 1] - _tops[at]) * _unit
		row.visible = true
		slot += 1
		at += 1
	for index: int in range(slot, _rows.size()):
		_rows[index].visible = false


## The rows that show something now, from the top.
func shown() -> Array[Control]:
	return _rows.filter(func(row: Control) -> bool: return row.visible)


func made() -> int:
	return _rows.size()


## A turn of the wheel moves the list by `step` units. True when it moved: at an end it is left to who is around.
func wheel(event: InputEvent, step: float) -> bool:
	var button: InputEventMouseButton = event as InputEventMouseButton
	if button == null or not button.pressed:
		return false
	var before: float = _bar.value
	if button.button_index == MOUSE_BUTTON_WHEEL_DOWN:
		_bar.value += step
	elif button.button_index == MOUSE_BUTTON_WHEEL_UP:
		_bar.value -= step
	return _bar.value != before


func _row(slot: int) -> Control:
	if slot >= _rows.size():
		var made_row: Control = _make.call()
		_area.add_child(made_row)
		_rows.append(made_row)
	return _rows[slot]
