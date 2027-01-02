class_name RecordFeed
extends RefCounted
## Takes the bytes of a record as they arrive, cut anywhere, and builds one RunRecord from the whole lines.
## `record` is null until the header is in. A line is held back until its end arrives.

var record: RunRecord = null
## Empty unless the record was refused; nothing is taken after that.
var refusal: String = ""

var _max_bytes: int = 0
var _size: int = 0
var _bad: int = 0
var _tail: PackedByteArray = []
var _json: JSON = JSON.new()


func _init(max_bytes: int = RecordReader.MAX_PLAIN_BYTES) -> void:
	_max_bytes = max_bytes


func append(data: PackedByteArray) -> void:
	if not refusal.is_empty():
		return
	_size += data.size()
	if _size > _max_bytes:
		refusal = RecordReader.too_big(_max_bytes)
		return
	var searched: int = _tail.size()
	_tail.append_array(data)
	var start: int = 0
	var taken: int = 0 if record == null else record.revision
	var end: int = _tail.find(10, searched)
	while end >= 0 and refusal.is_empty():
		_take(_tail.slice(start, end))
		start = end + 1
		end = _tail.find(10, start)
	if start > 0:
		_tail = _tail.slice(start)
	if record != null and record.revision != taken:
		record.grew.emit()


## For a file that will not grow: the last line is read as it stands, and no header is a refusal.
func finish() -> void:
	if refusal.is_empty() and not _tail.is_empty():
		_take(_tail)
		_tail = []
	if refusal.is_empty() and record == null:
		refusal = RecordReader.not_a_record()


func _take(line: PackedByteArray) -> void:
	var row: Variant = null
	if _json.parse(line.get_string_from_utf8()) == OK:
		row = RecordReader.whole(_json.data)
	if not RecordReader.usable(row):
		_bad += 1
	elif record != null:
		record.add_row(row as Dictionary)
	else:
		refusal = RecordReader.header_refusal(row as Dictionary)
		if refusal.is_empty():
			record = RunRecord.new(row as Dictionary)
	if record != null:
		record.bad_lines = _bad
