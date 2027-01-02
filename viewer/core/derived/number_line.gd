class_name NumberLine
extends RefCounted
## The course of a number from the first recorded tick to an asked one, as the ticks it changes on. It holds no
## value inside a gap.

var from: int = 0
var to: int = 0
## values[i] holds from ticks[i] on; ticks[0] is `from`.
var ticks: PackedInt32Array = []
var values: PackedInt32Array = []
## The gaps up to `to`, each Vector2i(first, last tick).
var gaps: Array[Vector2i] = []
