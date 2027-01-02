class_name GroundPainting
extends RefCounted
## Paints one square at a time beside the frames, on Godot's `WorkerThreadPool`. Only images are worked on there.
## The painter and its library are used by nobody else; the world and the rules are only read.

## The square being painted, or painted and not yet taken.
var square: Vector2i = Vector2i.ZERO

var _painter: GroundPainter = null
var _task: int = -1
var _out: Image = null


func _init(painter: GroundPainter) -> void:
	_painter = painter


## True from `start` until the picture was taken or dropped.
func busy() -> bool:
	return _task >= 0


func start(of: Vector2i) -> void:
	assert(not busy(), "one square at a time")
	square = of
	_task = WorkerThreadPool.add_task(_paint, false, "ground square")


## True when the picture can be taken without waiting.
func done() -> bool:
	return busy() and WorkerThreadPool.is_task_completed(_task)


## The picture of `square`; waits when it is not done yet.
func take() -> Image:
	if not busy():
		return null
	WorkerThreadPool.wait_for_task_completion(_task)
	_task = -1
	var out: Image = _out
	_out = null
	return out


## For a view that goes away: waits for the task to end and throws its picture away.
func drop() -> void:
	take()


func _paint() -> void:
	_out = _painter.paint(square)
