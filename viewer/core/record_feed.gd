class_name RecordFeed
extends RefCounted
## Takes the bytes of a record as they arrive, cut anywhere, and builds one RunRecord from the whole lines.
## `record` is null until the header is in. A line is held back until its end arrives. The bytes handed in are
## not copied: the record keeps them and reads the rows of a tick from them when asked.

var record: RunRecord = null
## Empty unless the record was refused; nothing is taken after that.
var refusal: String = ""

var _max_bytes: int = 0
var _size: int = 0
var _bad: int = 0
var _tail: PackedByteArray = []
var _json: JSON = JSON.new()
## Told of the bytes read, and asked whether to go on; may be null.
var _watch: ReadingWatch = null
## The number the record gave the piece of bytes being read, or -1 while it keeps none of it.
var _piece: int = -1


func _init(max_bytes: int = RecordReader.MAX_PLAIN_BYTES, watch: ReadingWatch = null) -> void:
	_max_bytes = max_bytes
	_watch = watch


func append(data: PackedByteArray) -> void:
	if not refusal.is_empty():
		return
	_size += data.size()
	if _size > _max_bytes:
		refusal = RecordReader.too_big(_max_bytes)
		return
	var taken: int = 0 if record == null else record.revision
	var start: int = 0
	_piece = -1
	if not _tail.is_empty():
		var first: int = data.find(10)
		if first < 0:
			_tail.append_array(data)
			return
		# Only the line that was cut is put together; the rest is read where it lies.
		_tail.append_array(data.slice(0, first + 1))
		_take(_tail, 0, _tail.size() - 1)
		_tail = PackedByteArray()
		_piece = -1
		start = first + 1
	var end: int = data.find(10, start)
	while end >= 0 and refusal.is_empty() and not _given_up():
		_take(data, start, end)
		start = end + 1
		end = data.find(10, start)
	if start < data.size():
		_tail = data.slice(start)
	if record != null and record.revision != taken:
		record.grew.emit()


## For a file that will not grow: the last line is read as it stands, and no header is a refusal.
func finish() -> void:
	if refusal.is_empty() and not _tail.is_empty():
		_piece = -1
		_take(_tail, 0, _tail.size())
		_tail = PackedByteArray()
	if refusal.is_empty() and record == null:
		refusal = RecordReader.not_a_record()


func _given_up() -> bool:
	return _watch != null and _watch.give_up


## The line from `start` up to `end` of `data`. Every line is parsed and checked here, once.
func _take(data: PackedByteArray, start: int, end: int) -> void:
	if _watch != null:
		_watch.done += end + 1 - start
	var row: Variant = null
	if _json.parse(data.slice(start, end).get_string_from_utf8()) == OK:
		row = _json.data
	var of_tick: bool = record != null and RecordReader.is_tick_row(row)
	# A tick's bodies are made whole only when a picture asks; its numbers are needed now.
	if of_tick:
		RecordReader.whole_numbers(row as Dictionary)
	else:
		row = RecordReader.whole(row)
	if not RecordReader.usable(row):
		_bad += 1
	elif of_tick:
		if _piece < 0:
			_piece = record.add_piece(data)
		record.add_row(row as Dictionary, Vector3i(_piece, start, end - start))
	elif record != null:
		record.add_row(row as Dictionary)
	else:
		refusal = RecordReader.header_refusal(row as Dictionary)
		if refusal.is_empty():
			record = RunRecord.new(row as Dictionary)
	if record != null:
		record.bad_lines = _bad
