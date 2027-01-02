class_name Moment
extends RefCounted
## One thing that happened to one body, before folding into timeline lines.

var tick: int = 0
## Order within a tick.
var order: int = 0
var text: String = ""
## Moments of the same non-empty kind are folded into one line.
var kind: String = ""
## Seen only after ticks in which the body was not seen.
var late: bool = false
## Place in the list before sorting, so that equal moments keep their order.
var index: int = 0


func _init(at: int, rank: int, line: String, folds: String = "", seen_late: bool = false) -> void:
	tick = at
	order = rank
	text = line
	kind = folds
	late = seen_late
