class_name ReadingWatch
extends RefCounted
## What one reading tells while it runs on another thread, and how it is told to stop. Each field is written by
## one side only.

## Bytes of plain text read, and in all; `total` is 0 until the length is known.
var done: int = 0
var total: int = 0
## Set by who asked for the reading: it stops at the next line.
var give_up: bool = false


## Whole percent read, 0 to 100.
func percent() -> int:
	return 0 if total <= 0 else clampi(done * 100 / total, 0, 100)
