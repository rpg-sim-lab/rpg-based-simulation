class_name PlayClock
extends RefCounted
## Which tick of one record is shown. Real time is handed in (`advance`), ticks come out; it reads no system
## clock and never leaves the recorded ticks.

signal tick_changed(tick: int)
signal playing_changed(playing: bool)

const SPEEDS: Array[int] = [1, 2, 4, 8, 16]

## The setting: ticks in one second of real time at speed 1.
var ticks_per_second: float = 5.0
var tick: int = 0
var playing: bool = false
var speed: int = SPEEDS[0]

var _record: RunRecord = null
## The part of a tick that has passed and not yet moved the clock.
var _carry: float = 0.0


func _init(record: RunRecord) -> void:
	_record = record
	tick = record.first_tick()


## The last recorded tick; it moves while a file grows.
func now() -> int:
	return _record.last_tick()


func play() -> void:
	if not (_record.is_closed() and tick >= now()):
		_set_playing(true)


func pause() -> void:
	_set_playing(false)


## A speed that is not in the list is not taken.
func set_speed(times: int) -> void:
	if times in SPEEDS:
		speed = times


func step(by: int) -> void:
	pause()
	jump(tick + by)


## A tick beyond the ends goes to the nearest end; a tick in a gap stays, and its picture says gap.
func jump(to: int) -> void:
	_carry = 0.0
	_go(to)


func jump_to_now() -> void:
	jump(now())


## At the end a closed record pauses; a growing one waits there.
func advance(seconds: float) -> void:
	if not playing:
		return
	_carry += seconds * ticks_per_second * speed
	var whole: int = int(_carry)
	if whole < 1:
		return
	_carry -= whole
	var to: int = tick + whole
	if to >= now():
		_carry = 0.0
		if _record.is_closed():
			pause()
	_go(to)


func _go(to: int) -> void:
	var target: int = clampi(to, _record.first_tick(), now())
	if target != tick:
		tick = target
		tick_changed.emit(tick)


func _set_playing(on: bool) -> void:
	if on != playing:
		playing = on
		playing_changed.emit(playing)
